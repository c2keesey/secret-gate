#!/usr/bin/env python3
"""Secret Gate: Human-in-the-loop approval for AI agent access to secrets and sudo."""

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

POLL_INTERVAL = 30  # seconds per long-poll request
TOTAL_TIMEOUT = 120  # max seconds to wait for approval

SECRETS_ENV = Path.home() / ".secrets.env"
AUDIT_LOG = Path.home() / ".secret-gate" / "audit.jsonl"
GATE_DIR = Path(__file__).resolve().parent


# --- Config ---


def load_env():
    """Load config from project .env and ~/.secrets.env."""
    for env_file in [GATE_DIR / ".env", SECRETS_ENV]:
        if env_file.exists():
            with open(env_file) as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#"):
                        line = line.removeprefix("export ")
                        key, _, value = line.partition("=")
                        if value:
                            os.environ[key] = value.strip("'\"")


def get_config():
    """Load env and return config dict."""
    load_env()
    return {
        "channel": os.environ.get("SECRET_GATE_CHANNEL", "telegram"),
        "backend": os.environ.get("SECRET_GATE_BACKEND", "1password"),
        "bot_token": os.environ.get("TELEGRAM_BOT_TOKEN"),
        "chat_id": os.environ.get("TELEGRAM_CHAT_ID"),
        "sudo_password_ref": os.environ.get("SUDO_PASSWORD_REF"),
    }


# --- Audit ---


def audit(action, detail, result):
    """Append entry to audit log."""
    AUDIT_LOG.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "action": action,
        "detail": detail,
        "result": result,
        "pid": os.getpid(),
        "ppid": os.getppid(),
    }
    with open(AUDIT_LOG, "a") as f:
        f.write(json.dumps(entry) + "\n")


# --- Approval Channels ---


class TelegramChannel:
    def __init__(self, bot_token, chat_id):
        self.bot_token = bot_token
        self.chat_id = chat_id

    def _api(self, method, **params):
        url = f"https://api.telegram.org/bot{self.bot_token}/{method}"
        resp = requests.get(url, params=params, timeout=params.get("timeout", 0) + 10)
        resp.raise_for_status()
        data = resp.json()
        if not data.get("ok"):
            raise RuntimeError(f"Telegram API error: {data}")
        return data["result"]

    def _drain(self):
        updates = self._api("getUpdates", timeout=0)
        return (updates[-1]["update_id"] + 1) if updates else 0

    def request_approval(self, message):
        self._api("sendMessage", chat_id=self.chat_id, text=message)
        offset = self._drain()
        deadline = time.time() + TOTAL_TIMEOUT

        while time.time() < deadline:
            remaining = deadline - time.time()
            poll_time = min(POLL_INTERVAL, max(1, int(remaining)))
            updates = self._api("getUpdates", offset=offset, timeout=poll_time)

            for update in updates:
                offset = update["update_id"] + 1
                msg = update.get("message", {})
                from_chat = str(msg.get("chat", {}).get("id", ""))
                text = msg.get("text", "").strip().upper()

                if from_chat != str(self.chat_id):
                    continue
                if text == "YES":
                    return True
                if text == "NO":
                    self._api("sendMessage", chat_id=self.chat_id, text="Denied.")
                    return False

        self._api("sendMessage", chat_id=self.chat_id, text="Timed out.")
        return False


class ConsoleChannel:
    """Interactive console approval for testing and local use."""

    def request_approval(self, message):
        print(message)
        response = input("Approve? [yes/no]: ").strip().lower()
        return response == "yes"


def get_channel(config):
    name = config["channel"]
    if name == "telegram":
        if not config["bot_token"] or not config["chat_id"]:
            print("Error: TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID required.", file=sys.stderr)
            print("Run: secret_gate.py setup", file=sys.stderr)
            sys.exit(1)
        return TelegramChannel(config["bot_token"], config["chat_id"])
    if name == "console":
        return ConsoleChannel()
    print(f"Error: Unknown channel '{name}'", file=sys.stderr)
    sys.exit(1)


# --- Secret Backends ---


class OnePasswordBackend:
    """Read secrets from 1Password via the op CLI."""

    def read(self, reference):
        env = os.environ.copy()
        env["SECRET_GATE_APPROVED"] = "1"
        result = subprocess.run(
            ["op", "read", reference], capture_output=True, text=True, env=env
        )
        if result.returncode != 0:
            raise RuntimeError(f"op read failed: {result.stderr.strip()}")
        return result.stdout.rstrip("\n")


class EnvBackend:
    """Read secrets from environment variables (loaded from ~/.secrets.env)."""

    def read(self, reference):
        var = reference.removeprefix("env://")
        value = os.environ.get(var)
        if value is None:
            raise RuntimeError(f"Environment variable not set: {var}")
        return value


def get_backend(config):
    name = config["backend"]
    if name == "1password":
        return OnePasswordBackend()
    if name == "env":
        return EnvBackend()
    print(f"Error: Unknown backend '{name}'", file=sys.stderr)
    sys.exit(1)


# --- Helpers ---


def parse_secret_name(reference):
    """Extract human-readable name from secret reference."""
    if reference.startswith("op://"):
        parts = reference.removeprefix("op://").split("/")
        return "/".join(parts[1:]) if len(parts) >= 2 else reference
    if reference.startswith("env://"):
        return reference.removeprefix("env://")
    return reference


# --- Commands ---


def cmd_read(reference):
    """Request approval then read a secret via the configured backend."""
    config = get_config()
    channel = get_channel(config)
    backend = get_backend(config)

    secret_name = parse_secret_name(reference)
    msg = f"Secret Gate: Agent is requesting `{secret_name}`.\nReply YES to approve."

    approved = channel.request_approval(msg)
    audit("read", reference, "approved" if approved else "denied")

    if not approved:
        print(f"Access denied for {secret_name}", file=sys.stderr)
        sys.exit(1)

    try:
        value = backend.read(reference)
    except RuntimeError as e:
        audit("read_exec", reference, f"error: {e}")
        print(str(e), file=sys.stderr)
        sys.exit(1)

    print(value, end="")


def cmd_sudo(args):
    """Request approval then run a command with sudo."""
    config = get_config()
    channel = get_channel(config)
    backend = get_backend(config)

    cmd_str = " ".join(args)
    msg = f"Secret Gate: Agent wants to run:\n`sudo {cmd_str}`\nReply YES to approve."

    approved = channel.request_approval(msg)
    audit("sudo", cmd_str, "approved" if approved else "denied")

    if not approved:
        print(f"Access denied for: sudo {cmd_str}", file=sys.stderr)
        sys.exit(1)

    sudo_ref = config["sudo_password_ref"]
    if not sudo_ref:
        print("Error: SUDO_PASSWORD_REF must be set in .env", file=sys.stderr)
        sys.exit(1)

    try:
        password = backend.read(sudo_ref)
    except RuntimeError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)

    env = os.environ.copy()
    env["SECRET_GATE_APPROVED"] = "1"
    result = subprocess.run(
        ["sudo", "-S"] + args, input=password + "\n", text=True, env=env
    )
    sys.exit(result.returncode)


def cmd_gate(args):
    """Generic gated execution: approve then run any command."""
    config = get_config()
    channel = get_channel(config)

    cmd_str = " ".join(args)

    # Nicer message for op read commands
    if args[0] == "op" and len(args) >= 3 and args[1] == "read":
        name = parse_secret_name(args[2])
        msg = f"Secret Gate: Agent is requesting secret `{name}`.\nReply YES to approve."
    else:
        msg = f"Secret Gate: Agent wants to run:\n`{cmd_str}`\nReply YES to approve."

    approved = channel.request_approval(msg)
    audit("gate", cmd_str, "approved" if approved else "denied")

    if not approved:
        print(f"Access denied for: {cmd_str}", file=sys.stderr)
        sys.exit(1)

    env = os.environ.copy()
    env["SECRET_GATE_APPROVED"] = "1"
    result = subprocess.run(args, env=env)
    sys.exit(result.returncode)


def cmd_gate_stdin():
    """Read a command from stdin, approve via channel, then execute with shell=True."""
    cmd_str = sys.stdin.read().strip()
    if not cmd_str:
        print("Error: no command provided on stdin", file=sys.stderr)
        sys.exit(1)

    config = get_config()
    channel = get_channel(config)

    msg = f"Secret Gate: Agent wants to run:\n`{cmd_str}`\nReply YES to approve."

    approved = channel.request_approval(msg)
    audit("gate-stdin", cmd_str, "approved" if approved else "denied")

    if not approved:
        print(f"Access denied for: {cmd_str}", file=sys.stderr)
        sys.exit(1)

    env = os.environ.copy()
    env["SECRET_GATE_APPROVED"] = "1"
    result = subprocess.run(cmd_str, shell=True, env=env)
    sys.exit(result.returncode)


def cmd_audit(args):
    """View the audit log."""
    if not AUDIT_LOG.exists():
        print("No audit log found.")
        return

    limit = 20
    if args and args[0].isdigit():
        limit = int(args[0])

    lines = AUDIT_LOG.read_text().strip().split("\n")
    for line in lines[-limit:]:
        entry = json.loads(line)
        ts = entry["ts"][:19].replace("T", " ")
        print(f"[{ts}] {entry['action']}: {entry['detail']} -> {entry['result']}")


def cmd_setup():
    """Interactive setup for secret-gate."""
    print("Secret Gate Setup")
    print("=================\n")
    print("1. Create a bot via @BotFather on Telegram")
    print("2. Message the bot /start so it can reply to you")
    print("3. Get your chat ID via @userinfobot on Telegram\n")

    bot_token = input("Bot token: ").strip()
    chat_id = input("Chat ID: ").strip()

    try:
        ch = TelegramChannel(bot_token, chat_id)
        ch._api("sendMessage", chat_id=chat_id, text="Secret Gate connected!")
        print("Test message sent.\n")
    except Exception as e:
        print(f"Failed to send test message: {e}")
        sys.exit(1)

    backend = (
        input("Secret backend [1password/env] (default: 1password): ").strip()
        or "1password"
    )
    sudo_ref = ""
    if backend == "1password":
        sudo_ref = input(
            "Sudo password op:// reference (leave blank to skip): "
        ).strip()

    env_path = GATE_DIR / ".env"
    lines = [
        f"TELEGRAM_BOT_TOKEN={bot_token}",
        f"TELEGRAM_CHAT_ID={chat_id}",
        f"SECRET_GATE_BACKEND={backend}",
    ]
    if sudo_ref:
        lines.append(f"SUDO_PASSWORD_REF={sudo_ref}")

    env_path.write_text("\n".join(lines) + "\n")
    print(f"\nSaved to {env_path}")
    print(f"\nTo enable agent-agnostic interception, add to your shell rc:")
    print(f'  export PATH="{GATE_DIR}/bin:$PATH"')


def main():
    if len(sys.argv) < 2:
        print(
            "Usage: secret_gate.py <read|sudo|gate [--stdin]|audit|setup> [args]",
            file=sys.stderr,
        )
        sys.exit(1)

    command = sys.argv[1]

    if command == "setup":
        cmd_setup()
    elif command == "read":
        if len(sys.argv) < 3:
            print("Usage: secret_gate.py read <reference>", file=sys.stderr)
            sys.exit(1)
        cmd_read(sys.argv[2])
    elif command == "sudo":
        if len(sys.argv) < 3:
            print("Usage: secret_gate.py sudo <command> [args...]", file=sys.stderr)
            sys.exit(1)
        cmd_sudo(sys.argv[2:])
    elif command == "gate":
        if "--stdin" in sys.argv[2:]:
            cmd_gate_stdin()
        elif len(sys.argv) < 3:
            print("Usage: secret_gate.py gate <command> [args...]", file=sys.stderr)
            sys.exit(1)
        else:
            cmd_gate(sys.argv[2:])
    elif command == "audit":
        cmd_audit(sys.argv[2:])
    else:
        print(f"Unknown command: {command}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
