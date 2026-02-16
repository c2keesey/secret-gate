# Secret Gate Setup

## Prerequisites

- Python 3.11+ and [uv](https://github.com/astral-sh/uv)
- Telegram bot created via [@BotFather](https://t.me/BotFather)
- For 1Password backend: `op` CLI installed ([install guide](https://developer.1password.com/docs/cli/get-started)) + service account

## Setup

1. Run the interactive setup:
   ```bash
   cd ~/repos/secret-gate
   uv run secret_gate.py setup
   ```
   Enter your bot token, chat ID, and choose your secret backend. Confirm the test message arrives on Telegram.

2. For 1Password backend, save your service account token to `~/.secrets.env`:
   ```bash
   echo 'OP_SERVICE_ACCOUNT_TOKEN=<your-token>' > ~/.secrets.env
   chmod 600 ~/.secrets.env
   ```

   For env backend, add your secrets to `~/.secrets.env`:
   ```bash
   echo 'MY_API_KEY=sk-...' >> ~/.secrets.env
   chmod 600 ~/.secrets.env
   ```

   **Important:** Do NOT add `source ~/.secrets.env` to `.zshrc` or `.bashrc`. Secret Gate loads this file internally so tokens are never exposed to the agent's shell environment.

3. (Optional) For sudo gating, add the password reference to `.env`:
   ```
   # 1Password backend:
   SUDO_PASSWORD_REF=op://vault/sudo-password/password
   # Or env backend:
   SUDO_PASSWORD_REF=env://SUDO_PASSWORD
   ```

4. Enable PATH wrappers for agent-agnostic interception. Add to `~/.zshrc` or `~/.bashrc`:
   ```bash
   export PATH="$HOME/repos/secret-gate/bin:$PATH"
   ```
   This intercepts all `op read/item/vault` and `sudo` calls at the OS level, regardless of which AI agent runs them.

## Configuration

Settings in `.env`:

- `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` — Telegram bot credentials
- `SECRET_GATE_BACKEND` — `1password` (default) or `env`
- `SECRET_GATE_CHANNEL` — `telegram` (default) or `console`
- `SUDO_PASSWORD_REF` — Reference for sudo password

## Usage

Read a secret:
```bash
uv run secret_gate.py read "op://vault/item-name/field"
# or with env backend:
uv run secret_gate.py read "env://MY_API_KEY"
```

Run a sudo command:
```bash
uv run secret_gate.py sudo <command> [args...]
```

Generic gated execution:
```bash
uv run secret_gate.py gate <command> [args...]
```

View audit log:
```bash
uv run secret_gate.py audit
```

All gated commands send an approval request via your configured channel. Reply YES or NO. Timeout is 2 minutes. Every request is logged to `~/.secret-gate/audit.jsonl`.
