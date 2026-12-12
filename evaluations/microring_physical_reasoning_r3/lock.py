"""One-way protocol lock. Private binding stays out of Git. Verification is read-only."""

from hashlib import sha256
import argparse
import subprocess
import os
from .common import (
    BASE,
    ROOT,
    HERE,
    STATE,
    HIST,
    DEV_SEED,
    read,
    sha,
    digest,
    require,
    report,
)
from .matrix import cohort, COMPUTE, OOD
from .schedule import sizes, schedule_summary

FILES = COMPUTE + (
    "contrasts.py",
    "independent.py",
    "showcase.py",
    "lock.py",
    "schedule.py",
    "ledger.py",
    "trial.py",
    "messages.py",
    "blind.py",
    "tests_protocol.py",
    "tests_physics.py",
    "tests_numeric.py",
    "resume.py",
    "pilot.py",
    "data-card.md",
    "model-card.md",
    "preregistration.md",
    "scoring.md",
    "numerical.md",
    "error-taxonomy.md",
    "results/inventory.json",
    "results/resume.json",
    "results/pilot.json",
    "results/final-pilot.json",
    "results/development-numeric.csv.gz",
)
LOCK = HERE / "freeze.json"
SECRET = STATE / "sealed.seed"
HISTORY = (
    "AGENTS.md",
    "docs/microring-exam",
    "evaluations/microring_real_chips",
    "evaluations/microring_evidence_controls",
    "evaluations/microring_observability_r2",
    "evaluations/microring_qwen",
    "benchmarks/microring_v02",
    "benchmarks/microring_v03",
)


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args]).decode().strip()


def history():
    git("merge-base", "--is-ancestor", BASE, "HEAD")
    git("diff", "--exit-code", "--quiet", BASE, "--", *HISTORY)
    tree = git("ls-tree", "-r", BASE, "--", *HISTORY).splitlines()
    return dict(paths=HISTORY, count=len(tree), tree_sha256=digest(tree))


def config():
    return read(LOCK)["size"]


def binding(seed):
    def tag(s, i, d=None):
        return sha256(f"r3/{s}/{i}/{d}".encode()).hexdigest()[:20]

    ids = {
        (domain, i): tag(seed, i, domain if domain in OOD else None)
        for domain, i in cohort("sealed")
    }
    previous = {
        tag(s, i)
        for s, n in [(DEV_SEED, 2000), (7791831, 40), (6280993, 12), (6381904, 6)]
        for i in range(n)
    }
    previous.update(tag(DEV_SEED, i, "equivalent") for i in range(120))
    require(len(set(ids.values()) - previous) == len(ids), "groups crossed a split")
    return dict(
        sha256=sha(SECRET),
        groups=len(ids),
        group_assignment=digest(list(ids.items())),
        excluded_groups=len(previous),
        excluded_sha256=digest(sorted(previous)),
    )


def manifest():
    size = sizes()
    return dict(
        version="physical-reasoning-r3.0",
        base=BASE,
        history=history(),
        protocol={p: sha(HERE / p) for p in FILES},
        model={
            **HIST,
            "timeout_s": 60,
            "timeout_thinking_s": 120,
            "thinking_tokens": 3072,
            "dense_ctx": 32768,
        },
        size=size,
        schedule=schedule_summary(size["main"]),
        private=binding(int(SECRET.read_text())),
    )


def freeze():
    require(not LOCK.exists(), "already frozen")
    require(not (STATE / "wire").exists(), "wire exists")
    if not SECRET.exists():
        STATE.mkdir(parents=True, exist_ok=True)
        with os.fdopen(
            os.open(SECRET, os.O_EXCL | os.O_CREAT | os.O_WRONLY, 0o600), "w"
        ) as f:
            f.write(str(int.from_bytes(os.urandom(16), "big")) + "\n")
    report(LOCK, manifest())
    print(sha(LOCK), config()["main"])


def verify():
    paths = [str(p.relative_to(ROOT)) for p in (LOCK, *(HERE / f for f in FILES))]
    require(
        len(git("ls-files", "--", *paths).splitlines()) == len(paths), "not tracked"
    )
    git("diff", "--quiet", "--exit-code", "HEAD", "--", *paths)
    require(
        digest(read(LOCK)) == digest_sorted(manifest()),
        "protocol or private commitment changed",
    )
    return int(SECRET.read_text())


def digest_sorted(v):
    import json

    return digest(json.loads(json.dumps(v, sort_keys=True)))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["freeze", "verify"])
    if p.parse_args().command == "freeze":
        freeze()
    else:
        verify()
        print("verified", sha(LOCK))
