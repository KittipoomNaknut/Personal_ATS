"""Fetching the API key from the operating system's keyring."""

from __future__ import annotations

import shutil
import subprocess
from collections.abc import Sequence
from typing import Final, Protocol

from ats_gateway.control.errors import ControlError

__all__ = ["SecretSource", "SecretToolSource"]

KEYRING_ATTRIBUTES: Final = ("service", "anthropic", "account", "personal-ats")


class SecretSource(Protocol):
    def available(self) -> bool: ...

    def fetch(self) -> bytes:
        """The API key as bytes, or raise ControlError."""
        ...


class SecretToolSource:
    """The GNOME / freedesktop keyring via ``secret-tool`` (libsecret)."""

    def __init__(self, attributes: Sequence[str] = KEYRING_ATTRIBUTES) -> None:
        self._attributes = tuple(attributes)

    def available(self) -> bool:
        return shutil.which("secret-tool") is not None

    def fetch(self) -> bytes:
        executable = shutil.which("secret-tool")
        if executable is None:
            raise ControlError("secret-tool not found; install libsecret-tools")
        result = subprocess.run(  # noqa: S603 - fixed argv, no shell
            [executable, "lookup", *self._attributes],
            capture_output=True,
            timeout=30,
            check=False,
        )
        if result.returncode != 0 or not result.stdout.strip():
            store = " ".join(
                ["secret-tool store --label='Anthropic personal-ats'", *self._attributes]
            )
            raise ControlError(f"no API key in the keyring; store one with:\n  {store}")
        return result.stdout.strip()
