"""Absolute transport alarm cannot be swallowed by socket address iteration."""
from contextlib import contextmanager
import math
import signal
import threading


class AbsoluteTransportDeadline(RuntimeError):
    """Terminal transport failure, deliberately not an OSError/TimeoutError."""


@contextmanager
def absolute_timeout(seconds):
    if not (threading.current_thread() is threading.main_thread()
            and math.isfinite(seconds) and seconds>0):
        raise ValueError('Dedicated main-thread finite positive transport deadline required')
    if signal.getitimer(signal.ITIMER_REAL)!=(0.0,0.0):
        raise ValueError('Existing alarm must not be replaced')
    old=signal.getsignal(signal.SIGALRM)
    def expired(signum,frame):
        raise AbsoluteTransportDeadline('Absolute transport deadline exceeded')
    signal.signal(signal.SIGALRM,expired)
    signal.setitimer(signal.ITIMER_REAL,seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        signal.signal(signal.SIGALRM,old)
