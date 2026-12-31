---
name: setup-sandbox
description: Guide the user through the setup of a Docker sandbox for Claude Code on macOS (sbx, the claude-sbx command, a LiteLLM gateway, the Swttch plugin for JetBrains), or find out why that setup does not work. Use it when the user wants to run Claude in a sandbox, or asks about claude-sandbox, claude-sbx or use-claude-with.
---

# setup-sandbox

Guide the user from nothing to a first chat in a sandbox. The scripts of this plugin do the work. You explain
each step, and the user runs the steps that need a terminal.

The scripts are in `${CLAUDE_PLUGIN_ROOT}/scripts`.

## Limits

- **Never ask for a key, a token or a password, and never accept one in the chat.** `setup` asks for the
  LiteLLM key in the terminal and stores it in the Keychain. If the user pastes a key here, tell them to
  revoke it and to create a new one.
- **Do not run `setup`, `create`, `login` or `sbx login` yourself.** They ask questions, open a browser or take
  minutes. Give the user the command for their own terminal.
- **Do not edit `~/.claude/settings.json` by hand.** `use-claude-with` changes it and can restore it.
- **Do not install software without a yes.**

## Steps

Give one step at a time, and wait for the result.

1. **Check.** Run this command. It changes nothing:

   ```bash
   "${CLAUDE_PLUGIN_ROOT}/scripts/claude-sandbox" check
   ```

   If the machine is not a Mac with Apple silicon, say that this plugin does not support it, and stop. If this
   chat already runs in a sandbox (`$SANDBOX_NAME` has a value), tell the user to start Claude on the Mac.

2. **Install what is missing.** Show the commands that `check` gives. `sbx` needs a Docker account, but not
   Docker Desktop.

3. **Set up the Mac.** Give the user this command for their own terminal, with the full path:

   ```bash
   "${CLAUDE_PLUGIN_ROOT}/scripts/claude-sandbox" setup
   ```

   If their team uses a LiteLLM gateway, they need three things first: its address, the name of the model, and
   their own key. You do not know the address or the model. A coworker can give them.

   If they use other Claude plugins, `setup` also asks if they want them in the sandboxes, with their output style.
   Tell them that plugins can run their own scripts there, and that some do not work on Linux.

4. **Create the sandbox.** In the root folder of the project: `claude-sandbox create`.

5. **Select the login:**
   - Claude subscription: `claude-sandbox login`, once for each sandbox.
   - LiteLLM: `use-claude-with litellm`. This also changes Claude on the Mac.

6. **Start.** In the terminal: `claude-sbx`, in the root folder of the project. In Swttch: set "CLI Path" to the
   absolute path that `setup` showed, then start a new chat.

7. **Say what the sandbox does not protect.** Claude can still change every file of the project, and it does not
   ask before each command. The user must read the diff before they run or commit it. Hooks ask before a commit
   and block private keys, but they prevent mistakes, not attacks. In a project without a sandbox, `claude-sbx`
   starts Claude on the Mac.

## When something fails

| Problem                                      | Solution                                                                   |
| -------------------------------------------- | -------------------------------------------------------------------------- |
| `claude-sandbox: command not found`          | `~/.local/bin` is not in `PATH`. Run the check of step 1                   |
| Claude runs on the Mac, not in the sandbox   | Run `claude-sandbox create` in the same folder where the chat starts       |
| LiteLLM answers 401                          | Run `claude-sandbox connect-litellm` in the project                        |
| A website or a registry answers 403          | `sbx policy allow network --sandbox <name> <domain>`. `status` has the name |
| `gh` or `git push` fails in the sandbox      | `sbx secret set github --sandbox <name> -t "$(gh auth token)"`             |
| `Keychain Error (100028)`                    | The disk of the Mac is full                                                |
| The commands are old after a plugin update   | Run the command of step 3 again                                            |
