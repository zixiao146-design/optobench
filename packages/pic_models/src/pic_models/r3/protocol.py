"""Only public constants and the acquisition alphabet are shared by both processes."""

import numpy as np
from .io import digest

VERSION = "OB-PIC-3.0"
TASKS = ("predict", "diagnose", "design")
FAMILIES = ("mzi", "ring")
DOMAINS = ("S1", "S2", "S3", "S4")
METHODS = ("F0", "F1", "F2", "F3")
LEVELS = {
    "low": [16, 128, 32, 65536],
    "main": [32, 512, 128, 262144],
    "high": [64, 2048, 512, 1048576],
}
SEEDS = {"dev": "f347-dev-v3", "select": "dfa2-select-v3", "formal": "715ce3-test-v3"}
SIZE = {"dev": 12, "select": 8, "formal": 32}
SIG = 0.002
LABELS = ("plain+", "plain-", "extra+", "extra-")
# x is frequency offset in cycles of the nominal phase, not a wavelength in nm.
POWER = np.unique(np.r_[np.linspace(-0.82, 0.82, 141), np.linspace(-0.07, 0.07, 83)])
IQ = np.array([0.0, -0.019, 0.019, -0.05, 0.05, -0.28, 0.35])
INIT = [
    int(np.argmin(abs(POWER - v)))
    for v in (-0.76, -0.46, -0.18, -0.04, 0.0, 0.04, 0.26, 0.68)
]
GRID = np.linspace(-0.79137, 0.78261, 157)


def groups(split):
    for kind in FAMILIES:
        for domain in DOMAINS:
            for index in range(SIZE[split]):
                uid = digest([SEEDS[split], kind, domain, index])[:20]
                yield dict(
                    group=uid, split=split, kind=kind, domain=domain, index=index
                )


def agenda(split="formal", nmodel=0):
    for g in groups(split):
        for task in TASKS:
            for level in (
                ("main", "low", "high")
                if split == "formal" and g["index"] < 4
                else ("main",)
            ):
                for actor in METHODS:
                    yield dict(**g, actor=actor, level=level, task=task, repeat=0)
            if g["index"] < nmodel:
                for rep in range(3 if nmodel == 4 and g["index"] == 0 else 1):
                    yield dict(**g, actor="local", level="main", task=task, repeat=rep)


def uid(r):
    return digest([VERSION, r])[:24]


def coordinates(ids):
    return np.array([POWER[i] if i >= 0 else IQ[-i - 1] for i in ids])


def price(ids):
    return sum(1 + (int(i) < 0) for i in ids)


def legal(ids, prior, p):
    return all(
        type(i) == int and (-len(IQ) if p["coherent"] else 0) <= i < len(POWER)
        for i in ids
    ) and len(set(ids + prior)) == len(ids) + len(prior)


def schedule(split="formal", nmodel=0):
    rows = list(agenda(split, nmodel))
    return sorted(rows, key=lambda r: r["actor"] == "local")
