# ai-dev-harness

Skills for everyday development work. They do not depend on one repository: each skill reads the rules of
the repository where it runs (`AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, the PR template) and uses
defaults when it finds none.

## Plugins

| Plugin           | Contents                                       | What it does                                                                  |
| ---------------- | ---------------------------------------------- | ----------------------------------------------------------------------------- |
| `pr-tools`       | skill `write-pr-description`                   | Writes PR titles and descriptions that a reviewer understands in one minute. |
|                  | skill `review-companion`                       | Guides a human reviewer through a PR. The human writes and sends the review. |
| `ste100-writing` | output style `STE100`, skill `ste100`          | Makes the agent answer or rewrite text in ASD-STE100 Simplified English.     |

## Install

### Claude Code

```sh
/plugin marketplace add brtbrt/ai-dev-harness
/plugin install pr-tools@ai-dev-harness
/plugin install ste100-writing@ai-dev-harness
```

### Codex CLI

```sh
codex plugin marketplace add brtbrt/ai-dev-harness
codex plugin add pr-tools@ai-dev-harness
codex plugin add ste100-writing@ai-dev-harness
```

Start a new session after the install. The Codex IDE extension does not load plugins. To use a skill there,
copy its folder into `~/.agents/skills/` or into the `.agents/skills/` folder of a repository.

## Review a pull request with a companion

Open a session in your clone of the repository and call the skill:

- **Claude Code:** `/pr-tools:review-companion 123`
- **Codex:** `$review-companion 123`

The companion gives one stage per message and waits for you:

```text
problem -> solution -> code -> your view -> its findings -> one complete review
```

- It asks first where to check out the PR: in your clone, only if it is clean, or in a separate folder.
- It keeps your remarks in `.git/review-companion/`, where Git never commits them.
- It shows its own findings only after you gave your view.
- At the end it prepares the summary and the line comments, and one `gh` command that creates them on GitHub
  as a draft. You run the command and submit the review.

You need `git`, the GitHub CLI (`gh`) and `python3`.

In Claude Code, a hook blocks commands that publish, push or lose local work, from the call of the skill until
`/clear` or a new session. It inspects `git` and `gh` only, so it prevents mistakes but it is not a sandbox. If
you resume a session, call the skill again to start the hook. Codex does not run this hook: only the text of the
skill sets the limits there.

If you change `review-guard.py`, run its tests:

```sh
python3 plugins/pr-tools/skills/review-companion/scripts/test_review_guard.py
```

## STE100 for every answer

ASD-STE100 Simplified Technical English is the controlled English of aerospace documentation: short
sentences, active voice, one word for one meaning. Non-native readers understand it quickly.

- **Claude Code:** run `/output-style`, or open `/config`, and select `ste100-writing:STE100`. The style
  stays on for every answer.
- **Codex and other agents:** Codex has no output styles. Call the `ste100` skill when you need it ("rewrite
  this in STE"). To keep the style on, add these lines to `~/.codex/AGENTS.md` (or to the `AGENTS.md` of a
  repository):

  ```markdown
  ## Writing style

  Use the `ste100` skill for every answer to the user: ASD-STE100 Simplified Technical English.
  The rules do not apply to code, commands, file content or commit messages.
  ```

The output style (`plugins/ste100-writing/output-styles/ste100.md`) and the skill
(`plugins/ste100-writing/skills/ste100/SKILL.md`) hold the same rules. If you change one, change the other.

## Repository rules

Put the rules of a repository in its `AGENTS.md` or `CLAUDE.md`. The skills read them first. Example:

```markdown
## Pull requests

- Add the `AI` label when an AI agent wrote the code.
- Add the `@my-org/my-reviewers` team as reviewer.
- For a visual change, add a link to the Storybook story.
```

## License

[AGPL-3.0-only](./LICENSE)

---

<p align="center">
  <a href="https://www.bertamini.net"><img src=".github/assets/signature.svg" width="48" alt="Matteo Bertamini's signature: a hand-drawn smiley face"></a>
</p>
