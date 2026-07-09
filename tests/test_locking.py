"""Tests for file locking and pidfile helpers."""
import os
import time

import pytest

from termfile.utils.locking import PidFile, make_pidfile
from termfile.core.errors import TermfileError


def test_pidfile_acquire_and_release(tmp_path):
    pidfile = PidFile(tmp_path / "app.pid")
    assert pidfile.acquire()
    assert pidfile.read_pid() == os.getpid()
    pidfile.release()
    assert pidfile.read_pid() is None


def test_pidfile_double_acquire_fails(tmp_path):
    pidfile = PidFile(tmp_path / "app.pid")
    assert pidfile.acquire()
    second = PidFile(tmp_path / "app.pid")
    # same process pid is alive -> second acquire must fail
    assert not second.acquire()
    pidfile.release()


def test_pidfile_stale_is_reacquirable(tmp_path):
    pidfile = PidFile(tmp_path / "app.pid", stale_after=0.0)
    assert pidfile.acquire()
    time.sleep(0.01)  # let mtime age past the stale threshold
    assert pidfile.read_pid() is not None
    # stale_after=0 means any age > 0 counts as stale
    assert not PidFile(tmp_path / "app.pid", stale_after=0.0).is_running()
    fresh = PidFile(tmp_path / "app.pid", stale_after=0.0)
    assert fresh.acquire()  # overwrite stale entry
    fresh.release()


def test_pidfile_missing_file_not_running(tmp_path):
    pidfile = PidFile(tmp_path / "nope.pid")
    assert not pidfile.is_running()


def test_pidfile_dead_pid_is_not_running(tmp_path):
    target = tmp_path / "app.pid"
    target.write_text("999999999")
    pidfile = PidFile(target)
    assert not pidfile.is_running()


def test_make_pidfile_raises_when_busy(tmp_path):
    first = PidFile(tmp_path / "app.pid")
    assert first.acquire()
    with pytest.raises(TermfileError):
        make_pidfile(tmp_path / "app.pid", wait=0.0)
    first.release()


def test_make_pidfile_acquires_after_release(tmp_path):
    first = PidFile(tmp_path / "app.pid")
    assert first.acquire()
    first.release()
    second = make_pidfile(tmp_path / "app.pid", wait=0.5)
    assert second.read_pid() == os.getpid()
    second.release()


def test_file_lock_context_manager(tmp_path):
    from termfile.utils.locking import FileLock

    lock = FileLock(tmp_path / "data.lock")
    with lock:
        assert lock.path.exists()
    # released after context exit
    second = FileLock(tmp_path / "data.lock")
    with second:
        pass
