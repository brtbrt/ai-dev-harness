#!/usr/bin/env python3
"""Run with: python3 test_review_guard.py"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

GUARD_PATH = Path(__file__).with_name("review-guard.py")

ALLOWED = [
    "gh pr view 12 --json title,body",
    "gh pr -R acme/shop view 12",
    "gh pr diff 12 | rg 'git push'",
    "gh api repos/acme/shop/pulls/12/comments --paginate",
    "gh api -X GET search/issues -f q=bug",
    "gh api graphql -f query='query($n:Int!){ node(id:$n){ id } }' -F n=1",
    "git fetch origin main",
    "git fetch origin pull/12/head && git rev-parse FETCH_HEAD",
    "git -c core.hooksPath=/dev/null worktree add --detach ~/.cache/review-companion/shop-pr-12 abc123",
    "git worktree remove --force ~/.cache/review-companion/shop-pr-12",
    "git -C /tmp/shop diff origin/main...abc123 -- src",
    "git branch --show-current",
    "git branch",
    "git reflog -5",
    "git stash list",
    "git show origin/main:AGENTS.md 2>/dev/null",
    "rg git src; echo 'gh pr merge'",
    "npm test",
]

BLOCKED = [
    "gh pr review 12 --approve",
    "gh pr comment 12 --body hi",
    "gh pr -R acme/shop merge 12",
    "gh pr checkout 12 --force",
    "gh pr checkout -f 12",
    "gh pr view 12 && gh pr close 12",
    "gh pr view 12\ngh issue comment 3 -b hi",
    "gh api repos/acme/shop/issues/12/comments -f body=hi",
    "gh api -XPOST repos/acme/shop/pulls/12/reviews",
    "gh api repos/acme/shop/pulls/12/reviews --input /tmp/pr-12.review.json --jq .html_url",
    "gh api --method=DELETE repos/acme/shop/issues/comments/1",
    "gh api graphql -f query='mutation { addComment { id } }'",
    "gh api graphql -F query=@review.graphql",
    "GH_TOKEN=x /opt/homebrew/bin/gh pr review 12",
    'echo "$(gh pr review 12 --approve)"',
    "git push origin HEAD",
    "git -C /tmp/shop commit -m wip",
    "git checkout main",
    "git switch main",
    "git switch --detach abc123 --force",
    "git stash",
    "git stash pop",
    "git reflog expire --all",
    "git branch -D feature",
    "git fetch origin main:main",
    "git worktree remove --force ../other",
    "git worktree add ~/.cache/review-companion/../../work abc123",
    "cat <<EOF\nit's\nEOF\ngh pr review 12",
]


CHECKOUTS = ["gh pr checkout 12", "git fetch origin pull/12/head && git switch --detach abc123"]


def run_guard(command: str, cwd: str = "/") -> int:
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": cwd})
    return subprocess.run(
        [sys.executable, str(GUARD_PATH)], input=payload, text=True, capture_output=True
    ).returncode


class ReviewGuardTest(unittest.TestCase):
    def test_allows_read_only_commands(self):
        for command in ALLOWED:
            with self.subTest(command=command):
                self.assertEqual(run_guard(command), 0)

    def test_blocks_publishing_and_checkout_changes(self):
        for command in BLOCKED:
            with self.subTest(command=command):
                self.assertEqual(run_guard(command), 2)

    def test_checks_out_only_in_a_clean_clone(self):
        with tempfile.TemporaryDirectory() as clone:
            tracked = Path(clone, "tracked.txt")
            tracked.write_text("committed")
            git = ["git", "-C", clone, "-c", "user.name=test", "-c", "user.email=test@example.com",
                   "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"]
            for args in (["init", "-q"], ["add", "."], ["commit", "-qm", "initial"]):
                subprocess.run([*git, *args], check=True)
            Path(clone, "untracked.txt").write_text("notes")

            for command in CHECKOUTS:
                with self.subTest(state="clean", command=command):
                    self.assertEqual(run_guard(command, clone), 0)

            tracked.write_text("work in progress")
            for command in [*CHECKOUTS, f"cd {clone} && gh pr checkout 12"]:
                with self.subTest(state="changed", command=command):
                    self.assertEqual(run_guard(command, clone), 2)
            self.assertEqual(run_guard(f"cd {clone} && gh pr checkout 12"), 2)


if __name__ == "__main__":
    unittest.main()
