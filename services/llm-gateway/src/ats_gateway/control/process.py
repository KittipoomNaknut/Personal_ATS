"""Looking at the gateway process: is it ours, is it alive, is it healthy?"""

from __future__ import annotations

import http.client
import json
import os
from pathlib import Path
from typing import Any, Final

from ats_core.gateway_client import UnixHTTPConnection

__all__ = ["GATEWAY_MODULE", "alive", "fetch_health", "is_our_gateway"]

GATEWAY_MODULE: Final = "ats_gateway.server"


def fetch_health(socket_path: Path, timeout: float = 2.0) -> dict[str, Any] | None:
    """``GET /health`` over the unix socket; ``None`` if nothing answers."""
    connection = UnixHTTPConnection(socket_path, timeout)
    try:
        connection.request("GET", "/health")
        response = connection.getresponse()
        if response.status != 200:
            return None
        body: dict[str, Any] = json.loads(response.read())
        return body
    except (OSError, ValueError, http.client.HTTPException):
        return None
    finally:
        connection.close()


def _process_cmdline(pid: int) -> list[str]:
    try:
        raw = Path(f"/proc/{pid}/cmdline").read_bytes()
    except OSError:
        return []
    return [part.decode(errors="replace") for part in raw.split(b"\0") if part]


def is_our_gateway(pid: int, socket_path: Path) -> bool:
    """True only for a live gateway serving this socket (guards against PID reuse)."""
    cmdline = _process_cmdline(pid)
    return GATEWAY_MODULE in cmdline and str(socket_path) in cmdline


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True
