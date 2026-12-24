"""Exit codes, errors and confirmation shared by the ``ats`` commands."""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path
from typing import Final

__all__ = [
    "EXIT_AI_FAILED",
    "EXIT_CANCELLED",
    "EXIT_OK",
    "EXIT_UNPARSEABLE",
    "EXIT_UNREADABLE",
    "EXIT_USAGE",
    "CliError",
    "Confirm",
    "ask",
    "read_bytes",
]

EXIT_OK: Final = 0
EXIT_USAGE: Final = 2
EXIT_UNREADABLE: Final = 3
EXIT_UNPARSEABLE: Final = 4
EXIT_AI_FAILED: Final = 5
EXIT_CANCELLED: Final = 6

Confirm = Callable[[str], bool]


class CliError(Exception):
    def __init__(self, message: str, code: int) -> None:
        super().__init__(message)
        self.code = code


def read_bytes(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as exc:
        raise CliError(f"cannot read {path}: {exc.strerror or exc}", EXIT_UNREADABLE) from exc


def ask(question: str) -> bool:
    """Default confirmation: interactive terminals only."""
    if not sys.stdin.isatty():
        return False
    print(question + " [y/N] ", end="", file=sys.stderr, flush=True)
    return sys.stdin.readline().strip().casefold() in {"y", "yes"}
