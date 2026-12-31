# ai-dev-harness

**Plugins that make a coding agent a better teammate:** pull requests that are easy to read, reviews where the
human stays in control, answers in plain English, and a sandbox to run the agent in.

They work in any repository. The pull request skills read your rules first (`AGENTS.md`, `CLAUDE.md`,
`CONTRIBUTING.md`, the PR template) and use their own defaults only when they find none.

## What do you need?

| I want to...                                          | Plugin                                                    | Claude Code | Codex |
| ----------------------------------------------------- | --------------------------------------------------------- | :---------: | :---: |
| 📝 Write a PR that people understand in one minute     | [`pr-tools`](#-pr-tools-write-a-pull-request)             |     ✅      |  ✅   |
| 🔍 Review a PR with a guide next to me                 | [`pr-tools`](#-pr-tools-review-a-pull-request)            |     ✅      |  ✅   |
| 💬 Get answers in short, simple English                | [`ste100-writing`](#-ste100-writing-simple-english)       |     ✅      |  ✅   |
| 📦 Run Claude without giving it my whole Mac           | [`agent-sandbox`](#-agent-sandbox-run-claude-in-a-sandbox) |     ✅      |   -   |

```mermaid
flowchart LR
    code[Write code] -->|"in a sandbox"| sandbox["📦 agent-sandbox"]
    sandbox -->|"open a PR"| write["📝 write-pr-description"]
    write -->|"a coworker reviews it"| review["🔍 review-companion"]
    ste["💬 ste100-writing"] -.->|"simple English at any step"| code
```

Each plugin works alone. Install only the ones that you want.

## Install

**Claude Code**

```text
/plugin marketplace add brtbrt/ai-dev-harness

/plugin install pr-tools@ai-dev-harness
/plugin install ste100-writing@ai-dev-harness
/plugin install agent-sandbox@ai-dev-harness
```

<details>
<summary><b>Codex CLI</b></summary>

```sh
codex plugin marketplace add brtbrt/ai-dev-harness
codex plugin add pr-tools@ai-dev-harness
codex plugin add ste100-writing@ai-dev-harness
```

The Codex IDE extension does not load plugins. To use a skill there, copy its folder into `~/.agents/skills/`
or into the `.agents/skills/` folder of a repository.

</details>

Start a new session after the install.

---

## 📝 pr-tools: write a pull request

Reviewers have little time. This skill writes the title and the description for them: context first, then the
change, then one example.

**Try it:** ask your agent to *"open a PR for this branch"*, or call `/pr-tools:write-pr-description`.

<details>
<summary><b>See an example of the result</b></summary>

> **feat(Table): sortable columns**
>
> Today a product that wants sortable columns must build its own header buttons.
>
> Now a column can be sortable. The Table shows the sort, and the product orders `content`.
>
> ```tsx
> <Table
>   heading={['Name', {title: 'Date', sortable: true}]}
>   sort={{column: 1, direction: 'ascending'}} // or null
>   onSortChange={setSort}
>   content={rowsSortedByTheProduct}
> />
> ```
>
> Backward compatible.
>
> Ref: #1804

</details>

<details>
<summary><b>Teach it the rules of your repository</b></summary>

Put them in the `AGENTS.md` or `CLAUDE.md` of the repository. For example:

```markdown
## Pull requests

- Add the `AI` label when an AI agent wrote the code.
- Add the `@my-org/my-reviewers` team as reviewer.
- For a visual change, add a link to the Storybook story.
```

</details>

## 🔍 pr-tools: review a pull request

The agent does the homework. **You are the reviewer:** you understand the change, form your opinion, and send the
review yourself.

```mermaid
flowchart LR
    problem[Problem] --> solution[Solution] --> code[Code] --> view["Your view"] --> findings["Its findings"] --> draft["Draft review"]
    draft -->|"you send it"| github[GitHub]
```

It gives one stage per message and waits for you. It shows its own findings only after you gave your view, so it
does not influence you.

**Try it:** open a session in your clone of the repository.

- **Claude Code:** `/pr-tools:review-companion 123`
- **Codex:** `$review-companion 123`

You need `git`, the GitHub CLI (`gh`) and `python3`.

<details>
<summary><b>What happens to my clone and my notes?</b></summary>

- It asks first where to check out the PR: in your clone, only if it is clean, or in a separate folder.
- It keeps your remarks in `.git/review-companion/`, where Git never commits them.
- At the end it prepares the summary, the line comments, and one `gh` command that creates them on GitHub as a
  draft. You run the command and submit the review.

</details>

<details>
<summary><b>Can it publish something by accident?</b></summary>

In Claude Code, a hook blocks commands that publish, push or lose local work, from the call of the skill until
`/clear` or a new session. If you resume a session, call the skill again to start the hook.

The hook inspects `git` and `gh` only, so it prevents mistakes, but it is not a sandbox. Codex does not run it:
there, only the text of the skill sets the limits.

</details>

## 💬 ste100-writing: simple English

ASD-STE100 Simplified Technical English is the controlled English of aerospace documentation: short sentences,
active voice, one word for one meaning. Non-native readers understand it quickly.

| Before                                                                                        | After                                                      |
| --------------------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| The cache should probably be blown away prior to kicking off the build, otherwise it may break. | Delete the cache before you start the build. If you do not, the build can fail. |

**Try it:** ask your agent to *"rewrite this in STE"*.

<details>
<summary><b>Use it for every answer</b></summary>

- **Claude Code:** run `/output-style`, or open `/config`, and select `ste100-writing:STE100`.
- **Codex and other agents:** they have no output styles. Add these lines to `~/.codex/AGENTS.md`, or to the
  `AGENTS.md` of a repository:

  ```markdown
  ## Writing style

  Use the `ste100` skill for every answer to the user: ASD-STE100 Simplified Technical English.
  The rules do not apply to code, commands, file content or commit messages.
  ```

</details>

## 📦 agent-sandbox: run Claude in a sandbox

Claude runs in a small virtual machine ([Docker Sandboxes](https://docs.docker.com/ai/sandboxes/)), one for each
project. It can install packages, start servers and use its own browser there, and it does not see the rest of your
Mac.

```mermaid
flowchart LR
    subgraph mac["Your Mac"]
        you["Terminal or Swttch"] -->|"starts"| wrapper[claude-sbx]
        project[("Project folder")]
        guards
        keychain[("LiteLLM key<br/>in the Keychain")]
        gateway["sbx network gateway"]
        keychain -->|"adds the key"| gateway
    end
    subgraph vm["Sandbox"]
        claude["Claude, Node.js, Firefox"]
    end
    wrapper -->|"runs Claude in"| claude
    guards[("Guard hooks")] -->|"mounted read-only"| claude
    claude <-->|"reads and writes"| project
    claude -->|"web requests"| gateway
    gateway -->|"allowed domains only"| internet((Internet))
```

It works in the terminal and in the Swttch plugin for JetBrains, with a Claude subscription or with a LiteLLM
gateway.

### Is it worth it?

A sandbox gives you safety, and costs you some comfort. Know both before you start:

| 👍 What you get                                                                     | 👎 What it costs                                                                                     |
| ---------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| **Your Mac is safer.** Claude sees one project, not your home folder                | **Your tools are not there.** The sandbox needs its own Node.js, Firefox and any other tool you use  |
| **Fewer interruptions.** Claude works without asking before each command            | **Servers are not on your `localhost`.** You must expose each port, for example for Storybook        |
| **Your LiteLLM key stays out.** Claude only gets a placeholder                       | **Your setup stays on the Mac.** Your plugins, MCP servers and most settings do not apply            |
| **You control the network.** Claude only reaches the domains that you allow         | **Some things are blocked at first.** You may need to allow a domain or connect GitHub               |
| **Easy to throw away.** If something breaks, remove the sandbox and create a new one | **It uses disk space and time.** Each project needs several GB, and a few minutes to create          |

`claude-sandbox create` already installs Node.js, npm, yarn, pnpm, Firefox and `pr-tools`. For the rest:

| I need...                      | Do this                                                                                     |
| ------------------------------ | ------------------------------------------------------------------------------------------- |
| Another tool                   | Ask Claude to install it, or run `claude-sandbox run sudo apt-get install -y <package>`      |
| To open a server on my Mac     | `claude-sandbox expose 6006`. The server must listen on all the interfaces                  |
| A domain that is blocked       | `sbx policy allow network --sandbox <name> <domain>`                                        |
| `gh` and `git push`            | `sbx secret set github --sandbox <name> -t "$(gh auth token)"`                              |
| Signed commits                 | Commit on your Mac: your signing key is not in the sandbox                                  |

> [!WARNING]
> The sandbox runs Linux, but it shares the project folder with your Mac. Some npm packages install files for one system
> only. If a tool fails after you change from one to the other, install the dependencies again. Xcode and the iOS
> simulators only work on your Mac.

**Use it** when Claude works alone for a long time, or with code that you do not trust yet. **Skip it** for a quick
question, or when the work needs apps of your Mac.

**You need:** a Mac with Apple silicon, macOS 14 or later, and a Docker account. You do not need Docker Desktop.

### Set it up

**1. Prepare your Mac, once.** Call the skill in Claude Code. It checks what is missing and guides you:

```text
/agent-sandbox:setup-sandbox
```

**2. Create a sandbox** in the root folder of your project. It takes a few minutes:

```sh
claude-sandbox create
```

**3. Select your login:**

| You have...           | Run                                                       |
| --------------------- | --------------------------------------------------------- |
| A Claude subscription | `claude-sandbox login`, once for each sandbox             |
| A LiteLLM gateway     | `use-claude-with litellm`, once. It also changes Claude on your Mac |

**4. Start Claude** in the same folder:

```sh
claude-sbx
```

In Swttch, set "CLI Path" to the absolute path of `~/.local/bin/claude-sbx` and start a new chat.

> [!IMPORTANT]
> In a project without a sandbox, `claude-sbx` starts Claude **on your Mac**, with your own settings. So Swttch
> works in all your projects, but only the ones with a sandbox are isolated.

<details>
<summary><b>What can Claude still reach? Read this once</b></summary>

By default, Claude does **not** ask before each command in the sandbox. The sandbox is the limit, so know what is
inside it:

| Claude can...                                               | Claude cannot...                                     |
| ----------------------------------------------------------- | ---------------------------------------------------- |
| Change or delete every file of the project                  | See your other projects or the rest of your home folder |
| Read and write the chat history of this project             | Read the chats of other projects                     |
| Connect to the domains that your `sbx` policy allows        | Read your LiteLLM key: it only gets a placeholder    |

- **Read the diff before you run or commit it.** Claude can change scripts and Git hooks that later run on your Mac.
- **Secrets in the project are visible,** for example in a `.env` file.
- **In a project without a sandbox,** Claude runs on your Mac. If Swttch asks to bypass the permissions there,
  `claude-sbx` changes that to `auto`. If `sbx` itself fails, Claude does not start.

Two hooks also run in each chat of `claude-sbx` in a sandbox:

| Hook             | What it does                                                          |
| ---------------- | --------------------------------------------------------------------- |
| `commit-audit`   | Asks you before each Git commit                                       |
| `security-guard` | Blocks private keys, and commands that print environment variables    |

`claude-sbx` installs them as managed settings at each start, so the settings of a project cannot turn them off. They
prevent mistakes, but they cannot stop every way around them: for example, they do not see what a script does. Before
your first `claude-sbx` chat, `claude-sandbox login` has no hooks, so use it only to log in.

</details>

<details>
<summary><b>Which of my Claude settings apply in the sandbox?</b></summary>

Only your login, your model, and two preferences: `spinnerVerbs` and `theme`. The sandbox never sees the
`~/.claude/settings.json` of your Mac. Each time you start a chat, `claude-sbx` reads that file and passes on only
these values:

```mermaid
flowchart LR
    settings["~/.claude/settings.json<br/>on your Mac"] -->|"read at each start"| wrapper[claude-sbx]
    wrapper -->|"login, model, spinnerVerbs, theme"| chat["Chat in the sandbox"]
    settings -.->|"everything else"| mac["Stays on your Mac"]
```

| You change on your Mac                                       | Chat already open | Next `claude-sbx` chat |
| ------------------------------------------------------------ | ----------------- | ---------------------- |
| The login (`use-claude-with`), model, spinner verbs or theme | No change         | ✅ Uses the new value  |
| Your hooks, plugins, permissions, output style...            | No change         | No change              |

- You do not need to create the sandbox again after you change the login.
- It works in one direction: Claude in the sandbox cannot change the settings of your Mac.
- With a subscription, you log in once in each sandbox (`claude-sandbox login`). That login stays in the sandbox.

</details>

<details>
<summary><b>Which of my Claude settings apply in the sandbox?</b></summary>

Only your login and your model. The sandbox never sees the `~/.claude/settings.json` of your Mac. Each time you start a
chat, `claude-sbx` reads that file and passes on only what the sandbox needs:

```mermaid
flowchart LR
    settings["~/.claude/settings.json<br/>on your Mac"] -->|"read at each start"| wrapper[claude-sbx]
    wrapper -->|"model, LiteLLM address, placeholder for the key"| chat["Chat in the sandbox"]
    settings -.->|"everything else"| mac["Stays on your Mac"]
```

| You change on your Mac                                       | Chat already open | Next `claude-sbx` chat |
| ------------------------------------------------------------ | ----------------- | ---------------------- |
| The login (`use-claude-with`) or the model                   | No change         | ✅ Uses the new value  |
| Your hooks, plugins, permissions, theme, output style...     | No change         | No change              |

- You do not need to create the sandbox again after you change the login.
- It works in one direction: Claude in the sandbox cannot change the settings of your Mac.
- With a subscription, you log in once in each sandbox (`claude-sandbox login`). That login stays in the sandbox.

</details>

<details>
<summary><b>All the commands</b></summary>

Run them in the root folder of the project.

| Command                              | What it does                                                        |
| ------------------------------------ | ------------------------------------------------------------------- |
| `claude-sbx`                         | Starts Claude in the sandbox. It takes the same options as `claude` |
| `use-claude-with litellm`            | Uses LiteLLM in new chats, on your Mac and in the sandboxes         |
| `use-claude-with subscription`       | Goes back to your subscription and your previous model              |
| `claude-sandbox check`               | Shows what is ready and what is missing                             |
| `claude-sandbox status`              | Shows the sandbox and its name                                      |
| `claude-sandbox run yarn storybook`  | Runs a command in the sandbox                                       |
| `claude-sandbox expose 6006`         | Opens a port at `http://localhost:6006`, for your Mac only          |
| `claude-sandbox unexpose 6006`       | Closes it                                                           |
| `claude-sandbox install-tools`       | Updates Node.js, Firefox and `pr-tools` in the sandbox              |
| `claude-sandbox connect-litellm`     | Connects LiteLLM to a sandbox that is older than its configuration  |
| `claude-sandbox remove`              | Deletes the sandbox, but not the project or its chat history        |

A server in the sandbox must listen on all the interfaces, not only on `localhost`. Vite needs `--host`, for
example.

</details>

<details>
<summary><b>How does the LiteLLM login work?</b></summary>

Your key never enters the sandbox. Claude sends a placeholder, and `sbx` replaces it on your Mac, only in the
requests to LiteLLM:

```mermaid
sequenceDiagram
    participant C as Claude in the sandbox
    participant S as sbx on your Mac
    participant K as Keychain
    participant L as LiteLLM
    C->>S: request with the placeholder
    S->>K: read the key
    K-->>S: key
    S->>L: request with the real key
    L-->>C: answer
```

`setup` asks for the address, the model and your key. Ask your team for the first two. They stay on your Mac, in
`~/.config/claude-sandbox`, and the key goes to the Keychain.

**Where is my key?** In the Keychain, the password store of macOS. You do not need to prepare anything: `setup` creates
an entry with the name `litellm-api-key`, or keeps the one that you already have.

- **Why not an environment variable or `settings.json`?** They hold the key as plain text, which is easy to leak or to
  commit by accident. The Keychain encrypts it.
- **Use your own key.** Do not share it with your team.
- **Know the limit:** the sandbox cannot read the Keychain, but other programs on your Mac that run as your user may be
  able to read this entry.

```sh
# Check that the entry exists, without showing the key
security find-generic-password -s litellm-api-key
```

To replace the key, run `claude-sandbox setup` again.

</details>

<details>
<summary><b>Something does not work</b></summary>

| Problem                                    | Solution                                                                              |
| ------------------------------------------ | ------------------------------------------------------------------------------------- |
| `claude-sandbox: command not found`        | Add `~/.local/bin` to your `PATH`                                                     |
| Claude runs on your Mac, not in the sandbox | Run `claude-sandbox create` in the folder where you start the chat                    |
| LiteLLM answers 401                        | Run `claude-sandbox connect-litellm`                                                  |
| A website or a registry answers 403        | `sbx policy allow network --sandbox <name> <domain>`. `claude-sandbox status` has the name |
| `gh` or `git push` fails in the sandbox    | `sbx secret set github --sandbox <name> -t "$(gh auth token)"`                        |
| `Keychain Error (100028)`                  | The disk of your Mac is full                                                          |

</details>

<details>
<summary><b>Update or uninstall</b></summary>

**Update:** update the plugin, then call `/agent-sandbox:setup-sandbox` and run the `setup` command that it gives.
The commands are a copy, so they do not change until you do this.

**Uninstall:**

```sh
use-claude-with subscription     # if you use LiteLLM
claude-sandbox remove            # in each project that has a sandbox
rm ~/.local/bin/{claude-sandbox,claude-sbx,use-claude-with}
rm -r ~/.local/share/claude-sandbox ~/.config/claude-sandbox
security delete-generic-password -s litellm-api-key   # if you use LiteLLM
```

Then remove the plugin in `/plugin`.

</details>

---

## Contribute

```text
.claude-plugin/marketplace.json    the list of plugins
plugins/
├── pr-tools/                      skills: write-pr-description, review-companion
├── ste100-writing/                skill: ste100, output style: STE100
└── agent-sandbox/                 skill: setup-sandbox, and the scripts of the sandbox
```

- **Run the tests** after you change a script:

  ```sh
  python3 plugins/pr-tools/skills/review-companion/scripts/test_review_guard.py
  python3 plugins/agent-sandbox/scripts/test_claude_sandbox.py
  ```

- **Keep the two STE100 files equal:** the output style (`plugins/ste100-writing/output-styles/ste100.md`) and the
  skill (`plugins/ste100-writing/skills/ste100/SKILL.md`) hold the same rules.
- **Keep the scripts of `agent-sandbox` compatible with bash 3.2,** the version of macOS.

## License

[AGPL-3.0-only](./LICENSE)

---

<p align="center">
  <a href="https://www.bertamini.net"><img src=".github/assets/signature.svg" width="48" alt="Matteo Bertamini's signature: a hand-drawn smiley face"></a>
</p>
