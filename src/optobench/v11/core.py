"""Wire and budget constants. Only public types."""

from math import pi
import signal
import time
from contextlib import contextmanager
from ..v1.common import require, strict, numbers

VERSION = "optobench/1.1"
REV = "solver-use-1"
VARIANTS = {
    ("ring", "predict"): ("through", "field"),
    ("ring", "diagnose"): ("branch", "mechanism"),
    ("ring", "design"): ("match", "process"),
    ("mzi", "predict"): ("ports", "field"),
    ("mzi", "diagnose"): ("phase", "imbalance"),
    ("mzi", "design"): ("match", "process"),
}
CELLS = tuple(VARIANTS)
PER_TYPE = {"demo": 2, "dev": 16, "test": 32}
WIDE = {"ring": [[0.88, 0.995], [0.88, 0.995]], "mzi": [[0.45, 1.0], [0.45, 1.0], [-pi, pi]]}
TIME = {"request": 90, "tool": 2, "session": 240}
LIMITS = {"actions": 4, "evaluations": 60, "analytic": 4, "iterations": 0}
TOL = 0.02
DEFAULT = {
    "forward": dict(channel="power", port=0, grid="base"),
    "test": {},
    "design": dict(port=0, profile="nominal"),
    "check": dict(port=0, profile="nominal"),
}
OPS = {"predict": ("forward",), "diagnose": ("test",), "design": ("design", "check")}


def inside(p, bounds):
    return numbers(p, len(bounds)) and all(a <= x <= b for x, (a, b) in zip(p, bounds))


def packet(q, track):
    require(track in ("tools", "direct"), "track")
    return dict(
        q,
        actions=4 if track == "tools" else 0,
        allowed=list(OPS[q["task"]]) if track == "tools" else [],
    )


def parse(text, q):
    require(type(text) is str and len(text) <= 4096, "format")
    try:
        obj = strict(text)
    except (ValueError, TypeError, RecursionError):
        raise ValueError("format") from None
    require(type(obj) is dict and type(obj.get("op")) is str, "format")
    if obj["op"] == "final":
        require(set(obj) == {"op", "values"} and numbers(obj["values"], q["length"]), "final_shape")
        if q["task"] == "diagnose":
            require(all(x in (0, 1) for x in obj["values"]), "final_binary")
    return obj


class Expired(BaseException):
    pass


@contextmanager
def clock_limit(seconds):
    """Wall-clock backstop in the serial POSIX runner, including slow streams."""
    if seconds <= 0:
        raise Expired

    def expire(*_):
        raise Expired

    previous = signal.signal(signal.SIGALRM, expire)
    started = time.monotonic()
    old = signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
        if old[0]:
            signal.setitimer(
                signal.ITIMER_REAL, max(0.00001, old[0] - time.monotonic() + started), old[1]
            )
