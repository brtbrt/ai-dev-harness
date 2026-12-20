# ai-dev-harness

Skills for everyday development work. They do not depend on one repository: each skill reads the rules of
the repository where it runs (`AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, the PR template) and uses
defaults when it finds none.

## Plugins

| Plugin           | Contents                                       | What it does                                                                  |
| ---------------- | ---------------------------------------------- | ----------------------------------------------------------------------------- |
| `pr-tools`       | skill `write-pr-description`                   | Writes PR titles and descriptions that a reviewer understands in one minute. |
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
