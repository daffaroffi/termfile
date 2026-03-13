"""Exception hierarchy for termfile.

All errors raised by termfile derive from :class:`TermfileError` so the
TUI can catch one type and render a consistent error message.
"""
from __future__ import annotations


class TermfileError(Exception):
    """Base class for all termfile errors."""


class PathError(TermfileError):
    """A path is invalid, missing, or points outside an allowed area."""


class OpError(TermfileError):
    """A filesystem operation failed (copy, move, delete, ...)."""


class SourceNotFound(OpError):
    """The source path does not exist."""


class DestinationExists(OpError):
    """The destination path already exists and overwrite was not allowed."""


class PermissionDenied(OpError):
    """The operating system denied the operation."""


class NotSupportedError(TermfileError):
    """The requested feature is not supported on this platform."""


class ConfigError(TermfileError):
    """A configuration file is malformed or references an invalid value."""


class ArchiveError(TermfileError):
    """Archive creation or extraction failed."""


class SearchError(TermfileError):
    """A search operation failed."""
