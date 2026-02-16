---
name: secret-gate
description: Use when Claude Code needs to read 1Password secrets or run sudo commands. Provides Telegram-based approval for privileged operations.
---

# Secret Gate - Privileged Access via Telegram Approval

When you need to read 1Password secrets or run sudo commands, you MUST use secret-gate. Direct `op` and `sudo` commands are blocked.

## Reading Secrets

```bash
cd ${CLAUDE_PLUGIN_ROOT} && uv run secret_gate.py read "op://vault-name/item-name/field"
```

## Running Sudo Commands

```bash
cd ${CLAUDE_PLUGIN_ROOT} && uv run secret_gate.py sudo <command> [args...]
```

## How It Works

1. You run the command above
2. The user receives a Telegram notification asking for approval
3. The user replies YES or NO on Telegram
4. If approved, the operation executes and returns the result
5. If denied or timed out, the command fails

## Rules

- NEVER run `op read`, `op item`, `op vault`, or `sudo` directly
- ALWAYS use secret-gate commands shown above
- Wait for the command to complete (user must approve on Telegram, up to 2 minutes)
- The user's vault name and items depend on their 1Password setup
