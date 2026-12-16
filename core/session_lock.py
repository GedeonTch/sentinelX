"""
core/session_lock.py — advisory single-writer lock per scan session (SCAN-01 D-13)

The scan pipeline and VERIFY may not run two operations on the same session at
the same time. This module provides one small advisory lock, derived from the
session database path so that tests patching ``core.database.get_db_path``
stay fully isolated.

Contract:
- path = ``<session database path with .lock suffix>`` (e.g. ``<id>.lock``);
- acquisition uses Linux/POSIX ``fcntl.flock`` in exclusive, non-blocking mode;
  a held lock is reported as ``SessionBusyError`` (explicit refusal);
- release unlocks and closes the file descriptor but NEVER removes the lock
  file: unlinking a lock file while another process may be waiting on it is a
  classic race that breaks mutual exclusion;
- a stale ``.lock`` file left by a killed process is harmless: ``flock`` is
  tied to the open file description and the kernel releases it on process
  death. There is no PID file, heartbeat or automatic stale-lock breaking;
- no network, no sqlite3, no print().

Platform limits:
- ``fcntl.flock`` is POSIX-only. On a platform without ``fcntl`` this module
  raises an explicit ``RuntimeError`` rather than silently falling back to a
  weaker ``O_CREAT|O_EXCL`` scheme whose stale files would block forever.
- Advisory locks are reliable on local filesystems. NFS and some FUSE mounts
  have historically inconsistent ``flock`` semantics; operators must keep
  session storage on a local filesystem.
"""

from __future__ import annotations

import errno
import os
from pathlib import Path
from typing import Optional

try:  # POSIX only. Imported as a module attribute so tests can prove the
    # unsupported-platform path explicitly.
    import fcntl
except ImportError:  # pragma: no cover - exercised through monkeypatching
    fcntl = None  # type: ignore[assignment]


class SessionBusyError(Exception):
    """Raised when another scan operation already holds the session lock."""


class SessionLock:
    """A held advisory lock. ``release()`` is idempotent.

    The lock file is intentionally left in place on release. ``flock`` state
    lives in the kernel, not in the file contents, so the next owner simply
    re-locks the same inode.
    """

    def __init__(self, path: Path, fd: int):
        self.path = path
        self._fd: Optional[int] = fd

    def release(self) -> None:
        if self._fd is None:
            return
        fd = self._fd
        self._fd = None
        try:
            if fcntl is not None:
                try:
                    fcntl.flock(fd, fcntl.LOCK_UN)
                except OSError:
                    # Closing the descriptor below also releases the lock.
                    pass
        finally:
            try:
                os.close(fd)
            except OSError:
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
    database initialisation. The lock file is opened without ``O_EXCL``: its
    mere existence proves nothing, only the kernel ``flock`` does.
    """
    if not session_id:
        raise ValueError("session_id must not be empty")
    if fcntl is None:
        raise RuntimeError(
            "Session locking requires POSIX fcntl.flock; this platform is "
            "unsupported and no weaker lock fallback is provided."
        )

    path = session_lock_path(session_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as exc:
        os.close(fd)
        if exc.errno in (errno.EACCES, errno.EAGAIN):
            raise SessionBusyError(
                f"session {session_id!r} is already in use by another scan "
                f"operation (lock: {path})"
            ) from exc
        raise
    return SessionLock(path, fd)
