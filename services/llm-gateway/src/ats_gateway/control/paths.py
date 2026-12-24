"""Where the gateway keeps its files.

Paths follow the XDG base directories and can be overridden for testing:

* runtime (tmpfs): ``$ATS_RUNTIME_DIR`` or ``$XDG_RUNTIME_DIR/personal-ats``
* data (ledger):   ``$ATS_DATA_DIR`` or ``$XDG_DATA_HOME/personal-ats``
* state (logs):    ``$ATS_STATE_DIR`` or ``$XDG_STATE_HOME/personal-ats``
"""

from __future__ import annotations

import os
import stat
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from ats_core.paths import data_dir
from ats_gateway.control.errors import ControlError

__all__ = ["Paths", "filesystem_type", "private_dir"]


@dataclass(frozen=True, slots=True)
class Paths:
    runtime: Path
    data: Path
    state: Path

    @property
    def socket(self) -> Path:
        return self.runtime / "gateway.sock"

    @property
    def pid_file(self) -> Path:
        return self.runtime / "gateway.pid"

    @property
    def key_file(self) -> Path:
        return self.runtime / "api-key"

    @property
    def ledger(self) -> Path:
        return self.data / "ledger.db"

    @property
    def log_file(self) -> Path:
        return self.state / "gateway.log"

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> Paths:
        home = Path(env.get("HOME", str(Path.home())))
        runtime = env.get("ATS_RUNTIME_DIR")
        if runtime is None:
            xdg_runtime = env.get("XDG_RUNTIME_DIR")
            if not xdg_runtime:
                raise ControlError(
                    "XDG_RUNTIME_DIR is not set; refusing to fall back to a shared location"
                )
            runtime = str(Path(xdg_runtime) / "personal-ats")
        state = env.get("ATS_STATE_DIR") or str(
            Path(env.get("XDG_STATE_HOME") or home / ".local" / "state") / "personal-ats"
        )
        return cls(Path(runtime), data_dir(env), Path(state))


def filesystem_type(path: Path, mountinfo: Path = Path("/proc/self/mountinfo")) -> str | None:
    """Filesystem type of the mount that contains ``path`` (Linux)."""
    target = str(path.resolve())
    best, best_type = "", None
    try:
        lines = mountinfo.read_text().splitlines()
    except OSError:
        return None
    for line in lines:
        left, _, right = line.partition(" - ")
        fields, extra = left.split(), right.split()
        if len(fields) < 5 or not extra:
            continue
        mount_point = fields[4].replace("\\040", " ")
        inside = target == mount_point or target.startswith(mount_point.rstrip("/") + "/")
        if inside and len(mount_point) >= len(best):
            best, best_type = mount_point, extra[0]
    return best_type


def private_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    info = path.stat()
    if info.st_uid != os.getuid():
        raise ControlError(f"{path} is not owned by the current user")
    if stat.S_IMODE(info.st_mode) & 0o077:
        os.chmod(path, 0o700)
