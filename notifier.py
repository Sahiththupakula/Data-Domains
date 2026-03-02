"""
notifier.py — Notification stubs.
Supports macOS desktop notifications and Slack webhooks.
"""

import os
import subprocess
import requests
from rich.console import Console

console = Console()


def notify_desktop(title: str, message: str):
    """Send a native macOS notification using osascript."""
    try:
        script = f'display notification "{message}" with title "{title}"'
        subprocess.run(["osascript", "-e", script], check=True, capture_output=True)
    except Exception as e:
        console.print(f"[dim]Desktop notify failed (non-critical): {e}[/dim]")


def notify_slack(title: str, message: str, webhook_url: str):
    """Post a message to a Slack incoming webhook."""
    try:
        payload = {"text": f"*{title}*\n{message}"}
        resp = requests.post(webhook_url, json=payload, timeout=10)
        resp.raise_for_status()
    except Exception as e:
        console.print(f"[dim]Slack notify failed (non-critical): {e}[/dim]")


def notify(title: str, message: str, cfg: dict):
    """
    Master notifier — fires all enabled notification channels.
    Configured via config.yaml and .env:
      - desktop_notify: true/false in config.yaml
      - SLACK_WEBHOOK_URL env var + slack_notify: true
    """
    if cfg.get("desktop_notify", True):
        notify_desktop(title, message)

    if cfg.get("slack_notify", False):
        webhook_url = os.getenv("SLACK_WEBHOOK_URL", "")
        if webhook_url:
            notify_slack(title, message, webhook_url)
        else:
            console.print("[dim]Slack notify enabled but SLACK_WEBHOOK_URL not set in .env[/dim]")
