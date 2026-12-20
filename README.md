# ai-dev-harness

Skills for everyday development work. They do not depend on one repository: each skill reads the rules of
the repository where it runs (`AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, the PR template) and uses
defaults when it finds none.

## Plugins

| Plugin     | Skills                 | What it does                                                                  |
| ---------- | ---------------------- | ----------------------------------------------------------------------------- |
| `pr-tools` | `write-pr-description` | Writes PR titles and descriptions that a reviewer understands in one minute. |

## Install

### Claude Code

```sh
/plugin marketplace add brtbrt/ai-dev-harness
/plugin install pr-tools@ai-dev-harness
```

### Codex CLI

```sh
codex plugin marketplace add brtbrt/ai-dev-harness
codex plugin add pr-tools@ai-dev-harness
```

Start a new session after the install. The Codex IDE extension does not load plugins. To use a skill there,
copy its folder into `~/.agents/skills/` or into the `.agents/skills/` folder of a repository.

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
