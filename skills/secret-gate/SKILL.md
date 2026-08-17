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

## Overriding Safety-Net Blocks

When safety-net blocks a command (like `git reset --hard` or `rm -rf`) and the user explicitly requests the action, use the stdin pipe pattern to route through secret-gate approval:

```bash
echo '<blocked-command>' | cd ${CLAUDE_PLUGIN_ROOT} && uv run secret_gate.py gate --stdin
```

This works because safety-net skips scanning display commands (`echo`), so the blocked command passes through to secret-gate for human approval.

Only use this override when:
- Safety-net has blocked a command
- The user has explicitly requested the blocked action
- The command genuinely needs to run

## Rules

- NEVER run `op read`, `op item`, `op vault`, or `sudo` directly
- ALWAYS use secret-gate commands shown above
- Only use the safety-net override when the user explicitly requests the blocked action
- Wait for the command to complete (user must approve, up to 2 minutes)
