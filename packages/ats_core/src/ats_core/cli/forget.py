"""``ats forget``: remove a client's name and document fingerprints."""

from __future__ import annotations

import argparse
from collections.abc import Mapping
from typing import TextIO

from ats_core.billing.ledger import Ledger, LedgerError
from ats_core.cli.common import EXIT_CANCELLED, EXIT_USAGE, CliError, Confirm
from ats_core.paths import ledger_path

__all__ = ["forget"]


def forget(args: argparse.Namespace, out: TextIO, env: Mapping[str, str], confirm: Confirm) -> None:
    with Ledger(ledger_path(env)) as ledger:
        client = ledger.find_client(args.client)
        if client is None:
            raise CliError(f"no client named {args.client!r}", EXIT_USAGE)
        if not args.yes and not confirm(f"Forget {client.nickname!r}? This cannot be undone."):
            raise CliError("not forgotten", EXIT_CANCELLED)
        try:
            ledger.forget_client(client.id)
        except LedgerError as exc:  # pragma: no cover - the client was just found
            raise CliError(str(exc), EXIT_USAGE) from exc
    out.write(f"forgot {args.client!r}; anonymous cost records were kept\n")
