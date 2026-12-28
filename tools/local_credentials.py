"""Read-only Upstox token lookup: process environment first, then the macOS Keychain.

The token is returned to the caller only. It is never logged, stored, or placed in a command
argument, and failures never echo command output.
"""

from __future__ import annotations

import os
import subprocess

ENV_NAME = "UPSTOX_ANALYTICS_TOKEN"
KEYCHAIN_ACCOUNT = "netos"
KEYCHAIN_SERVICE = "netos-upstox-token"


def upstox_token(*, run=subprocess.run) -> str | None:
    value = os.environ.get(ENV_NAME, "").strip()
    if not value:
        try:
            found = run(
                [
                    "/usr/bin/security",
                    "find-generic-password",
                    "-a",
                    KEYCHAIN_ACCOUNT,
                    "-s",
                    KEYCHAIN_SERVICE,
                    "-w",
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        value = found.stdout.strip() if found.returncode == 0 else ""
    if not value or any(c.isspace() or not c.isprintable() for c in value):
        return None
    return value
