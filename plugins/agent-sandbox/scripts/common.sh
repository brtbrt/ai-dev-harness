# shellcheck shell=bash
# shellcheck disable=SC2034
# Sourced by the other scripts, which must agree on these values.
# Keep all of them compatible with bash 3.2, the version of macOS.

installPath="$HOME/.local/share/claude-sandbox"
commandsPath="$HOME/.local/bin"
configPath="$HOME/.config/claude-sandbox"
litellmProfilePath="$configPath/litellm.json"
subscriptionProfilePath="$configPath/subscription.json"
liveSettingsPath="$HOME/.claude/settings.json"
# This file exists if the user wants their plugins and output style in the sandboxes. `setup` asks for it.
sharedPluginsMarkerPath="$configPath/share-plugins"
# Mounted read-only in each sandbox, so Claude cannot change its own guards.
guardsPath="$installPath/guards"
sandboxGuardsPath="/home/agent/agent-sandbox-guards"
litellmKeychainService="litellm-api-key"

# The settings that select a login, together with the keys "model" and "apiKeyHelper".
# None of them is a secret, so claude-sbx can pass them to the sandbox.
loginVariables='[
	"ANTHROPIC_BASE_URL",
	"ANTHROPIC_DEFAULT_HAIKU_MODEL",
	"ANTHROPIC_DEFAULT_OPUS_MODEL",
	"ANTHROPIC_DEFAULT_SONNET_MODEL",
	"CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY",
	"ENABLE_TOOL_SEARCH"
]'

say() {
	printf '%s\n' "$*"
}

fail() {
	printf 'Error: %s\n' "$*" >&2
	exit 1
}

# The checksum keeps two projects with the same folder name in different sandboxes.
sandboxNameFor() {
	local projectPath="$1"
	local folderName checksum

	folderName="$(basename "$projectPath" | LC_ALL=C tr -c 'A-Za-z0-9\n' '-' | cut -c 1-40)"
	checksum="$(printf '%s' "$projectPath" | cksum | cut -d ' ' -f 1)"

	echo "claude-$folderName-$checksum"
}

# Mounted at the same path in the sandbox, so the files that Claude creates for the user open on the Mac too.
sharedTemporaryPathFor() {
	echo "$HOME/.cache/claude-sandbox/$(sandboxNameFor "$1")"
}

# The sandbox only knows this text. sbx replaces it with the real key in the requests to LiteLLM.
litellmPlaceholderFor() {
	echo "sbx-litellm-$(sandboxNameFor "$1")"
}

# Claude Code can read the file at any moment, so it must never see a half written one.
writeAtomically() {
	local content="$1"
	local destinationPath="$2"
	local temporaryPath="$destinationPath.tmp-$$"

	(umask 077 && printf '%s\n' "$content" >"$temporaryPath")
	mv "$temporaryPath" "$destinationPath"
}
