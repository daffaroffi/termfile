"""Advisory locking and pidfiles for server scripts.

Uses ``fcntl.flock`` on POSIX and ``msvcrt`` locking on Windows so the
same helpers work for cron jobs, deploy scripts, and long-running
daemons without extra dependencies.
"""
from __future__ import annotations

import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from ..core.errors import TermfileError

try:
    import fcntl  # POSIX
except ImportError:  # pragma: no cover - Windows
    fcntl = None  # type: ignore[assignment]


class FileLock:
    """A context-managed advisory lock on a lock file."""

    def __init__(self, path: str | Path, timeout: float = 0.0):
        self.path = Path(path)
        self.timeout = timeout
        self._handle = None

    def acquire(self) -> bool:
        """Try to lock; waits up to ``timeout`` seconds when set."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle = open(self.path, "a+")
        self._handle = handle
        deadline = time.monotonic() + self.timeout
        while True:
            try:
                if fcntl is not None:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                else:  # pragma: no cover - Windows
                    import msvcrt

                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                return True
            except OSError:
                if time.monotonic() >= deadline:
                    self.release()
                    return False
                time.sleep(0.05)

    def release(self) -> None:
        if self._handle is None:
            return
        try:
            if fcntl is not None:
                fcntl.flock(self._handle.fileno(), fcntl.LOCK_UN)
            else:  # pragma: no cover - Windows
                import msvcrt

                msvcrt.locking(self._handle.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
        self._handle.close()
        self._handle = None

    def __enter__(self):
        if not self.acquire():
            raise TermfileError(f"could not acquire lock: {self.path}")
        return self

    def __exit__(self, *exc_info):
        self.release()


@dataclass
class PidFile:
    """A pidfile that guards a single running instance."""

    path: Path
    stale_after: float = 3600.0

    def read_pid(self) -> int | None:
        try:
            return int(self.path.read_text().strip())
        except (OSError, ValueError):
            return None

    def is_running(self) -> bool:
        """True when the recorded pid is alive (or the file is fresh)."""
        pid = self.read_pid()
        if pid is None:
            return False
        if not self.path.exists():
            return False
        age = time.time() - self.path.stat().st_mtime
        if age > self.stale_after:
            return False
        return _pid_alive(pid)

    def acquire(self) -> bool:
        """Write our pid if not already running; return False otherwise."""
        if self.is_running():
            return False
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(str(os.getpid()))
        return True

    def release(self) -> None:
        try:
            self.path.unlink()
        except OSError:
            pass


def _pid_alive(pid: int) -> bool:
    """Check liveness without raising on Windows quirks."""
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except OSError as exc:
        import errno

        return exc.errno == errno.EPERM
    except Exception:  # pragma: no cover
        return False
    return True


def make_pidfile(path: str | Path, *, wait: float = 0.0) -> PidFile:
    """Acquire a pidfile, blocking until available when ``wait`` > 0."""
    pidfile = PidFile(path)
    deadline = time.monotonic() + wait
    while not pidfile.acquire():
        if time.monotonic() >= deadline:
            raise TermfileError(f"another instance is running (pid {pidfile.read_pid()})")
        time.sleep(0.2)
    return pidfile
