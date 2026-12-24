"""The error ``atsctl`` reports instead of a traceback."""

__all__ = ["ControlError"]


class ControlError(Exception):
    """A start/stop operation could not be completed safely."""
