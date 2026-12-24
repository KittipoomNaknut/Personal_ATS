"""``ats costs``: what each client's analyses cost, and invoice snapshots."""

from __future__ import annotations

import argparse
import calendar
import csv
from collections.abc import Mapping
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import TextIO

from ats_core.billing.ledger import BILLING_TZ, Ledger
from ats_core.cli.common import EXIT_USAGE, CliError
from ats_core.paths import ledger_path

__all__ = ["costs"]


def _period(args: argparse.Namespace, today: date) -> tuple[date, date]:
    if args.start is not None:
        return args.start, args.end or today
    if args.end is not None:
        raise CliError("--to needs --from", EXIT_USAGE)
    month = args.month or today.strftime("%Y-%m")
    try:
        year, number = (int(part) for part in month.split("-"))
        last = calendar.monthrange(year, number)[1]
        return date(year, number, 1), date(year, number, last)
    except (ValueError, calendar.IllegalMonthError):
        raise CliError(f"invalid --month {month!r}; use YYYY-MM", EXIT_USAGE) from None


def _decimal(value: str | None, flag: str) -> Decimal | None:
    if value is None:
        return None
    try:
        number = Decimal(value)
    except InvalidOperation:
        raise CliError(f"invalid {flag} {value!r}", EXIT_USAGE) from None
    if not number.is_finite() or number < 0:
        raise CliError(f"invalid {flag} {value!r}", EXIT_USAGE)
    return number


def costs(args: argparse.Namespace, out: TextIO, env: Mapping[str, str]) -> None:
    start, end = _period(args, datetime.now(BILLING_TZ).date())
    fx = _decimal(args.fx, "--fx")
    markup = _decimal(args.markup, "--markup") or Decimal(0)
    with Ledger(ledger_path(env)) as ledger:
        wanted = ledger.find_client(args.client) if args.client else None
        if args.client and wanted is None:
            raise CliError(f"no client named {args.client!r}", EXIT_USAGE)
        if args.invoice:
            if wanted is None or fx is None:
                raise CliError("--invoice needs --client and --fx", EXIT_USAGE)
            invoice = ledger.create_invoice(wanted.id, start, end, fx_rate=fx, markup_pct=markup)
            out.write(
                f"invoice {invoice.id} for {wanted.nickname}, {start} to {end}: "
                f"{invoice.cost_usd} USD x {fx} THB/USD + {markup}% = {invoice.total_thb:.2f} THB\n"
            )
            return
        rows = [
            c for c in ledger.costs_by_client(start, end)
            if wanted is None or c.client_id == wanted.id
        ]  # fmt: skip
    rows.sort(key=lambda c: (c.nickname is None, c.nickname or ""))
    header = ["client", "analyses", "calls", "cost_usd"]
    if fx is not None:
        header += ["cost_thb", "total_thb"]

    def cells(nickname: str, analyses: int, calls: int, cost: Decimal) -> list[str]:
        values = [nickname, str(analyses), str(calls), f"{cost:.4f}"]
        if fx is not None:
            thb = cost * fx
            values += [f"{thb:.2f}", f"{thb * (1 + markup / 100):.2f}"]
        return values

    table = [
        cells(c.nickname or "(own use / forgotten)", c.analyses, c.calls, c.cost_usd) for c in rows
    ]
    total = sum((c.cost_usd for c in rows), Decimal(0))
    table.append(cells("TOTAL", sum(c.analyses for c in rows), sum(c.calls for c in rows), total))
    if args.csv:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(table)
        return
    out.write(
        f"Costs from {start} to {end}" + (f" (markup {markup}%)" if fx is not None else "") + "\n"
    )
    widths = [max(len(row[i]) for row in [header, *table]) for i in range(len(header))]
    for row in [header, *table]:
        out.write(
            "  ".join(cell.ljust(width) for cell, width in zip(row, widths, strict=True)).rstrip()
            + "\n"
        )
