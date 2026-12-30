#!/usr/bin/env python3
"""PreToolUse guard: keeps the review companion from publishing or losing local work.

Allows only known read-only `git` and `gh` commands, plus the checkout of the pull request.
It prevents mistakes; it is not a sandbox, because other programs are not inspected.

Exit codes: 0 -> allow, 2 -> block (stderr is shown to the model).
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys

SEPARATORS = ";|&()<>\n"
COMMAND_WRAPPERS = {"command", "builtin", "exec", "env", "sudo", "time", "nohup", "xargs",
                    "if", "then", "else", "while", "do", "!", "{"}
SUBSTITUTION_RE = re.compile(r"\$\(([^()]*)\)|`([^`]*)`")
ASSIGNMENT_RE = re.compile(r"^\w+=")
WORKTREE_HOME = "/.cache/review-companion/"

GIT_VALUE_OPTIONS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
GIT_READ_COMMANDS = {
    "blame", "cat-file", "check-ignore", "describe", "diff", "diff-tree", "for-each-ref", "grep",
    "help", "log", "ls-files", "ls-remote", "ls-tree", "merge-base", "name-rev", "range-diff",
    "rev-list", "rev-parse", "shortlog", "show", "show-ref", "status", "version",
}
GIT_LISTING_ARGS = {
    "branch": {"-a", "-r", "-v", "-vv", "--all", "--remotes", "--list", "--show-current"},
    "remote": {"-v", "--verbose", "show", "get-url"},
    "config": {"--get", "--get-all", "--list", "-l", "get", "list"},
    "stash": {"list", "show"},
}

GH_VALUE_OPTIONS = {"-R", "--repo", "--hostname"}
GH_READ_COMMANDS = {
    "auth": {"status"},
    "issue": {"list", "status", "view"},
    "label": {"list"},
    "pr": {"checks", "diff", "list", "status", "view"},
    "release": {"list", "view"},
    "repo": {"list", "view"},
    "run": {"list", "view", "watch"},
    "workflow": {"list", "view"},
}
GH_ALWAYS_READ = {"help", "search", "status", "version"}
GH_API_METHOD_RE = re.compile(r"^(?:-X|--method)=?(.*)$")
GH_API_BODY_RE = re.compile(r"^(?:-[fF]|--field|--raw-field|--input)")


def split_commands(command: str) -> list[list[str]]:
    lexer = shlex.shlex(command.replace("\\\n", " "), posix=True, punctuation_chars=SEPARATORS)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        tokens = list(lexer)
    except ValueError:
        # Unbalanced quotes, e.g. an apostrophe in a heredoc: fall back to a rough split.
        return [part.split() for part in re.split(r"[;|&()<>\n]+", command)]

    segments: list[list[str]] = [[]]
    for token in tokens:
        if token and all(char in SEPARATORS for char in token):
            segments.append([])
            continue
        segments[-1].append(token)
    return segments


def strip_wrappers(tokens: list[str]) -> list[str]:
    for index, token in enumerate(tokens):
        if token in COMMAND_WRAPPERS or ASSIGNMENT_RE.match(token):
            continue
        return tokens[index:]
    return []


def skip_options(args: list[str], valueOptions: set[str]) -> list[str]:
    index = 0
    while index < len(args) and args[index].startswith("-"):
        index += 2 if args[index] in valueOptions else 1
    return args[index:]


def is_git_allowed(args: list[str]) -> bool:
    rest = skip_options(args, GIT_VALUE_OPTIONS)
    if not rest:
        return True

    subcommand, options = rest[0], rest[1:]
    if subcommand in GIT_READ_COMMANDS:
        return True
    if subcommand in GIT_LISTING_ARGS:
        # A bare `git stash` saves and removes the local changes.
        return options[0] in GIT_LISTING_ARGS[subcommand] if options else subcommand != "stash"
    if subcommand == "reflog":
        return not {"delete", "drop", "expire", "write"} & set(options)
    if subcommand == "fetch":
        refspecs = [option for option in options if not option.startswith("-")][1:]
        return not any(":" in refspec for refspec in refspecs)
    if subcommand == "worktree":
        return is_worktree_allowed(options)
    # Moves no branch; needed when the branch of the pull request was deleted.
    return subcommand == "switch" and len(options) == 2 and options[0] == "--detach"


def is_worktree_allowed(options: list[str]) -> bool:
    action = options[0] if options else ""
    if action in {"list", "prune"}:
        return True
    if action not in {"add", "remove"} or any(option.startswith(("-b", "-B")) for option in options):
        return False
    return any(WORKTREE_HOME in option and ".." not in option for option in options)


def is_gh_api_allowed(args: list[str]) -> bool:
    methods = []
    for index, arg in enumerate(args):
        match = GH_API_METHOD_RE.match(arg)
        if match:
            methods.append(match.group(1) or "".join(args[index + 1:index + 2]))
    if methods:
        return all(method.upper() == "GET" for method in methods)
    if not any(GH_API_BODY_RE.match(arg) for arg in args):
        return True

    # GraphQL reads need a body, and the resolved state of review threads exists only there.
    hasVisibleQuery = any("query=" in arg and "{" in arg for arg in args)
    hidesContent = any(arg.startswith("--input") or "=@" in arg for arg in args)
    hasMutation = any("mutation" in arg.lower() for arg in args)
    return "graphql" in args and hasVisibleQuery and not hidesContent and not hasMutation


def is_gh_allowed(args: list[str]) -> bool:
    rest = skip_options(args, GH_VALUE_OPTIONS)
    if not rest or rest[0] in GH_ALWAYS_READ:
        return True
    if rest[0] == "api":
        return is_gh_api_allowed(rest[1:])

    action = skip_options(rest[1:], GH_VALUE_OPTIONS)
    if rest[0] == "pr" and action[:1] == ["checkout"]:
        # Forcing resets a local branch that can hold unpushed commits.
        return not any(re.match(r"^(?:-f|--force)", option) for option in action[1:])
    return not action or action[0] in GH_READ_COMMANDS.get(rest[0], set())


def is_checkout(program: str, args: list[str]) -> bool:
    if program == "git":
        return skip_options(args, GIT_VALUE_OPTIONS)[:1] == ["switch"]
    return program == "gh" and "pr" in args and "checkout" in args


def has_uncommitted_changes(directory: str) -> bool:
    # Untracked files are left out: Git itself refuses a checkout that would overwrite them.
    try:
        status = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            cwd=directory, text=True, capture_output=True, timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return True
    return status.returncode != 0 or bool(status.stdout.strip())


def resolve_directory(directory: str, target: str) -> str:
    return os.path.join(directory, os.path.expanduser(target))


def find_unsafe_checkout(command: str, directory: str) -> str | None:
    for segment in split_commands(command):
        tokens = strip_wrappers(segment)
        if not tokens:
            continue
        if tokens[0] == "cd" and len(tokens) == 2:
            directory = resolve_directory(directory, tokens[1])
            continue
        program, args = tokens[0].rsplit("/", 1)[-1], tokens[1:]
        if not is_checkout(program, args):
            continue
        target = resolve_directory(directory, args[1]) if args[0] == "-C" else directory
        if has_uncommitted_changes(target):
            return " ".join(tokens[:4])
    return None


def find_blocked_command(command: str) -> str | None:
    for segment in split_commands(command):
        for token in segment:
            for match in SUBSTITUTION_RE.finditer(token):
                blocked = find_blocked_command(match.group(1) or match.group(2) or "")
                if blocked:
                    return blocked

        tokens = strip_wrappers(segment)
        if not tokens:
            continue
        program = tokens[0].rsplit("/", 1)[-1]
        if program == "git" and not is_git_allowed(tokens[1:]):
            return " ".join(tokens[:4])
        if program == "gh" and not is_gh_allowed(tokens[1:]):
            return " ".join(tokens[:4])
    return None


def check_checkout(command: str, directory: str) -> int:
    unsafe = find_unsafe_checkout(command, directory)
    if not unsafe:
        return 0

    sys.stderr.write(
        f"Blocked by review-guard: `{unsafe}` needs a clean clone, and this one has uncommitted "
        "changes or its status is unknown. Show `git status --short` to the human. They commit or "
        "stash the changes themselves, or choose the separate folder.\n"
    )
    return 2


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0

    command = (payload.get("tool_input") or {}).get("command", "") or ""
    blocked = find_blocked_command(command)
    if not blocked:
        return check_checkout(command, payload.get("cwd") or os.getcwd())

    sys.stderr.write(
        f"Blocked by review-guard: `{blocked}` is not permitted during a review. "
        "The human publishes the review and owns the clone: give them the text or the command. "
        f"Worktrees must use a literal path under ~{WORKTREE_HOME}. "
        "After the review, a new session (or /clear) removes this guard.\n"
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
