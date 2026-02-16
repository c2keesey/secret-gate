---
description: Set up secret-gate with approval channel, secret backend, and PATH wrappers
allowed-tools:
  - Bash
  - Read
---

# Secret Gate Setup

Walk the user through setting up secret-gate. Follow these steps in order:

## Step 1: Prerequisites Check

Check if `op` CLI is installed (needed for 1Password backend):
```bash
which op && op --version
```

If not installed and user wants 1Password backend:
- Mac: `brew install 1password-cli`
- Linux: See https://developer.1password.com/docs/cli/get-started

## Step 2: Telegram Bot

Tell the user to:
1. Message `@BotFather` on Telegram and create a new bot with `/newbot`
2. Message their new bot `/start` so it can reply
3. Message `@userinfobot` to get their chat ID

Then have them run the interactive setup (this requires terminal input):
```
cd ${CLAUDE_PLUGIN_ROOT} && uv run secret_gate.py setup
```

Verify `.env` was created:
```bash
ls -la ${CLAUDE_PLUGIN_ROOT}/.env
```

## Step 3: 1Password Service Account (if using 1Password backend)

Tell the user to:
1. Sign in at 1password.com
2. Go to Developer > Service Accounts
3. Create a service account with read access to their secrets vault
4. Save the token

Then save it to `~/.secrets.env` (restricted permissions):
```bash
echo 'export OP_SERVICE_ACCOUNT_TOKEN="<token>"' > ~/.secrets.env && chmod 600 ~/.secrets.env
```

IMPORTANT: Do NOT add `source ~/.secrets.env` to `.zshrc` or `.bashrc`. Secret-gate loads this file internally so the token is not exposed to the agent's shell.

## Step 4: Store Sudo Password (Optional)

If the user wants sudo gating with 1Password backend:
- Create an item in their vault with a `password` field containing their sudo password
- Add `SUDO_PASSWORD_REF=op://vault/item/password` to `.env`

If using env backend:
- Add `SUDO_PASSWORD=<password>` to `~/.secrets.env`
- Add `SUDO_PASSWORD_REF=env://SUDO_PASSWORD` to `.env`

## Step 5: Install PATH Wrappers (Agent-Agnostic Interception)

This makes secret-gate work with ANY AI agent (not just Claude Code).

Add to the user's shell rc file (`~/.zshrc` or `~/.bashrc`):
```bash
export PATH="${CLAUDE_PLUGIN_ROOT}/bin:$PATH"
```

Then reload the shell:
```bash
source ~/.zshrc  # or ~/.bashrc
```

The wrappers intercept `op read/item/vault` and `sudo` commands at the OS level, routing them through secret-gate's approval flow.

## Step 6: Test

Test secret reading:
```bash
cd ${CLAUDE_PLUGIN_ROOT} && uv run secret_gate.py read "op://vault-name/item/field"
```

Test sudo (if configured):
```bash
cd ${CLAUDE_PLUGIN_ROOT} && uv run secret_gate.py sudo whoami
```

Test the wrapper (if PATH is set up):
```bash
op read "op://vault-name/item/field"
```

All should send an approval request. User replies YES to approve.

## Step 7: Confirm Hook

The plugin's PreToolUse hook provides defense-in-depth for Claude Code by blocking direct `op` and `sudo` commands. This takes effect on the next Claude Code session.

View the audit log:
```bash
cd ${CLAUDE_PLUGIN_ROOT} && uv run secret_gate.py audit
```
