# Secret Gate Setup

## Prerequisites

- `op` CLI installed (`brew install 1password-cli` on mac, or apt/binary on Linux)
- 1Password service account with read access to "AI Secrets" vault
- Telegram bot created via @BotFather

## Remote Machine Setup

1. Export your 1Password service account token (add to `.bashrc` or similar):
   ```bash
   export OP_SERVICE_ACCOUNT_TOKEN="<your-token>"
   ```

2. Clone and run setup:
   ```bash
   cd ~/repos/secret-gate
   uv run secret_gate.py setup
   ```
   Enter your bot token and chat ID when prompted. Confirm the test message arrives on Telegram.

3. Test the full flow:
   ```bash
   uv run secret_gate.py read "op://AI Secrets/test-item/password"
   ```
   Reply YES on Telegram, confirm the secret prints to stdout.

## Usage

```bash
uv run secret_gate.py read "op://AI Secrets/item-name/field"
```

Claude Code calls this, you get a Telegram ping, reply YES or NO.
