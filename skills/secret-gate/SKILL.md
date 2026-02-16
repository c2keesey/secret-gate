---
name: secret-gate
description: Use when an AI agent needs to read secrets or run sudo commands. Provides human-in-the-loop approval via configurable channels (Telegram, console) with pluggable secret backends (1Password, env vars).
---

# Secret Gate - Privileged Access via Human Approval

When you need to read secrets or run sudo commands, you MUST use secret-gate. Direct `op` and `sudo` commands are blocked.

## Reading Secrets

```bash
cd ${CLAUDE_PLUGIN_ROOT} && uv run secret_gate.py read "op://vault-name/item-name/field"
```

For env backend:
```bash
cd ${CLAUDE_PLUGIN_ROOT} && uv run secret_gate.py read "env://VAR_NAME"
```

## Running Sudo Commands

```bash
cd ${CLAUDE_PLUGIN_ROOT} && uv run secret_gate.py sudo <command> [args...]
```

## Generic Gated Execution

For any command that needs approval:
```bash
cd ${CLAUDE_PLUGIN_ROOT} && uv run secret_gate.py gate <command> [args...]
```

## Viewing Audit Log

```bash
cd ${CLAUDE_PLUGIN_ROOT} && uv run secret_gate.py audit [count]
```

## How It Works

1. You run one of the commands above
2. The user receives an approval request (Telegram, console, etc.)
3. The user replies YES or NO
4. If approved, the operation executes and returns the result
5. If denied or timed out (2 min), the command fails
6. Every request is logged to an audit trail

## Rules

- NEVER run `op read`, `op item`, `op vault`, or `sudo` directly
- ALWAYS use secret-gate commands shown above
- Wait for the command to complete (user must approve, up to 2 minutes)
