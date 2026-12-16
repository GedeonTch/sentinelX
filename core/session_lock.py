"""
core/session_lock.py — advisory single-writer lock per scan session (SCAN-01 D-13)

The pipeline and any future coverage verifier may not run two scan operations
on the same session at the same time. This module provides one small advisory
lock, derived from the session database path so that tests patching
``core.database.get_db_path`` stay fully isolated.

Contract:
- path = ``<session database path with .lock suffix>`` (e.g. ``<id>.lock``);
- acquisition uses ``O_CREAT | O_EXCL`` and never guesses/mutates an existing
  lock: a held lock is reported as ``SessionBusyError`` (explicit refusal);
- release removes only the lock this object created;
- no network, no sqlite3, no print().

This lock is currently acquired by the scan pipeline only. VERIFY coverage is
NOT covered yet: changing ``_run_verify`` belongs to a later decision (D-13 is
partial until scan + VERIFY coverage is demonstrated).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional


class SessionBusyError(Exception):
    """Raised when another scan operation already holds the session lock."""


class SessionLock:
    """A held advisory lock. ``release()`` is idempotent.

    Release removes the lock file only when it is still the exact inode this
    object created: a lock file deleted and re-created by another process is
    never removed by the previous owner.
    """

    def __init__(self, path: Path, fd: int):
        self.path = path
        self._fd: Optional[int] = fd

    def release(self) -> None:
        if self._fd is None:
            return
        fd_stat = None
        try:
            fd_stat = os.fstat(self._fd)
        except OSError:
            fd_stat = None
        finally:
            os.close(self._fd)
            self._fd = None
        if fd_stat is None:
            return
        try:
            path_stat = os.stat(self.path)
        except FileNotFoundError:
            return
        if (path_stat.st_dev, path_stat.st_ino) != (fd_stat.st_dev, fd_stat.st_ino):
            # The path now belongs to someone else: do not delete their lock.
            return
        try:
            self.path.unlink()
        except FileNotFoundError:
            pass

    def __enter__(self) -> "SessionLock":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.release()


def session_lock_path(session_id: str) -> Path:
    """Return the lock path for a session, derived from its database path."""
    from core import database

    return Path(database.get_db_path(session_id)).with_suffix(".lock")


def acquire_session_lock(session_id: str) -> SessionLock:
    """Acquire the advisory lock or raise ``SessionBusyError``.

    The parent directory is created when missing so the lock can precede
    database initialisation. No stale-lock breaking is attempted.
    """
    if not session_id:
        raise ValueError("session_id must not be empty")
    path = session_lock_path(session_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise SessionBusyError(
            f"session {session_id!r} is already in use by another scan operation "
            f"(lock: {path})"
        ) from exc
    try:
        os.write(fd, str(os.getpid()).encode("ascii"))
    except OSError:
        os.close(fd)
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        raise
    return SessionLock(path, fd)
