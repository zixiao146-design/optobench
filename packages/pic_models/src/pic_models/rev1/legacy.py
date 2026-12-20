"""Verify the 3.0 evidence using archived canonical states, not platform RNG byte identity."""

import csv, sys, time, platform, json, re, zipfile
from pathlib import Path
import numpy as np
from ..r3.io import sha, digest, need, read, save
from ..r3.records import match, same, real_review, review
from ..r3.judge import synth
from ..r3.results import summarize
from ..r3.features import features
from ..r3.protocol import groups

BINDING = "b4deda499a3cae76d173155df415cef848c34cca1987095d353082cf99f1d3c3"


def verify_states(a, states):
    cal = read(a / "real/preflight/calibration.json")
    replay = dict(groups=len(states), identical=0, numerically_same=0)
    need(len(states) == 256, "GROUPS")
    for row in groups("formal"):
        s = states[row["group"]]
        need(s["hidden_hash"] == digest(s["latent"]), "DEVICE")
        p, h = synth(row, cal)
        match(s["public"], p, "PUBLIC")
        match(s["latent"], h, "SEED_REPLAY")
        replay["numerically_same"] += 1
        replay["identical"] += int(digest(h) == s["hidden_hash"])
    return replay


def compare(old, new):
    # Original bytes were already checked. Only independently derived floats can round differently.
    count = diff = 0
    with old.open() as f, new.open() as g:
        for i, (x, y) in enumerate(zip(csv.reader(f), csv.reader(g), strict=True)):
            for u, v in zip(x, y, strict=True):
                if u == v:
                    continue
                need(
                    i > 0
                    and re.fullmatch(
                        r"-?\d+\.\d+(?:[eE][+-]?\d+)?|-?\d+[eE][+-]?\d+", u
                    )
                    is not None,
                    "EXACT_FIELD",
                )
                same(float(v), float(u), "DERIVED")
                diff += 1
            count += 1
    return dict(rows=count - 1, rounded=diff, original=sha(old), replay=sha(new))


def legacy(a, out):
    start = time.perf_counter()
    base = a.parent / "pic_core_r3_rev1/legacy"
    need(sha(base / "binding.json") == BINDING, "BINDING")
    meta = read(base / "binding.json")
    need(
        meta["manifest"] == sha(base / "original.sha256")
        and meta["states"] == sha(base / "states.json.gz"),
        "STATE_ARCHIVE",
    )
    originals = {}
    for line in (base / "original.sha256").read_text().splitlines():
        h, k = line.split("  ", 1)
        prefix = "artifacts/pic_core_r3/"
        if k.startswith(prefix) and not k.startswith(prefix + "wheels/"):
            need(sha(a / k[len(prefix) :]) == h, "ORIGINAL " + k)
        originals[k] = h
    need(len(originals) == 7331, "MANIFEST")
    cfg = read(a / "freeze.json")
    need(
        sha(a / "freeze.json") == meta["freeze"]
        and sha(a / "real/preflight/calibration.json") == meta["calibration"],
        "CONFIG",
    )
    for k, h in cfg["code"].items():
        need(
            originals["packages/pic_models/src/pic_models/r3/" + k + ".py"] == h,
            "ARCHIVED_GENERATOR",
        )
    states = read(base / "states.json.gz")
    replay = verify_states(a, states)
    result = review(a, a / "formal", identity=True, states=states)
    result["real"] = real_review(a)
    summarize(a, out)
    features(a, out)
    result["tables"] = {
        p.name: compare(a / "plots" / p.name, p) for p in sorted(out.glob("*.csv"))
    }
    need(
        len(result["tables"]) == 11
        and result["count"] == 3984
        and result["real"]["spectra"] == 97,
        "DENOMINATOR",
    )
    need(
        not any(
            v in sys.modules
            for v in (
                "sax",
                "jax",
                "pic_models.r3.solver",
                "pic_models.r3.network",
                "pic_models.r3.real",
            )
        ),
        "IMPORT",
    )
    result.update(
        state_replay=replay,
        reviewer=sha(Path(__file__)),
        machine=platform.platform(),
        python=sys.version,
        seconds=time.perf_counter() - start,
        generated=0,
        protocol="OB-PIC-3.0",
        platform_install="NOT_CHECKED",
        source="rev1 canonical appendix",
    )
    save(out / "verification.json", result)
    print(
        "legacy",
        replay,
        result["count"],
        result["real"],
        len(result["tables"]),
        result["seconds"],
    )
