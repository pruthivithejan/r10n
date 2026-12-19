"""OS credential-store access for r10n's named profiles and integrations."""

from __future__ import annotations

import os
import re
from typing import Any

SERVICE = "r10n:smtp"


def _environment_name(profile: str) -> str:
    """Map a profile name to its explicit per-process credential override."""
    safe_name = re.sub(r"[^A-Za-z0-9]", "_", profile).upper()
    return f"R10N_SMTP_{safe_name}_PASSWORD"


def _available_keyring() -> Any | None:
    """Return the active keyring module when backed by a real OS credential store."""
    try:
        import keyring
    except ImportError:
        return None
    backend = keyring.get_keyring()
    if getattr(backend, "priority", 0) <= 0:
        return None
    return keyring


def require_keyring(
    message: str = "No secure operating system credential store is available",
) -> Any:
    """Return a usable OS keyring module or raise RuntimeError.

    Args:
        message: Actionable error message raised when no secure backend exists.

    Returns:
        Imported ``keyring`` module with a positive-priority backend.

    Raises:
        RuntimeError: If keyring is unavailable or only a plaintext fallback exists.
    """
    ring = _available_keyring()
    if ring is None:
        raise RuntimeError(message)
    return ring


def get_secret(profile: str) -> str | None:
    """Read an SMTP password from a one-run environment override or keyring."""
    if value := os.getenv(_environment_name(profile)):
        return value
    ring = _available_keyring()
    if ring is None:
        return None
    return ring.get_password(SERVICE, profile)


def set_secret(profile: str, secret: str) -> None:
    """Store a password in the platform's secure credential service."""
    if not profile or not secret:
        raise ValueError("An SMTP profile name and non-empty password are required")
    ring = require_keyring(
        "No secure operating system credential store is available; "
        "set a per-process R10N_SMTP_<PROFILE>_PASSWORD variable instead"
    )
    ring.set_password(SERVICE, profile, secret)


def delete_secret(profile: str) -> None:
    """Remove a profile password from the OS credential service."""
    ring = _available_keyring()
    if ring is None:
        return
    from keyring.errors import PasswordDeleteError

    try:
        ring.delete_password(SERVICE, profile)
    except PasswordDeleteError:
        pass
