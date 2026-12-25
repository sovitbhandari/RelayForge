"""Opt-in live GitHub and Slack verification.

This command never runs as part of the default test suite. It requires explicit
credentials and, for Slack writes, RELAYFORGE_LIVE_SLACK_CHANNEL plus
RELAYFORGE_AUTHORIZE_SLACK_POST=yes.
"""

from __future__ import annotations

import os
import sys

import httpx

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("RELAYFORGE_GITHUB_TOKEN")
GITHUB_OWNER = os.environ.get("RELAYFORGE_GITHUB_OWNER")
GITHUB_REPO = os.environ.get("RELAYFORGE_GITHUB_REPO")
SLACK_TOKEN = os.environ.get("SLACK_BOT_TOKEN") or os.environ.get("RELAYFORGE_SLACK_BOT_TOKEN")
SLACK_CHANNEL = os.environ.get("RELAYFORGE_LIVE_SLACK_CHANNEL")
AUTHORIZE_SLACK_POST = os.environ.get("RELAYFORGE_AUTHORIZE_SLACK_POST") == "yes"


def main() -> None:
    missing = []
    if not GITHUB_TOKEN or not GITHUB_OWNER or not GITHUB_REPO:
        missing.append("GitHub: set RELAYFORGE_GITHUB_TOKEN or GITHUB_TOKEN, RELAYFORGE_GITHUB_OWNER, RELAYFORGE_GITHUB_REPO")
    if not SLACK_TOKEN:
        missing.append("Slack: set RELAYFORGE_SLACK_BOT_TOKEN or SLACK_BOT_TOKEN")
    if missing:
        print("Live verification blocked:")
        for item in missing:
            print(f"- {item}")
        raise SystemExit(2)

    github = httpx.get(
        "https://api.github.com/user",
        headers={"Authorization": f"Bearer {GITHUB_TOKEN}", "Accept": "application/vnd.github+json"},
        timeout=15,
    )
    print(f"GitHub auth.test status={github.status_code}")
    github.raise_for_status()
    issues = httpx.get(
        f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}/issues",
        headers={"Authorization": f"Bearer {GITHUB_TOKEN}", "Accept": "application/vnd.github+json"},
        params={"per_page": 5},
        timeout=15,
    )
    print(f"GitHub issues status={issues.status_code} count={len(issues.json()) if issues.status_code == 200 else 0}")
    issues.raise_for_status()

    slack = httpx.post(
        "https://slack.com/api/auth.test",
        headers={"Authorization": f"Bearer {SLACK_TOKEN}"},
        timeout=15,
    )
    payload = slack.json()
    print(f"Slack auth.test ok={payload.get('ok')} team={payload.get('team')}")
    if not payload.get("ok"):
        raise SystemExit(1)
    if AUTHORIZE_SLACK_POST:
        if not SLACK_CHANNEL:
            print("Slack post blocked: RELAYFORGE_LIVE_SLACK_CHANNEL is required.")
            raise SystemExit(2)
        posted = httpx.post(
            "https://slack.com/api/chat.postMessage",
            headers={"Authorization": f"Bearer {SLACK_TOKEN}"},
            json={"channel": SLACK_CHANNEL, "text": "RelayForge authorized live verification message."},
            timeout=15,
        )
        print(f"Slack post ok={posted.json().get('ok')}")
        if not posted.json().get("ok"):
            raise SystemExit(1)
    else:
        print("Slack write skipped. Set RELAYFORGE_AUTHORIZE_SLACK_POST=yes and RELAYFORGE_LIVE_SLACK_CHANNEL to send one authorized test notification.")
    print("Live verification completed.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # pragma: no cover
        print(f"Live verification failed: {exc}", file=sys.stderr)
        raise
