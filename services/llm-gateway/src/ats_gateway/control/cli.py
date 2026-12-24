"""Command line of ``atsctl``."""

from __future__ import annotations

import argparse
import os
import sys
import time
from collections.abc import Sequence
from typing import Final

from ats_gateway.control.controller import Controller, GatewayStatus
from ats_gateway.control.errors import ControlError
from ats_gateway.control.keyring import SecretSource, SecretToolSource
from ats_gateway.control.paths import Paths

__all__ = ["main"]

EXIT_OK: Final = 0
EXIT_ERROR: Final = 1
EXIT_NOT_RUNNING: Final = 3  # same convention as `systemctl status`


def _describe(status: GatewayStatus) -> str:
    if not status.running:
        return "stopped"
    lines = [f"running (pid {status.pid})"]
    if status.started_at is not None:
        uptime = int(time.time() - status.started_at)
        lines.append(f"uptime: {uptime // 3600}h {uptime % 3600 // 60}m {uptime % 60}s")
    if status.health:
        budget = status.health["budget"]
        lines.append(
            f"model: {status.health['model']} (fallback {status.health['fallback_model']})"
        )
        lines.append(
            f"spent today: {budget['spent_today_usd']} / {budget['limit_usd']} USD "
            f"(remaining {budget['remaining_usd']})"
        )
    else:
        lines.append("health: not responding")
    return "\n".join(lines)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="atsctl", description="Start and stop the personal ATS.")
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("start", help="load the key from the keyring and start the gateway")
    start.add_argument("--daily-budget", default="2.00", help="USD per day (default 2.00)")
    commands.add_parser("stop", help="stop the gateway; no key is left anywhere")
    restart = commands.add_parser("restart", help="stop, then start")
    restart.add_argument("--daily-budget", default="2.00")
    commands.add_parser("status", help="show whether the gateway runs and today's spend")
    logs = commands.add_parser("logs", help="show the gateway log (redacted)")
    logs.add_argument("-n", "--lines", type=int, default=50)
    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    secrets: SecretSource | None = None,
    gateway_args: Sequence[str] = (),
) -> int:
    args = _parser().parse_args(argv)
    try:
        controller = Controller(
            paths=Paths.from_env(os.environ),
            secrets=secrets or SecretToolSource(),
            daily_budget=getattr(args, "daily_budget", "2.00"),
            gateway_args=gateway_args,
        )
        if args.command == "start":
            controller.start()
        elif args.command == "stop":
            controller.stop()
        elif args.command == "restart":
            controller.restart()
        elif args.command == "status":
            status = controller.status()
            print(_describe(status))
            return EXIT_OK if status.running else EXIT_NOT_RUNNING
        else:
            for line in controller.logs(args.lines):
                print(line)
    except ControlError as exc:
        print(f"atsctl: {exc}", file=sys.stderr)
        return EXIT_ERROR
    return EXIT_OK


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
