"""Process-owned, nonblocking single-writer lease for one prospective book.

The stable lock path is never unlinked. Fork children close inherited duplicate
handles without LOCK_UN, and cannot claim the parent's process ownership.
"""
import fcntl
import os
from pathlib import Path
import stat
import weakref

_LIVE = weakref.WeakSet()


class LeaseError(ValueError):
    pass


def _after_fork_child():
    for lease in list(_LIVE):
        if lease._fd is not None:
            # flock ownership follows the open file description. LOCK_UN here
            # would unlock the parent's lease, so close the child duplicate only.
            try:
                os.close(lease._fd)
            except OSError:
                pass
        lease._fd = None
        lease._owner_pid = None
        lease._held = False


if hasattr(os, 'register_at_fork'):
    os.register_at_fork(after_in_child=_after_fork_child)


class SingleWriterLease:
    def __init__(self, book_path):
        self.book_path = Path(book_path).resolve()
        self.path = self.book_path.with_name(self.book_path.name + '.writer.lock')
        self._fd = None
        self._owner_pid = None
        self._held = False
        self._identity = None
        _LIVE.add(self)

    def __enter__(self):
        if self._held or self._fd is not None:
            raise LeaseError('Writer lease already held; no reentrant acquisition')
        flags = os.O_RDWR | os.O_CREAT | getattr(os, 'O_CLOEXEC', 0) | getattr(os, 'O_NOFOLLOW', 0)
        fd = os.open(self.path, flags, 0o600)
        try:
            st = os.fstat(fd)
            if not stat.S_ISREG(st.st_mode):
                raise LeaseError('Writer lease path must be a regular file')
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            current = os.lstat(self.path)
            if (current.st_dev, current.st_ino) != (st.st_dev, st.st_ino):
                raise LeaseError('Writer lease path identity changed')
            self._fd = fd
            self._owner_pid = os.getpid()
            self._identity = (st.st_dev, st.st_ino)
            self._held = True
        except BaseException:
            os.close(fd)
            raise
        return self

    def require_held(self):
        if not self._held or self._fd is None or self._owner_pid != os.getpid():
            raise LeaseError('Explicit process-owned writer lease required')
        st = os.fstat(self._fd)
        current = os.lstat(self.path)
        if self._identity != (st.st_dev, st.st_ino) or self._identity != (current.st_dev, current.st_ino):
            raise LeaseError('Writer lease path identity changed while held')
        return self

    def __exit__(self, exc_type, exc, tb):
        # An inherited object in a fork child must never release the parent's
        # lock. The at-fork hook normally invalidates it before Python resumes.
        if self._owner_pid != os.getpid() or not self._held or self._fd is None:
            return False
        fd = self._fd
        self._fd = None
        self._held = False
        self._owner_pid = None
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)
        return False
