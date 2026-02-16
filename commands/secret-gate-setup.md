---
description: Set up secret-gate with Telegram bot and 1Password service account
allowed-tools:
  - Bash
  - Read
---

# Secret Gate Setup

Walk the user through setting up secret-gate. Follow these steps in order:

## Step 1: Prerequisites Check

Check if `op` CLI is installed:
```bash
which op && op --version
```

If not installed, tell the user to install it:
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

## Step 3: 1Password Service Account

Tell the user to:
1. Sign in at 1password.com
2. Go to Developer > Service Accounts
3. Create a service account with read access to their secrets vault
4. Save the token

Then save it to `~/.secrets.env` (restricted permissions):
```bash
echo 'export OP_SERVICE_ACCOUNT_TOKEN="<token>"' > ~/.secrets.env && chmod 600 ~/.secrets.env
```

IMPORTANT: Do NOT add `source ~/.secrets.env` to `.zshrc` or `.bashrc`. Secret-gate loads this file internally so the token is not exposed to Claude Code's shell.

## Step 4: Store Sudo Password (Optional)

If the user wants sudo gating, they need to store their sudo password in 1Password:
- Create an item in their vault with a `password` field containing their sudo password
- Note the item name for use with `secret_gate.py sudo`

Update the `op://` reference in `secret_gate.py` `cmd_sudo` to match their vault/item path.

## Step 5: Test

Test secret reading:
```bash
cd ${CLAUDE_PLUGIN_ROOT} && uv run secret_gate.py read "op://vault-name/item/field"
```

Test sudo (if configured):
```bash
cd ${CLAUDE_PLUGIN_ROOT} && uv run secret_gate.py sudo whoami
```

Both should send a Telegram approval request. User replies YES to approve.

## Step 6: Confirm Hook

The plugin's PreToolUse hook automatically blocks direct `op` and `sudo` commands. This takes effect on the next Claude Code session. Verify with:
```bash
# This should be blocked by the hook:
op vault list
```
