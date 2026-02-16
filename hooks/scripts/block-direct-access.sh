#!/bin/bash
# PreToolUse hook: block direct op and sudo commands
# All access must go through secret-gate for Telegram approval

if [ "$CLAUDE_TOOL_NAME" != "Bash" ]; then
  exit 0
fi

INPUT=$(cat)
CMD=$(echo "$INPUT" | jq -r '.command // empty')

# Block direct 1Password CLI usage
if echo "$CMD" | grep -qE '(^|\s|&&|\|\||;|`|\$\()op (read|item|vault)'; then
  echo "BLOCKED: Use secret-gate for 1Password access: cd ${CLAUDE_PLUGIN_ROOT} && uv run secret_gate.py read \"op://vault/item/field\"" >&2
  exit 2
fi

# Block direct sudo usage
if echo "$CMD" | grep -qE '(^|\s|&&|\|\||;|`|\$\()sudo '; then
  echo "BLOCKED: Use secret-gate for sudo: cd ${CLAUDE_PLUGIN_ROOT} && uv run secret_gate.py sudo <command>" >&2
  exit 2
fi

exit 0
