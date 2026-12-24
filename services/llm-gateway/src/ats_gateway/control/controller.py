"""Start and stop the gateway without ever leaving the API key behind.

The API key exists on disk only for the moment between ``start`` fetching it
from the OS keyring and the gateway reading it: it is written to a private
directory on tmpfs (RAM, never a real disk), the gateway deletes it after
reading, and ``start`` deletes it again whatever happens. ``stop`` leaves no
key behind anywhere.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Final

from ats_gateway.control.errors import ControlError
from ats_gateway.control.keyring import SecretSource
from ats_gateway.control.paths import Paths, filesystem_type, private_dir
from ats_gateway.control.process import GATEWAY_MODULE, alive, fetch_health, is_our_gateway
from ats_gateway.security.environment import environment_problems

__all__ = ["Controller", "GatewayStatus"]

START_TIMEOUT_SECONDS: Final = 15.0
STOP_TIMEOUT_SECONDS: Final = 30.0
_POLL_SECONDS: Final = 0.05


@dataclass(frozen=True, slots=True)
class GatewayStatus:
    running: bool
    pid: int | None = None
    started_at: float | None = None
    health: Mapping[str, Any] | None = None

    @property
    def spent_today(self) -> Decimal | None:
        if not self.health:
            return None
        return Decimal(str(self.health["budget"]["spent_today_usd"]))


@dataclass
class Controller:
    paths: Paths
    secrets: SecretSource
    daily_budget: str = "2.00"
    env: Mapping[str, str] | None = None
    python: str = sys.executable
    require_tmpfs: bool = True
    out: Callable[[str], None] = print
    gateway_args: Sequence[str] = ()
    """Extra ``ats-gateway serve`` arguments; tests use it to skip the network check."""

    # ── State ───────────────────────────────────────────────────────────

    def _read_pid(self) -> int | None:
        try:
            text = self.paths.pid_file.read_text().strip()
        except FileNotFoundError:
            return None
        return int(text) if text.isdigit() else None

    def status(self) -> GatewayStatus:
        pid = self._read_pid()
        if pid is None or not is_our_gateway(pid, self.paths.socket):
            return GatewayStatus(running=False)
        started = self.paths.pid_file.stat().st_mtime
        return GatewayStatus(True, pid, started, fetch_health(self.paths.socket))

    def _remove_runtime_files(self) -> None:
        for path in (self.paths.key_file, self.paths.socket, self.paths.pid_file):
            path.unlink(missing_ok=True)

    # ── Start ───────────────────────────────────────────────────────────

    def _preflight(self) -> None:
        env = os.environ if self.env is None else self.env
        problems = list(environment_problems(env))
        if not self.secrets.available():
            problems.append("secret-tool not found; install libsecret-tools")
        if problems:
            raise ControlError("cannot start:\n  - " + "\n  - ".join(problems))
        private_dir(self.paths.runtime)
        if self.require_tmpfs and filesystem_type(self.paths.runtime) != "tmpfs":
            raise ControlError(
                f"{self.paths.runtime} is not on tmpfs; the key would touch a real disk"
            )
        private_dir(self.paths.data)
        private_dir(self.paths.state)

    def _write_key(self) -> None:
        secret = self.secrets.fetch()
        fd = os.open(
            self.paths.key_file,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
        )
        try:
            os.write(fd, secret)
        finally:
            os.close(fd)

    def _child_env(self) -> dict[str, str]:
        source = os.environ if self.env is None else self.env
        return {k: v for k, v in source.items() if not k.startswith("ANTHROPIC_")}

    def _spawn(self) -> subprocess.Popen[bytes]:
        log_fd = os.open(self.paths.log_file, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            return subprocess.Popen(  # noqa: S603 - fixed argv, no shell
                [
                    self.python,
                    "-m",
                    GATEWAY_MODULE,
                    "serve",
                    "--socket",
                    str(self.paths.socket),
                    "--key-file",
                    str(self.paths.key_file),
                    "--ledger",
                    str(self.paths.ledger),
                    "--unlink-key-file",
                    "--daily-budget",
                    self.daily_budget,
                    *self.gateway_args,
                ],
                stdin=subprocess.DEVNULL,
                stdout=log_fd,
                stderr=log_fd,
                env=self._child_env(),
                start_new_session=True,  # survives the terminal that ran atsctl
                close_fds=True,
            )
        finally:
            os.close(log_fd)

    def _wait_healthy(self, process: subprocess.Popen[bytes]) -> dict[str, Any]:
        deadline = time.monotonic() + START_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise ControlError(f"gateway exited during start; see {self.paths.log_file}")
            health = fetch_health(self.paths.socket, timeout=0.5)
            if health is not None:
                return health
            time.sleep(_POLL_SECONDS)
        process.terminate()
        raise ControlError(f"gateway did not become healthy in {START_TIMEOUT_SECONDS:.0f}s")

    def start(self) -> GatewayStatus:
        current = self.status()
        if current.running:
            self.out(f"already running (pid {current.pid})")
            return current
        self._preflight()
        self._remove_runtime_files()  # leftovers from a crash
        try:
            self._write_key()
            process = self._spawn()
            self.paths.pid_file.write_text(f"{process.pid}\n")
            os.chmod(self.paths.pid_file, 0o600)
            health = self._wait_healthy(process)
        except BaseException:
            self._remove_runtime_files()
            raise
        finally:
            self.paths.key_file.unlink(missing_ok=True)  # never leave the key behind
        self.out(
            f"started (pid {process.pid}), spent today: {health['budget']['spent_today_usd']} USD"
        )
        return GatewayStatus(True, process.pid, time.time(), health)

    # ── Stop ────────────────────────────────────────────────────────────

    def stop(self) -> GatewayStatus:
        current = self.status()
        if not current.running or current.pid is None:
            self._remove_runtime_files()
            self.out("not running")
            return GatewayStatus(running=False)
        spent = current.spent_today
        os.kill(current.pid, signal.SIGTERM)
        deadline = time.monotonic() + STOP_TIMEOUT_SECONDS
        while alive(current.pid) and is_our_gateway(current.pid, self.paths.socket):
            if time.monotonic() > deadline:
                os.kill(current.pid, signal.SIGKILL)
                break
            time.sleep(_POLL_SECONDS)
        self._remove_runtime_files()
        suffix = f", spent today: {spent} USD" if spent is not None else ""
        self.out(f"stopped (pid {current.pid}){suffix}")
        return GatewayStatus(running=False)

    def restart(self) -> GatewayStatus:
        self.stop()
        return self.start()

    # ── Logs ────────────────────────────────────────────────────────────

    def logs(self, lines: int = 50) -> list[str]:
        try:
            content = self.paths.log_file.read_text(errors="replace").splitlines()
        except FileNotFoundError:
            return []
        return content[-lines:] if lines > 0 else content
