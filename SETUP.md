# Secret Gate Setup

## Prerequisites

- `op` CLI installed ([install guide](https://developer.1password.com/docs/cli/get-started))
- 1Password service account with read access to your secrets vault
- Telegram bot created via [@BotFather](https://t.me/BotFather)

## Setup

1. Run the interactive setup:
   ```bash
   cd ~/repos/secret-gate
   uv run secret_gate.py setup
   ```
   Enter your bot token and chat ID when prompted. Confirm the test message arrives on Telegram.

2. Save your 1Password service account token to `~/.secrets.env`:
   ```bash
   echo 'OP_SERVICE_ACCOUNT_TOKEN=<your-token>' > ~/.secrets.env
   chmod 600 ~/.secrets.env
   ```

   **Important:** Do NOT add `source ~/.secrets.env` to `.zshrc` or `.bashrc`. Secret Gate loads this file internally so the token is never exposed to Claude Code's shell environment.

3. (Optional) For sudo gating, store your sudo password in 1Password and add the reference to `.env`:
   ```
   SUDO_PASSWORD_REF=op://vault/sudo-password/password
   ```

## Usage

Read a secret:
```bash
uv run secret_gate.py read "op://vault/item-name/field"
```

Run a sudo command:
```bash
uv run secret_gate.py sudo <command> [args...]
```

Both send a Telegram approval request. Reply YES or NO on your phone. Timeout is 2 minutes.
