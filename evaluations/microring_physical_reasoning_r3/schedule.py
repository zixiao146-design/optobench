"""Pre-committed roster. Record count, never index or truth, enters the resource calculation."""

from collections import defaultdict
import random
import statistics
from .common import RESULTS, read, PRIMARY, BRIDGE, digest
from .matrix import OOD

CORE = ("Qold", "Q-A", "Q-B", "Q-C", "Q-D", "Q-E")
PROBES = ("swap", "wording", "unit", "shift", "reverse", "repeat", "noise", "rescan")
NPROBE = 80
NEXTRA = 120
NTHINK = 80
NFULL = 40


def sizes():
    trial = read(RESULTS / "final-pilot.json")
    first = read(RESULTS / "pilot.json")
    times = defaultdict(list)
    for r in trial["runs"]:
        times[r["i"] if not r["variant"] else "low"].append(r["seconds"])
    core = statistics.mean(sum(t) for i, t in times.items() if i != "low")
    brief = statistics.mean(
        r["seconds"] for r in trial["runs"] if r["arm"] == "Q-C" and not r["variant"]
    )
    low = statistics.mean(times["low"])
    dense = statistics.mean(
        r["seconds"] for r in first["runs"] if r["plan"] == "M7-1025"
    )
    ancillary = (
        brief * (4 * NEXTRA + 8 * NPROBE + 120 * len(OOD))
        + NFULL * dense
        + NTHINK * low
    )
    hours = {
        str(n): round((core * n + ancillary) * 1.12 / 3600, 3)
        for n in (1200, 960, 800, 640, 400)
    }
    n = next((v for v in (1200, 960, 800, 640, 400) if hours[str(v)] <= 14), 400)
    return dict(
        main=n,
        probes=NPROBE,
        auxiliary=NEXTRA,
        thinking=NTHINK,
        dense=NFULL,
        ood=120,
        seconds=dict(core=core, short=brief, thinking=low, dense=dense),
        projected_hours=hours,
    )


def roster(n):
    """Implementation order is blocked by phase of research, then deterministically shuffled."""
    order = list(range(n))
    rng = random.Random(208331)
    rng.shuffle(order)
    # Randomized balanced candidate permutations independent of physical draw, group tag or label.
    codes = {i: k % 6 for k, i in enumerate(order)}
    for phase in ("bridge", "main", "robustness", "shifted", "dense"):
        queue = []
        for i in order:
            code = codes[i]
            if phase == "bridge":
                for plan in (BRIDGE, PRIMARY):
                    queue.append(("sealed", i, plan, "Qold", "", code))
            if phase == "main":
                queue.extend(("sealed", i, PRIMARY, arm, "", code) for arm in CORE[1:])
            if phase == "robustness":
                if i < NPROBE:
                    queue.extend(
                        ("sealed", i, PRIMARY, "Q-C", variant, code)
                        for variant in PROBES
                    )
                if i < NTHINK:
                    queue.append(("sealed", i, PRIMARY, "Q-C", "thinking", code))
                if i < NEXTRA:
                    queue.extend(
                        ("sealed", i, plan, "Q-C", "", code)
                        for plan in (BRIDGE, "M3-25", "M4-49", "M1-97")
                    )
            if phase == "dense" and i < NFULL:
                queue.append(("sealed", i, "M7-1025", "Q-C", "", code))
            if phase == "shifted" and i < 120:
                queue.extend((domain, i, PRIMARY, "Q-C", "", code) for domain in OOD)
        rng.shuffle(queue)
        yield from queue


def key(rec):
    panel, i, plan, arm, variant, code = rec
    return f"{panel}/{i:05}/{plan}/{arm}-{variant or 'base'}"


def schedule_summary(size):
    req = list(roster(size))
    assert len({key(r) for r in req}) == len(req)
    return dict(jobs=len(req), max_requests=len(req) + size, roster_sha256=digest(req))
