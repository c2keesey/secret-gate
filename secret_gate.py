#!/usr/bin/env python3
"""Secret Gate: 1Password secrets with Telegram approval."""

import os
import subprocess
import sys
import time
from pathlib import Path

import requests

POLL_INTERVAL = 30  # seconds per long-poll request
TOTAL_TIMEOUT = 120  # max seconds to wait for approval


SECRETS_ENV = Path.home() / ".secrets.env"


def load_env(env_file=".env"):
    # Load Telegram creds from .env
    env_path = Path(env_file)
    if env_path.exists():
        with open(env_path) as f:
            for line in f:
                if line.strip() and not line.startswith("#"):
                    key, value = line.strip().split("=", 1)
                    os.environ[key] = value.strip("'\"")
    # Load OP token from secrets.env (not in agent's shell)
    if SECRETS_ENV.exists():
        with open(SECRETS_ENV) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    line = line.removeprefix("export ")
                    key, value = line.split("=", 1)
                    os.environ[key] = value.strip("'\"")


def telegram_api(bot_token, method, **params):
    url = f"https://api.telegram.org/bot{bot_token}/{method}"
    resp = requests.get(url, params=params, timeout=params.get("timeout", 0) + 10)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram API error: {data}")
    return data["result"]


def parse_secret_name(reference):
    """Extract human-readable name from op:// reference."""
    # op://Vault/Item/Field -> "Item/Field"
    parts = reference.removeprefix("op://").split("/")
    if len(parts) >= 2:
        return "/".join(parts[1:])
    return reference


def drain_updates(bot_token):
    """Drain all pending updates, return the next offset."""
    updates = telegram_api(bot_token, "getUpdates", timeout=0)
    if updates:
        return updates[-1]["update_id"] + 1
    return 0


def wait_for_approval(bot_token, chat_id, message):
    """Send approval request and wait for YES/NO reply."""
    telegram_api(bot_token, "sendMessage", chat_id=chat_id, text=message)

    offset = drain_updates(bot_token)
    deadline = time.time() + TOTAL_TIMEOUT

    while time.time() < deadline:
        remaining = deadline - time.time()
        poll_time = min(POLL_INTERVAL, max(1, int(remaining)))

        updates = telegram_api(bot_token, "getUpdates", offset=offset, timeout=poll_time)

        for update in updates:
            offset = update["update_id"] + 1
            message = update.get("message", {})
            from_chat = str(message.get("chat", {}).get("id", ""))
            text = message.get("text", "").strip().upper()

            if from_chat != str(chat_id):
                continue

            if text == "YES":
                return True
            if text == "NO":
                telegram_api(bot_token, "sendMessage", chat_id=chat_id, text="Denied.")
                return False

    telegram_api(bot_token, "sendMessage", chat_id=chat_id, text="Timed out.")
    return False


def cmd_read(reference):
    """Request approval then read a 1Password secret."""
    load_env()
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")

    if not bot_token or not chat_id:
        print("Error: TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be set.", file=sys.stderr)
        print("Run: uv run secret_gate.py setup", file=sys.stderr)
        sys.exit(1)

    secret_name = parse_secret_name(reference)
    msg = f"Secret Gate: Claude Code is requesting `{secret_name}`.\nReply YES to approve."
    approved = wait_for_approval(bot_token, chat_id, msg)

    if not approved:
        print(f"Access denied for {secret_name}", file=sys.stderr)
        sys.exit(1)

    result = subprocess.run(
        ["op", "read", reference],
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        print(f"op read failed: {result.stderr.strip()}", file=sys.stderr)
        sys.exit(1)

    print(result.stdout, end="")


def cmd_sudo(args):
    """Request approval then run a command with sudo."""
    load_env()
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")

    if not bot_token or not chat_id:
        print("Error: TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be set.", file=sys.stderr)
        print("Run: uv run secret_gate.py setup", file=sys.stderr)
        sys.exit(1)

    cmd_str = " ".join(args)
    msg = f"Secret Gate: Claude Code wants to run:\n`sudo {cmd_str}`\nReply YES to approve."
    approved = wait_for_approval(bot_token, chat_id, msg)

    if not approved:
        print(f"Access denied for: sudo {cmd_str}", file=sys.stderr)
        sys.exit(1)

    sudo_ref = os.environ.get("SUDO_PASSWORD_REF")
    if not sudo_ref:
        print("Error: SUDO_PASSWORD_REF must be set in .env", file=sys.stderr)
        print("Example: SUDO_PASSWORD_REF=op://vault/sudo-password/password", file=sys.stderr)
        sys.exit(1)

    password = subprocess.run(
        ["op", "read", sudo_ref],
        capture_output=True,
        text=True,
    )
    if password.returncode != 0:
        print(f"Failed to fetch sudo password: {password.stderr.strip()}", file=sys.stderr)
        sys.exit(1)

    result = subprocess.run(
        ["sudo", "-S"] + args,
        input=password.stdout,
        text=True,
    )
    sys.exit(result.returncode)


def cmd_setup():
    """Interactive setup for Telegram credentials."""
    print("Secret Gate Setup")
    print("=================")
    print()
    print("1. Create a bot via @BotFather on Telegram")
    print("2. Message the bot /start so it can reply to you")
    print("3. Get your chat ID via @userinfobot on Telegram")
    print()

    bot_token = input("Bot token: ").strip()
    chat_id = input("Chat ID: ").strip()

    try:
        telegram_api(bot_token, "sendMessage", chat_id=chat_id, text="Secret Gate connected!")
        print("Test message sent.")
    except Exception as e:
        print(f"Failed to send test message: {e}")
        sys.exit(1)

    print()
    sudo_ref = input("Sudo password op:// reference (leave blank to skip): ").strip()

    env_path = Path(".env")
    lines = f"TELEGRAM_BOT_TOKEN={bot_token}\nTELEGRAM_CHAT_ID={chat_id}\n"
    if sudo_ref:
        lines += f"SUDO_PASSWORD_REF={sudo_ref}\n"
    env_path.write_text(lines)
    print(f"Saved to {env_path}")


def main():
    if len(sys.argv) < 2:
        print("Usage: secret_gate.py <read|sudo|setup> [args]", file=sys.stderr)
        sys.exit(1)

    command = sys.argv[1]

    if command == "setup":
        cmd_setup()
    elif command == "read":
        if len(sys.argv) < 3:
            print("Usage: secret_gate.py read <op://reference>", file=sys.stderr)
            sys.exit(1)
        cmd_read(sys.argv[2])
    elif command == "sudo":
        if len(sys.argv) < 3:
            print("Usage: secret_gate.py sudo <command> [args...]", file=sys.stderr)
            sys.exit(1)
        cmd_sudo(sys.argv[2:])
    else:
        print(f"Unknown command: {command}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
