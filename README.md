# Secret Gate

Human-in-the-loop approval gate for AI agent access to secrets and privileged commands. When an AI agent needs a secret or wants to run `sudo`, it sends an approval request to your phone. No approval = no access.

Works with **any AI agent** (Claude Code, Aider, Cursor, Cline, OpenClaw, etc.) via PATH-level wrapper binaries. Also ships as a Claude Code plugin with hook-based defense-in-depth.

## Why

AI agents running on remote/headless machines have unsupervised access to credentials and privileged commands. The [OpenClaw security disaster](https://www.vectra.ai/blog/clawdbot-to-moltbot-to-openclaw-when-automation-becomes-a-digital-backdoor) showed what happens when agents get direct credential access: 42,000+ exposed instances, credential exfiltration in seconds, and wallet-draining prompt injections.

Secret Gate adds a simple check: every secret read and every sudo command requires explicit human approval before it executes.

## How It Works

```
Agent calls op/sudo
  → Wrapper binary intercepts the call
  → You get an approval request (Telegram, console, etc.)
  → Reply YES or NO
  → If YES: operation executes, result returned to agent
  → If NO or 2min timeout: command fails
  → Every request is logged to an audit trail
```

## Features

- **Agent-agnostic**: PATH wrapper binaries intercept `op` and `sudo` at the OS level
- **Pluggable backends**: 1Password, environment variables (extensible)
- **Pluggable channels**: Telegram, console (extensible)
- **Audit trail**: Append-only JSONL log of all approval requests at `~/.secret-gate/audit.jsonl`
- **Claude Code plugin**: PreToolUse hooks as defense-in-depth layer

## Quick Start

### Prerequisites

- Python 3.11+ and [uv](https://github.com/astral-sh/uv)
- A Telegram bot (create via [@BotFather](https://t.me/BotFather))
- For 1Password backend: [1Password CLI](https://developer.1password.com/docs/cli/get-started) (`op`) + service account

### Install

```bash
git clone https://github.com/c2keesey/secret-gate.git
cd secret-gate
```

### Setup

```bash
uv run secret_gate.py setup
```

Enter your Telegram bot token and chat ID. Choose your secret backend (1Password or env).

For 1Password backend, save your service account token:

```bash
echo 'OP_SERVICE_ACCOUNT_TOKEN=<your-token>' > ~/.secrets.env
chmod 600 ~/.secrets.env
```

**Important:** Do NOT source `~/.secrets.env` in your shell profile. Secret Gate loads it internally so the token is never exposed to the agent's environment.

### Enable PATH Wrappers (Agent-Agnostic)

Add to your shell rc (`~/.zshrc` or `~/.bashrc`):

```bash
export PATH="/path/to/secret-gate/bin:$PATH"
```

This intercepts ALL `op read/item/vault` and `sudo` calls system-wide, regardless of which AI agent runs them.

### Test

```bash
# Read a secret (sends approval request)
uv run secret_gate.py read "op://vault/item/field"

# Run a sudo command (sends approval request)
uv run secret_gate.py sudo whoami

# View audit log
uv run secret_gate.py audit
```

## Configuration

Settings in `.env`:

- `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` — Telegram bot credentials
- `SECRET_GATE_BACKEND` — Secret backend: `1password` (default), `env`
- `SECRET_GATE_CHANNEL` — Approval channel: `telegram` (default), `console`
- `SUDO_PASSWORD_REF` — Reference for sudo password (e.g., `op://vault/item/password` or `env://SUDO_PASSWORD`)

## Commands

- `secret_gate.py read <reference>` — Approve + read a secret
- `secret_gate.py sudo <command> [args]` — Approve + run sudo
- `secret_gate.py gate <command> [args]` — Approve + run any command
- `secret_gate.py gate --stdin` — Approve + run command from stdin (for safety-net bypass)
- `secret_gate.py audit [count]` — View audit log (default: last 20)
- `secret_gate.py setup` — Interactive setup

## Security Model

- Secrets (1Password token, passwords) live in `~/.secrets.env`, loaded only by the Python runtime — never in the agent's shell
- PATH wrapper binaries intercept `op` and `sudo` at the OS level (agent-agnostic)
- Claude Code hooks provide defense-in-depth for Claude Code users
- Direct reads of `.env` and `secrets.env` files blocked by hook
- Every request logged with timestamp, action, result, and process info
- Approval requests timeout after 2 minutes
- Only messages from the configured chat ID are accepted

## Safety-Net Integration

Secret Gate integrates with [safety-net](https://github.com/anthropics/claude-code-safety-net) to provide an approval bypass for blocked destructive commands. When safety-net blocks a command like `git reset --hard`, secret-gate can route it through human approval:

```bash
echo 'git reset --hard' | cd /path/to/secret-gate && uv run secret_gate.py gate --stdin
```

Safety-net skips scanning display commands (`echo`), so the blocked command passes through to secret-gate where it requires explicit Telegram approval before executing. Every bypass is logged to the audit trail.

## Claude Code Plugin

The repo doubles as a Claude Code plugin providing:

- **Hooks**: Block direct `op`/`sudo` commands and `.env` file reads
- **Skill**: Teaches Claude to use secret-gate
- **Setup command**: `/secret-gate-setup` for guided configuration

## License

MIT
