#!/bin/bash
# PreToolUse hook: block reading secrets files directly

INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | jq -r '.file_path // empty')

if echo "$FILE_PATH" | grep -qE '(secrets\.env|\.env)$'; then
  echo "BLOCKED: Cannot read secrets files directly. Use secret-gate for approved access." >&2
  exit 2
fi

exit 0
