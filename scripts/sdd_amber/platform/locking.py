"""One write lock per blueprint, shared by every ``sdd-amber`` process (D00119).

Several processes change the same files at the same time: parallel resolver or extract agents call ``decision new``,
``inbox add`` and ``audit new``, hooks regenerate ``inbox/status.json``, a skill refreshes ``status.json``. Atomic
writes prevent torn files but not lost updates (two processes read the same counter and both take the next number).
The lock serialises every read-modify-write of blueprint files.

* The lock is an operating-system lock (``msvcrt`` on Windows, ``fcntl`` elsewhere) on a file in the system temporary
  folder named after the blueprint's real path, so the project gets no extra file and every path form of the same
  project (links, junctions, drive letter case) shares one lock.
  The operating system releases it when the process ends, so a crashed process never leaves a stale lock.
* It is re-entrant inside one process: a command that holds it can call functions that take it again.
* Waiting is bounded (``timeout``). After the timeout the caller gets ``LockTimeout``; commands report it as an error
  instead of writing without the lock.
"""
from __future__ import annotations

import os
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Dict, Iterator, Optional, Tuple

DEFAULT_TIMEOUT = 120.0
POLL_SECONDS = 0.05
LOCK_NAME = "write.lock"

_held = {}  # type: Dict[str, Tuple[int, int]]  # lock path -> (file descriptor, depth)
_guard = threading.Lock()


class LockTimeout(Exception):
    """The lock was not free within the timeout."""


def lock_path(root: Path, name: str = LOCK_NAME) -> Path:
    import hashlib
    import tempfile
    real = os.path.normcase(os.path.realpath(os.path.abspath(str(root))))
    digest = hashlib.sha1(real.encode("utf-8")).hexdigest()[:20]
    return Path(tempfile.gettempdir()) / "sdd-amber-locks" / ("%s.%s" % (digest, name))


def _try_lock(fd: int) -> bool:
    try:
        if os.name == "nt":
            import msvcrt
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def _unlock(fd: int) -> None:
    try:
        if os.name == "nt":
            import msvcrt
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_UN)
    except OSError:
        pass


def acquire(root: Path, timeout: Optional[float] = None, name: str = LOCK_NAME) -> bool:
    """Take the lock (or deepen it when this process holds it). Returns False when there is no ``.amber`` folder
    (nothing to protect). Raises ``LockTimeout`` after ``timeout`` seconds."""
    if not (Path(root) / ".amber").is_dir():
        return False
    path = lock_path(root, name)
    key = os.path.normcase(os.path.abspath(str(path)))
    with _guard:
        if key in _held:
            fd, depth = _held[key]
            _held[key] = (fd, depth + 1)
            return True
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(path), os.O_RDWR | os.O_CREAT, 0o644)
    limit = time.monotonic() + (DEFAULT_TIMEOUT if timeout is None else timeout)
    while not _try_lock(fd):
        if time.monotonic() >= limit:
            os.close(fd)
            raise LockTimeout("another sdd-amber process holds %s" % path)
        time.sleep(POLL_SECONDS)
    with _guard:
        _held[key] = (fd, 1)
    return True


def release(root: Path, name: str = LOCK_NAME) -> None:
    key = os.path.normcase(os.path.abspath(str(lock_path(root, name))))
    with _guard:
        if key not in _held:
            return
        fd, depth = _held[key]
        if depth > 1:
            _held[key] = (fd, depth - 1)
            return
        del _held[key]
    _unlock(fd)
    os.close(fd)


@contextmanager
def hold(root: Optional[Path], timeout: Optional[float] = None, name: str = LOCK_NAME) -> Iterator[None]:
    """``with hold(root): ...`` -- the blueprint write lock for the block (no-op without a root). Another ``name`` is
    another, independent lock of the same blueprint."""
    taken = acquire(root, timeout, name) if root is not None else False
    try:
        yield
    finally:
        if taken:
            release(root, name)
