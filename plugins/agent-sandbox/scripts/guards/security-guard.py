#!/usr/bin/env python3
"""Security guard for Claude Code PreToolUse hook.

Reads the tool invocation as JSON on stdin and decides whether to allow it.

Blocks:
  * Bash tool calls that:
      - run `export`, `printenv`, bare `env`, or bare `set` (env-var leaks)
      - reference a path that looks like a private key (filename pattern,
        path inside .ssh/, or content begins with `-----BEGIN ... PRIVATE KEY-----`)
  * Read / Edit / Write tool calls that target a private-key path.

Quoted text and heredoc bodies are data, so they do not count as env commands,
but key paths in them are still blocked. Fields in jq filters (`.key`) do not
count as key paths. If the command cannot be parsed, or if it starts a nested
shell that could run that data, the env check also uses the raw text.

Exit codes:
  0 -> allow
  2 -> block (stderr is shown to the model)
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

PRIVATE_KEY_FILENAME_PATTERNS = [
    re.compile(r"^id_(rsa|dsa|ecdsa|ed25519|ed448|xmss)$", re.IGNORECASE),
    re.compile(r".*_(rsa|dsa|ecdsa|ed25519)$", re.IGNORECASE),
    re.compile(r"\.pem$", re.IGNORECASE),
    re.compile(r"\.key$", re.IGNORECASE),
    re.compile(r"\.p8$", re.IGNORECASE),
    re.compile(r"\.pkcs8$", re.IGNORECASE),
    re.compile(r"\.pkcs12$", re.IGNORECASE),
    re.compile(r"\.pfx$", re.IGNORECASE),
    re.compile(r"\.p12$", re.IGNORECASE),
    re.compile(r"\.jks$", re.IGNORECASE),
    re.compile(r"\.keystore$", re.IGNORECASE),
]

SAFE_SSH_FILENAMES = {
    "config",
    "known_hosts",
    "known_hosts.old",
    "authorized_keys",
}

PRIVATE_KEY_HEADER_RE = re.compile(rb"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")

ENV_LEAK_FIRST_TOKENS_ALWAYS = {"export", "printenv"}
ENV_LEAK_FIRST_TOKENS_BARE_ONLY = {"env", "set"}

COMMAND_SEPARATOR_RE = re.compile(r"(?:&&|\|\||;|\n|\||&)")
PATH_TOKEN_SPLIT_RE = re.compile(r"[\s;&|\"'`<>()]+")

HEREDOC_DELIMITER_RE = re.compile(
    r"[ \t]*(?:'([^'\n]+)'|\"([^\"\n]+)\"|\\([\w.-]+)|([\w.-]+))"
)
NESTED_SHELL_WORDS = {
    "bash", "sh", "zsh", "dash", "ksh", "fish", "$SHELL", "${SHELL}",
    "eval", "source", "ssh", "su", "watch",
}

JQ_OPTION_VALUE_COUNTS = {
    "--arg": 2, "--argjson": 2, "--slurpfile": 2, "--rawfile": 2, "--indent": 1, "-L": 1,
    "-p": 1, "-o": 1, "-I": 1, "--input-format": 1, "--output-format": 1,
}
JQ_FROM_FILE_RE = re.compile(r"^(?:--from-file.*|-[A-Za-z]*f[A-Za-z]*)$")
YQ_SUBCOMMANDS = {"eval", "e", "eval-all", "ea"}
JQ_FIELD_TOKEN_RE = re.compile(r"^(?:[.$\]]|[^/]*\[)[^/]*$")


def expand_home(path: str) -> str:
    if path == "~":
        return os.environ.get("HOME", path)
    if path.startswith("~/"):
        home = os.environ.get("HOME", "")
        return f"{home}/{path[2:]}"
    return path


def is_public_key_file(name: str) -> bool:
    return name.lower().endswith(".pub")


def is_inside_ssh_dir(path: str) -> bool:
    return bool(re.search(r"(?:^|/)\.ssh/", path))


def filename_looks_like_private_key(name: str) -> bool:
    if is_public_key_file(name):
        return False
    return any(p.search(name) for p in PRIVATE_KEY_FILENAME_PATTERNS)


def sniff_file_looks_like_private_key(path: str) -> bool:
    try:
        st = os.stat(path)
        if not os.path.isfile(path) or st.st_size == 0:
            return False
        with open(path, "rb") as f:
            head = f.read(512)
        return bool(PRIVATE_KEY_HEADER_RE.search(head))
    except OSError:
        return False


def classify_path(path: str, cwd: str) -> tuple[bool, str | None]:
    if not path:
        return False, None

    expanded = expand_home(path)
    absolute = expanded if os.path.isabs(expanded) else str(Path(cwd) / expanded)
    name = os.path.basename(absolute)

    if is_public_key_file(name):
        return False, None

    if is_inside_ssh_dir(absolute) and name not in SAFE_SSH_FILENAMES:
        return True, f"path inside .ssh directory: {absolute}"

    if filename_looks_like_private_key(name):
        return True, f"filename matches private-key pattern: {absolute}"

    if os.path.exists(absolute) and sniff_file_looks_like_private_key(absolute):
        return True, f"file content begins with a PRIVATE KEY header: {absolute}"

    return False, None


class ShellSyntaxError(ValueError):
    pass


class ShellLexer:
    """Collects the words of each simple command, also inside `$(...)` and backticks."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.pos = 0
        self.commands: list[list[str]] = []

    def read_commands(self, terminator: str = "") -> None:
        words: list[str] = []
        word: str | None = None
        heredocs: list[tuple[str, bool, bool]] = []

        def end_word() -> None:
            nonlocal word
            if word is not None:
                words.append(word)
            word = None

        def end_command() -> None:
            nonlocal words
            end_word()
            if words:
                self.commands.append(words)
            words = []

        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char == terminator:
                self.pos += 1
                end_command()
                if heredocs:
                    raise ShellSyntaxError("heredoc without a body")
                return
            if self.text.startswith("\\\n", self.pos):
                self.pos += 2
            elif char == "#" and word is None:
                line_end = self.text.find("\n", self.pos)
                self.pos = len(self.text) if line_end == -1 else line_end
            elif self.text.startswith("<<<", self.pos):
                end_word()
                self.pos += 3
            elif self.text.startswith("<<", self.pos):
                end_word()
                heredocs.append(self.read_heredoc_start())
            elif char == "\n":
                end_command()
                self.pos += 1
                for heredoc in heredocs:
                    self.skip_heredoc_body(*heredoc)
                heredocs = []
            elif char in ";&|":
                end_command()
                self.pos += 1
            elif char in "<>":
                end_word()
                words.append(char)
                self.pos += 1
            elif char.isspace():
                end_word()
                self.pos += 1
            else:
                word = (word or "") + self.read_word_part()

        end_command()
        if terminator or heredocs:
            raise ShellSyntaxError("unterminated substitution or heredoc")

    def read_word_part(self) -> str:
        char = self.text[self.pos]
        if self.text.startswith("$'", self.pos):
            raise ShellSyntaxError("ANSI-C quoting is not supported")
        if self.text.startswith("$(", self.pos):
            self.pos += 2
            self.read_commands(")")
            return "$()"
        if char == "`":
            self.pos += 1
            self.read_commands("`")
            return "$()"
        if char == "(":
            self.pos += 1
            self.read_commands(")")
            return "()"
        if char == "'":
            end = self.text.find("'", self.pos + 1)
            if end == -1:
                raise ShellSyntaxError("unterminated single quote")
            content = self.text[self.pos + 1 : end]
            self.pos = end + 1
            return content
        if char == '"':
            self.pos += 1
            return self.read_expandable_text('"')
        if char == "\\":
            self.pos += 2
            return self.text[self.pos - 1 : self.pos]
        self.pos += 1
        return char

    def read_expandable_text(self, terminator: str = "") -> str:
        parts: list[str] = []
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char == terminator:
                self.pos += 1
                return "".join(parts)
            if char in "`\\" or self.text.startswith("$(", self.pos):
                parts.append(self.read_word_part())
                continue
            parts.append(char)
            self.pos += 1
        if terminator:
            raise ShellSyntaxError("unterminated double quote")
        return "".join(parts)

    def read_heredoc_start(self) -> tuple[str, bool, bool]:
        self.pos += 2
        strips_tabs = self.text.startswith("-", self.pos)
        if strips_tabs:
            self.pos += 1
        match = HEREDOC_DELIMITER_RE.match(self.text, self.pos)
        if not match:
            raise ShellSyntaxError("heredoc without a delimiter")
        self.pos = match.end()
        delimiter = next(group for group in match.groups() if group is not None)
        is_expandable = match.group(4) is not None
        return delimiter, strips_tabs, is_expandable

    def skip_heredoc_body(self, delimiter: str, strips_tabs: bool, is_expandable: bool) -> None:
        body_start = self.pos
        while self.pos < len(self.text):
            line_start = self.pos
            newline = self.text.find("\n", line_start)
            line_end = len(self.text) if newline == -1 else newline
            line = self.text[line_start:line_end]
            self.pos = min(line_end + 1, len(self.text))
            if (line.lstrip("\t") if strips_tabs else line) != delimiter:
                continue
            if is_expandable:
                body = ShellLexer(self.text[body_start:line_start])
                body.read_expandable_text()
                self.commands.extend(body.commands)
            return
        raise ShellSyntaxError("unterminated heredoc")


def split_commands(command: str) -> list[list[str]] | None:
    lexer = ShellLexer(command)
    try:
        lexer.read_commands()
    except (ShellSyntaxError, RecursionError):
        return None
    return lexer.commands


def starts_nested_shell(words: list[str]) -> bool:
    return words[0] == "." or any(os.path.basename(w) in NESTED_SHELL_WORDS for w in words)


def is_env_command_blocked(command: str) -> tuple[bool, str | None]:
    commands = split_commands(command)
    if commands is None or any(starts_nested_shell(words) for words in commands):
        raw_segments = [segment.split() for segment in COMMAND_SEPARATOR_RE.split(command)]
        commands = (commands or []) + [words for words in raw_segments if words]

    for words in commands:
        first = words[0]
        if first in ENV_LEAK_FIRST_TOKENS_ALWAYS:
            return True, first
        if first in ENV_LEAK_FIRST_TOKENS_BARE_ONLY and len(words) == 1:
            return True, first
    return False, None


def find_jq_filter(words: list[str]) -> str | None:
    tool = os.path.basename(words[0])
    if tool == "gh":
        for option, value in zip(words, words[1:]):
            if option in {"--jq", "-q"}:
                return value
        return None
    if tool not in {"jq", "yq"}:
        return None

    index = 1
    while index < len(words):
        word = words[index]
        if tool == "yq" and word in YQ_SUBCOMMANDS:
            index += 1
            continue
        if not word.startswith("-"):
            return word
        if JQ_FROM_FILE_RE.match(word):
            return None
        index += 1 + JQ_OPTION_VALUE_COUNTS.get(word, 0)
    return None


def extract_jq_field_tokens(command: str, cwd: str) -> list[str]:
    out = []
    for words in split_commands(command) or []:
        jq_filter = find_jq_filter(words)
        # yq can read files: with its load operators, or when its only argument is a file.
        if not jq_filter or "load" in jq_filter or os.path.exists(os.path.join(cwd, jq_filter)):
            continue
        out.extend(t for t in extract_path_like_tokens(jq_filter) if JQ_FIELD_TOKEN_RE.match(t))
    return out


def extract_path_like_tokens(command: str) -> list[str]:
    raw = PATH_TOKEN_SPLIT_RE.split(command)
    out = []
    for tok in raw:
        if not tok:
            continue
        tok = tok.lstrip("=")
        if not tok or tok.startswith("-"):
            continue
        if "/" in tok or tok.startswith("~") or tok.startswith("."):
            out.append(tok)
            continue
        if any(p.search(tok) for p in PRIVATE_KEY_FILENAME_PATTERNS):
            out.append(tok)
    return out


def is_bash_command_blocked(command: str, cwd: str) -> tuple[bool, str | None]:
    blocked, match = is_env_command_blocked(command)
    if blocked:
        return True, f"'{match}' command is not allowed (would leak environment variables)"

    tokens = extract_path_like_tokens(command)
    for field_token in extract_jq_field_tokens(command, cwd):
        if field_token in tokens:
            tokens.remove(field_token)

    for token in tokens:
        b, reason = classify_path(token, cwd)
        if b:
            return True, f"command references a private key ({reason})"

    return False, None


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0

    tool_name = payload.get("tool_name", "")
    tool_input = payload.get("tool_input") or {}
    cwd = payload.get("cwd") or os.getcwd()

    if tool_name == "Bash":
        command = tool_input.get("command", "") or ""
        blocked, reason = is_bash_command_blocked(command, cwd)
        if blocked:
            sys.stderr.write(
                f"Blocked by security-guard hook: {reason}. Command: {command}\n"
            )
            return 2
        return 0

    if tool_name in {"Read", "Edit", "Write", "MultiEdit"}:
        file_path = tool_input.get("file_path", "") or tool_input.get("filePath", "") or ""
        blocked, reason = classify_path(file_path, cwd)
        if blocked:
            sys.stderr.write(f"Blocked by security-guard hook: {reason}\n")
            return 2
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
