# Secret Gate

Human-in-the-loop approval gate for AI agent access to secrets and privileged commands. When an AI coding agent needs a 1Password secret or wants to run `sudo`, it sends an approval request to your phone via Telegram. No approval = no access.

## Why

AI agents running on remote/headless machines have unsupervised access to credentials and privileged commands. The [OpenClaw security disaster](https://www.vectra.ai/blog/clawdbot-to-moltbot-to-openclaw-when-automation-becomes-a-digital-backdoor) showed what happens when agents get direct credential access: 42,000+ exposed instances, credential exfiltration in seconds, and wallet-draining prompt injections.

Secret Gate adds a simple check: every secret read and every sudo command requires explicit human approval via Telegram before it executes.

## How It Works

```
Agent needs a secret or sudo
  → Hook blocks direct op/sudo commands
  → Agent uses secret-gate instead
  → You get a Telegram message on your phone
  → Reply YES or NO
  → If YES: operation executes, result returned to agent
  → If NO or 2min timeout: command fails
```

Currently ships as a **Claude Code plugin** with PreToolUse hooks that intercept and redirect `op` and `sudo` commands.

## Quick Start

### Prerequisites

- [1Password CLI](https://developer.1password.com/docs/cli/get-started) (`op`)
- 1Password service account with read access to your secrets vault
- Telegram bot (create via [@BotFather](https://t.me/BotFather))

### Install

```bash
git clone https://github.com/c2keesey/secret-gate.git
cd secret-gate
```

### Setup

```bash
uv run secret_gate.py setup
```

Enter your Telegram bot token and chat ID when prompted. Confirm the test message arrives.

Save your 1Password service account token to `~/.secrets.env`:

```bash
echo 'OP_SERVICE_ACCOUNT_TOKEN=<your-token>' > ~/.secrets.env
chmod 600 ~/.secrets.env
```

**Important:** Do NOT source `~/.secrets.env` in your shell profile. Secret Gate loads it internally so the token is never exposed to the AI agent's environment.

### Optional: Sudo Gating

Store your sudo password in 1Password, then add the reference to `.env`:

```
SUDO_PASSWORD_REF=op://vault/sudo-password/password
```

### Test

```bash
# Read a secret (sends Telegram approval request)
uv run secret_gate.py read "op://vault/item/field"

# Run a sudo command (sends Telegram approval request)
uv run secret_gate.py sudo whoami
```

## Claude Code Plugin

Add to your Claude Code project by including the repo path in your plugin configuration. The plugin provides:

- **Hooks** that block direct `op` and `sudo` commands
- **Skill** that teaches Claude to use secret-gate instead
- **Setup command** (`/secret-gate-setup`) for guided configuration

## Security Model

- 1Password service account token lives in `~/.secrets.env`, loaded only by the Python script — never exported to the agent's shell
- Direct `op` and `sudo` commands blocked by PreToolUse hooks
- Direct reads of `.env` and `secrets.env` files blocked by a separate hook
- Every privileged operation requires explicit human approval via Telegram
- Approval requests timeout after 2 minutes
- Only messages from the configured chat ID are accepted

## License

MIT
