#!/usr/bin/env python3
"""Run with: python3 test_claude_sandbox.py

It replaces sbx, claude, security and uname, and uses a temporary home folder, so it changes nothing.
Set TEST_BASH to test with another version of bash.
"""

import json
import os
import pty
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPTS_PATH = Path(__file__).resolve().parent
BASH = os.environ.get("TEST_BASH") or shutil.which("bash")

RECORDER = """#!/bin/sh
{ printf '%s' "$(basename "$0")"; for a in "$@"; do printf '\\037%s' "$a"; done; printf '\\036'; } >>"$CALLS_PATH"
"""
UNAME = """#!/bin/sh
if [ "$1" = -m ]; then echo arm64; else echo Darwin; fi
"""
SBX = RECORDER + """
if [ "$1" = ls ]; then cat "$SANDBOXES_PATH"; fi
"""
SECURITY = RECORDER + """
if [ "$1" = find-generic-password ]; then exit 44; fi
"""


class SandboxTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve()
        self.home = root / "home"
        self.project = root / "home" / "code" / "my shop"
        self.stubs = root / "stubs"
        self.callsPath = root / "calls"
        self.sandboxesPath = root / "sandboxes"
        self.sandboxesPath.write_text("another-sandbox\n")
        self.settingsPath = self.home / ".claude" / "settings.json"
        self.project.mkdir(parents=True)
        self.stubs.mkdir()
        self.settingsPath.parent.mkdir()
        self.addStub("sbx", SBX)
        self.addStub("claude", RECORDER)
        self.addStub("security", SECURITY)
        self.addStub("uname", UNAME)

    def addStub(self, name, content):
        path = self.stubs / name
        path.write_text(content)
        path.chmod(0o755)

    def run_script(self, name, *arguments, answers=None, cwd=None, scripts=SCRIPTS_PATH):
        environment = {
            "HOME": str(self.home),
            "USER": "sam",
            "PATH": f"{self.stubs}:{os.environ['PATH']}",
            "CALLS_PATH": str(self.callsPath),
            "SANDBOXES_PATH": str(self.sandboxesPath),
        }
        command = [BASH, str(scripts / name), *arguments]
        options = {
            "env": environment, "cwd": cwd or self.project, "text": True,
            "stdout": subprocess.PIPE, "stderr": subprocess.STDOUT, "timeout": 30,
        }
        if answers is None:
            return subprocess.run(command, stdin=subprocess.DEVNULL, **options)

        controller, terminal = pty.openpty()
        try:
            os.write(controller, "".join(f"{answer}\n" for answer in answers).encode())
            return subprocess.run(command, stdin=terminal, **options)
        finally:
            os.close(controller)
            os.close(terminal)

    def calls(self):
        if not self.callsPath.exists():
            return []
        return [call.split("\x1f") for call in self.callsPath.read_text().split("\x1e")[:-1]]

    def addSandbox(self):
        script = 'source "$1"; sandboxNameFor "$2"'
        command = [BASH, "-c", script, "bash", str(SCRIPTS_PATH / "common.sh"), str(self.project)]
        name = subprocess.check_output(command, text=True, env={"HOME": str(self.home), "PATH": os.environ["PATH"]})
        self.sandboxesPath.write_text(f"another-sandbox\n{name}")

    def installCommands(self):
        result = self.run_script("claude-sandbox", "setup", answers=["n"])
        self.assertEqual(result.returncode, 0, result.stdout)
        self.callsPath.unlink(missing_ok=True)

    def setUpLitellm(self):
        result = self.run_script(
            "claude-sandbox", "setup", answers=["y", "https://llm.example.com:8443/", "team-opus[1m]"]
        )
        self.assertEqual(result.returncode, 0, result.stdout)
        self.callsPath.unlink()

    def settings(self):
        return json.loads(self.settingsPath.read_text())


class SetupTest(SandboxTest):
    def test_installs_the_commands_outside_the_plugin_folder(self):
        result = self.run_script("claude-sandbox", "setup", answers=["n"])

        self.assertEqual(result.returncode, 0, result.stdout)
        installed = self.home / ".local/share/claude-sandbox"
        for name in ["claude-sandbox", "claude-sbx", "use-claude-with"]:
            self.assertEqual((self.home / ".local/bin" / name).resolve(), installed / name)
            self.assertTrue(os.access(installed / name, os.X_OK))
        self.assertTrue((installed / "common.sh").exists())
        guards = json.loads((installed / "guards/settings.json").read_text())["hooks"]["PreToolUse"]
        for guard in guards:
            command = Path(guard["hooks"][0]["command"])
            self.assertEqual(str(command.parent), "/home/agent/agent-sandbox-guards")
            self.assertTrue(os.access(installed / "guards" / command.name, os.X_OK))
        self.assertFalse(self.settingsPath.exists())

    def test_can_run_again_from_the_installed_command(self):
        self.run_script("claude-sandbox", "setup", answers=["n"])
        result = self.run_script("claude-sandbox", "setup", answers=["n"], scripts=self.home / ".local/bin")

        self.assertEqual(result.returncode, 0, result.stdout)

    def test_does_not_replace_a_command_of_the_user(self):
        existing = self.home / ".local/bin/claude-sbx"
        existing.parent.mkdir(parents=True)
        existing.write_text("mine")

        self.assertNotEqual(self.run_script("claude-sandbox", "setup", answers=["n"]).returncode, 0)
        self.assertEqual(existing.read_text(), "mine")

    def test_asks_before_it_replaces_a_link_of_the_user(self):
        existing = self.home / ".local/bin/claude-sbx"
        existing.parent.mkdir(parents=True)
        existing.symlink_to("/dotfiles/claude-sbx")

        self.assertNotEqual(self.run_script("claude-sandbox", "setup", answers=["n"]).returncode, 0)
        self.assertEqual(os.readlink(existing), "/dotfiles/claude-sbx")
        self.assertEqual(self.run_script("claude-sandbox", "setup", answers=["y", "n"]).returncode, 0)
        self.assertNotEqual(os.readlink(existing), "/dotfiles/claude-sbx")

    def test_needs_a_terminal(self):
        self.assertIn("in a terminal", self.run_script("claude-sandbox", "setup").stdout)

    def test_saves_the_litellm_profile_without_the_key(self):
        result = self.run_script("claude-sandbox", "setup", answers=["y", "https://llm.example.com/", "team-opus"])

        self.assertEqual(result.returncode, 0, result.stdout)
        profile = json.loads((self.home / ".config/claude-sandbox/litellm.json").read_text())
        self.assertEqual(profile["env"]["ANTHROPIC_BASE_URL"], "https://llm.example.com")
        self.assertEqual(profile["model"], "team-opus")
        # -w must be last and without a value: that is how the Keychain asks for the key itself.
        self.assertIn(
            ["security", "add-generic-password", "-U", "-a", "sam", "-s", "litellm-api-key", "-w"], self.calls()
        )

    def test_check_never_calls_sbx(self):
        result = self.run_script("claude-sandbox", "check")

        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("sbx", [call[0] for call in self.calls()])


class SharedPluginsTest(SandboxTest):
    def setUp(self):
        super().setUp()
        self.settingsPath.write_text(json.dumps({
            "outputStyle": "team:short",
            "enabledPlugins": {
                "style@team": True, "tool@private": True, "local@folder": True, "off@team": False,
                "agent-sandbox@ai-dev-harness": True, "pr-tools@ai-dev-harness": True,
            },
            "extraKnownMarketplaces": {
                "team": {"source": {"source": "github", "repo": "acme/plugins"}},
                "private": {"source": {"source": "git", "url": "git@github.com:acme/private.git"}},
                "folder": {"source": {"source": "directory", "path": "/Users/sam/plugins"}},
                "ai-dev-harness": {"source": {"source": "github", "repo": "brtbrt/ai-dev-harness"}},
            },
        }))

    def setUpPlugins(self, answer):
        result = self.run_script("claude-sandbox", "setup", answers=["n", answer])
        self.assertEqual(result.returncode, 0, result.stdout)
        return result.stdout

    def installedPlugins(self):
        result = self.run_script("claude-sandbox", "install-tools")
        self.assertEqual(result.returncode, 0, result.stdout)
        return [call[-3:] for call in self.calls() if call[:2] == ["sbx", "exec"] and call[-4] == "sh"]

    def outputStyle(self):
        self.addSandbox()
        self.run_script("claude-sbx")
        call = self.calls()[-1]
        return json.loads(call[call.index("--settings") + 1]).get("outputStyle")

    def test_shares_the_enabled_plugins_after_a_yes(self):
        output = self.setUpPlugins("y")
        self.assertIn("style@team", output)
        self.assertNotIn("off@team", output)
        self.assertNotIn("agent-sandbox@", output)

        self.assertEqual(self.installedPlugins(), [
            ["acme/plugins", "team", "style@team"],
            ["https://github.com/acme/private.git", "private", "tool@private"],
        ])
        self.assertEqual(self.outputStyle(), "team:short")

    def test_shares_nothing_after_a_no(self):
        self.setUpPlugins("y")
        self.setUpPlugins("n")
        self.assertEqual(self.installedPlugins(), [])
        self.assertIsNone(self.outputStyle())

    def test_does_not_ask_without_plugins(self):
        self.settingsPath.write_text("{}")
        self.assertNotIn("plugins on this Mac", self.setUpPlugins("n"))


class UseClaudeWithTest(SandboxTest):
    def test_switches_and_restores_the_settings_of_the_user(self):
        original = {"model": "opus", "env": {"MINE": "1", "ANTHROPIC_DEFAULT_HAIKU_MODEL": "h"}, "theme": "dark"}
        self.settingsPath.write_text(json.dumps(original))
        self.setUpLitellm()

        for _ in range(2):
            self.assertEqual(self.run_script("use-claude-with", "litellm").returncode, 0)
        live = self.settings()
        self.assertEqual(live["model"], "team-opus[1m]")
        self.assertEqual(live["theme"], "dark")
        self.assertEqual(live["env"]["MINE"], "1")
        self.assertNotIn("ANTHROPIC_DEFAULT_HAIKU_MODEL", live["env"])

        for _ in range(2):
            self.assertEqual(self.run_script("use-claude-with", "subscription").returncode, 0)
        self.assertEqual(self.settings(), original)

    def test_works_without_a_settings_file(self):
        self.setUpLitellm()

        self.assertEqual(self.run_script("use-claude-with", "litellm").returncode, 0)
        self.assertEqual(self.run_script("use-claude-with", "subscription").returncode, 0)
        self.assertEqual(self.settings(), {})

    def test_keeps_a_link(self):
        target = self.home / "dotfiles-settings.json"
        target.write_text("{}")
        self.settingsPath.symlink_to(target)
        self.setUpLitellm()

        self.run_script("use-claude-with", "litellm")
        self.assertTrue(self.settingsPath.is_symlink())
        self.assertIn("apiKeyHelper", json.loads(target.read_text()))

    def test_does_not_touch_invalid_settings(self):
        self.settingsPath.write_text("{ broken")
        self.setUpLitellm()

        self.assertNotEqual(self.run_script("use-claude-with", "litellm").returncode, 0)
        self.assertEqual(self.settingsPath.read_text(), "{ broken")

    def test_needs_the_setup(self):
        self.assertIn("claude-sandbox setup", self.run_script("use-claude-with", "litellm").stdout)


class MacFallbackTest(SandboxTest):
    def claudeCall(self, *arguments):
        self.run_script("claude-sbx", *arguments)
        return self.calls()[-1]

    def test_runs_on_the_mac_without_a_sandbox(self):
        self.assertEqual(self.claudeCall("-p", "two words", ""), ["claude", "-p", "two words", ""])
        self.assertEqual(self.claudeCall(), ["claude"])

    def test_never_bypasses_permissions_on_the_mac(self):
        for arguments in [
            ["--permission-mode", "bypassPermissions"],
            ["--permission-mode=bypassPermissions"],
            ["--dangerously-skip-permissions"],
            ["--allow-dangerously-skip-permissions", "--permission-mode", "bypassPermissions"],
        ]:
            self.assertEqual(self.claudeCall(*arguments, "-p", "hi"), ["claude", "--permission-mode", "auto", "-p", "hi"])

    def test_keeps_the_other_permission_modes(self):
        self.assertEqual(self.claudeCall("--permission-mode", "plan"), ["claude", "--permission-mode", "plan"])

    def test_does_not_start_when_sbx_fails(self):
        self.addStub("sbx", "#!/bin/sh\nexit 1\n")
        self.assertNotEqual(self.run_script("claude-sbx").returncode, 0)
        self.assertEqual(self.calls(), [])


class ClaudeSbxTest(SandboxTest):
    def setUp(self):
        super().setUp()
        self.addSandbox()

    def test_installs_the_guards_as_managed_settings(self):
        self.run_script("claude-sbx")
        call = self.calls()[-1]
        self.assertIn("/home/agent/agent-sandbox-guards/settings.json", call)
        self.assertIn("/etc/claude-code/managed-settings.json", call[call.index("-c") + 1])

    def test_passes_only_the_preferences_that_are_safe(self):
        preferences = {"theme": "dark", "spinnerVerbs": {"mode": "replace", "verbs": ["Cooking"]}}
        self.settingsPath.write_text(json.dumps({**preferences, "mcpServers": {"x": {"env": {"KEY": "secret"}}}}))
        self.run_script("claude-sbx")
        call = self.calls()[-1]
        self.assertEqual(json.loads(call[call.index("--settings") + 1]), preferences)
        self.assertNotIn("secret", " ".join(call))

    def test_the_settings_of_the_user_come_last(self):
        self.run_script("claude-sbx", "--settings", "mine.json")
        self.assertEqual(self.calls()[-1][-4:], ["--settings", "{}", "--settings", "mine.json"])

    def test_passes_the_arguments_to_the_sandbox(self):
        result = self.run_script("claude-sbx", "-p", "two words", "")

        self.assertEqual(result.returncode, 0, result.stdout)
        call = self.calls()[-1]
        self.assertEqual(call[:2], ["sbx", "exec"])
        self.assertEqual(call[-3:], ["-p", "two words", ""])
        self.assertIn(str(self.project), call)

    def test_runs_without_arguments(self):
        self.assertEqual(self.run_script("claude-sbx").returncode, 0)

    def test_version_runs_on_the_mac(self):
        self.run_script("claude-sbx", "--version")
        self.assertEqual(self.calls(), [["claude", "--version"]])

    def test_passes_the_login_but_no_secrets(self):
        self.settingsPath.write_text(json.dumps({"env": {"MY_TOKEN": "secret"}}))
        self.setUpLitellm()
        self.run_script("use-claude-with", "litellm")
        self.run_script("claude-sbx")

        call = self.calls()[-1]
        self.assertIn("ANTHROPIC_BASE_URL=https://llm.example.com:8443", call)
        self.assertIn("ANTHROPIC_MODEL=team-opus[1m]", call)
        self.assertTrue(any(item.startswith("ANTHROPIC_AUTH_TOKEN=sbx-litellm-") for item in call))
        self.assertNotIn("secret", " ".join(call))

    def test_stops_when_the_gateway_key_is_not_in_the_keychain(self):
        self.settingsPath.write_text(
            json.dumps({"env": {"ANTHROPIC_BASE_URL": "https://x.example.com", "ANTHROPIC_AUTH_TOKEN": "secret"}})
        )
        self.assertNotEqual(self.run_script("claude-sbx").returncode, 0)
        self.assertEqual(self.calls(), [["sbx", "ls", "-q"]])

    def test_passes_the_drawing_server_inline(self):
        mcpPath = self.home / ".claude-code-gui/mcp"
        mcpPath.mkdir(parents=True)
        (mcpPath / "visuals.mjs").write_text("console.log('draw')")
        config = {"mcpServers": {"visualize": {"command": "/mac/node", "args": [str(mcpPath / "visuals.mjs")]}}}
        (mcpPath / "config.json").write_text(json.dumps(config))

        self.run_script("claude-sbx", "--mcp-config", str(mcpPath / "config.json"), "-p", "hi")
        call = self.calls()[-1]
        inline = json.loads(call[call.index("--mcp-config") + 1])
        self.assertEqual(inline["mcpServers"]["visualize"]["args"][-1], "console.log('draw')")
        self.assertEqual(call[-2:], ["-p", "hi"])


class ProjectTest(SandboxTest):
    def test_create_needs_the_setup(self):
        self.assertIn("claude-sandbox setup", self.run_script("claude-sandbox", "create").stdout)
        self.assertEqual(self.calls(), [])

    def test_create_mounts_only_what_the_project_needs(self):
        self.installCommands()
        result = self.run_script("claude-sandbox", "create")

        self.assertEqual(result.returncode, 0, result.stdout)
        create = next(call for call in self.calls() if call[1] == "create")
        self.assertIn(str(self.project), create)
        self.assertNotIn(str(self.home / ".claude"), create)
        guardsPath = self.home / ".local/share/claude-sandbox/guards"
        self.assertIn(f"{guardsPath}:/home/agent/agent-sandbox-guards:ro", create)
        self.assertFalse(any(call[1] == "secret" for call in self.calls()))

    def test_create_connects_litellm_when_it_is_configured(self):
        self.setUpLitellm()
        self.run_script("claude-sandbox", "create")

        policy = next(call for call in self.calls() if call[1] == "policy")
        secret = next(call for call in self.calls() if call[1] == "secret")
        self.assertEqual(policy[-1], "llm.example.com")
        self.assertEqual(secret[secret.index("--host") + 1], "llm.example.com")

    def test_create_and_claude_sbx_agree_on_the_name_and_the_placeholder(self):
        self.setUpLitellm()
        self.run_script("use-claude-with", "litellm")
        self.run_script("claude-sandbox", "create")
        self.addSandbox()
        self.run_script("claude-sbx")

        create = next(call for call in self.calls() if call[1] == "create")
        secret = next(call for call in self.calls() if call[1] == "secret")
        chat = self.calls()[-1]
        self.assertIn(create[create.index("--name") + 1], chat)
        self.assertIn("ANTHROPIC_AUTH_TOKEN=" + secret[secret.index("--placeholder") + 1], chat)

    def test_create_refuses_the_home_folder_and_its_parents(self):
        for folder in [self.home, self.home.parent, Path("/")]:
            self.assertNotEqual(self.run_script("claude-sandbox", "create", cwd=folder).returncode, 0)
        self.assertEqual(self.calls(), [])

    def test_expose_checks_every_port_first(self):
        self.assertNotEqual(self.run_script("claude-sandbox", "expose", "6006", "x").returncode, 0)
        self.assertEqual(self.calls(), [])
        self.assertEqual(self.run_script("claude-sandbox", "expose", "6006").returncode, 0)
        self.assertEqual(self.calls()[-1][-1], "6006:6006/tcp4")

    def test_run_keeps_the_arguments(self):
        self.run_script("claude-sandbox", "run", "echo", "two words")
        self.assertEqual(self.calls()[-1][-2:], ["echo", "two words"])

    def test_unknown_command_fails(self):
        self.assertNotEqual(self.run_script("claude-sandbox", "nope").returncode, 0)


if __name__ == "__main__":
    unittest.main()
