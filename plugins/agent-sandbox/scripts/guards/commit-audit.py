#!/usr/bin/env python3
"""Ask the user before a Bash command creates a Git commit."""

from __future__ import annotations

import json
import re
import sys

COMMAND_PREFIX_RE = r"(?:^|[;&|]\s*|\n\s*)"
COMMAND_WRAPPER_RE = r"(?:(?:sudo|env|command|builtin|exec)\s+)*"
GIT_EXECUTABLE_RE = r"(?:[\w./-]+/)?git"
GIT_OPTION_RE = r"(?:--?[A-Za-z][\w-]*(?:=(?:[^\s;&|]+)|\s+[^\s;&|]+)?\s+)*"
COMMIT_SUBCOMMAND_RE = r"(?:commit|ci)(?=\s|$|[;&|])"
COMMIT_ATTEMPT_RE = re.compile(
    COMMAND_PREFIX_RE
    + COMMAND_WRAPPER_RE
    + GIT_EXECUTABLE_RE
    + r"\s+"
    + GIT_OPTION_RE
    + COMMIT_SUBCOMMAND_RE,
    re.IGNORECASE,
)


def is_commit_attempt(command: str) -> bool:
    return bool(COMMIT_ATTEMPT_RE.search(command))


def ask_before_commit() -> None:
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "ask",
                    "permissionDecisionReason": (
                        "This command creates a Git commit. Approve it only if you asked for it."
                    ),
                }
            }
        )
    )


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0

    if payload.get("tool_name") != "Bash":
        return 0

    command = (payload.get("tool_input") or {}).get("command", "") or ""
    if is_commit_attempt(command):
        ask_before_commit()

    return 0


if __name__ == "__main__":
    sys.exit(main())
