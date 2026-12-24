"""Command-line interface.

* ``ats check RESUME [--jd FILE] [--ai [--client NAME] [--yes]]`` - audit a resume.
  Without ``--ai`` everything runs on this machine and nothing is sent anywhere.
  With ``--ai`` the redacted text goes to Claude through the local gateway
  (``atsctl start``); a cost estimate is shown and must be confirmed first.
* ``ats costs [--client NAME] [--month YYYY-MM | --from D --to D] [--fx R] [--markup P]
  [--csv] [--invoice]`` - what each client's analyses cost.
* ``ats forget --client NAME [--yes]`` - remove a client's name and document
  fingerprints; anonymous cost rows are kept for your accounts.

Exit codes: 0 success, 2 usage error, 3 file cannot be read, 4 the document
cannot be parsed, 5 the AI analysis failed, 6 cancelled by you.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping, Sequence
from typing import TextIO

from ats_core.billing.ledger import LedgerError
from ats_core.cli.check import check
from ats_core.cli.common import (
    EXIT_AI_FAILED,
    EXIT_CANCELLED,
    EXIT_OK,
    EXIT_UNPARSEABLE,
    EXIT_UNREADABLE,
    EXIT_USAGE,
    CliError,
    Confirm,
    ask,
)
from ats_core.cli.costs import costs
from ats_core.cli.forget import forget
from ats_core.cli.parser import build_parser

__all__ = [
    "EXIT_AI_FAILED",
    "EXIT_CANCELLED",
    "EXIT_OK",
    "EXIT_UNPARSEABLE",
    "EXIT_UNREADABLE",
    "EXIT_USAGE",
    "main",
]


def main(
    argv: Sequence[str] | None = None,
    out: TextIO | None = None,
    *,
    env: Mapping[str, str] | None = None,
    confirm: Confirm = ask,
) -> int:
    stdout = out if out is not None else sys.stdout
    environment = os.environ if env is None else env
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as exc:  # argparse: --help / --version (0) or usage error (2)
        return int(exc.code) if isinstance(exc.code, int) else EXIT_USAGE
    try:
        if args.command == "check":
            check(args, stdout, environment, confirm)
        elif args.command == "costs":
            costs(args, stdout, environment)
        else:
            forget(args, stdout, environment, confirm)
    except CliError as exc:
        print(
            f"ats: error: {exc}" if exc.code != EXIT_CANCELLED else f"ats: {exc}", file=sys.stderr
        )
        return exc.code
    except LedgerError as exc:
        print(f"ats: error: {exc}", file=sys.stderr)
        return EXIT_USAGE
    return EXIT_OK
