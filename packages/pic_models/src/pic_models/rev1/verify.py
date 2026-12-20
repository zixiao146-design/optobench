"""Read-only evidence verifier. No use of the candidate fitter or the model service."""

from collections import Counter
import json, sys, time
from pathlib import Path
import numpy as np
from .experiment import uid, cal, agenda, check, bank, sample
from ..r3.protocol import LABELS, INIT, coordinates, price, POWER, IQ, GRID
from ..r3.records import need, check_one, same, match, read, digest, sha
from ..r3.io import save
from ..r3.judge import wave
from .certificate import Image, UN, CAP
from .public import (
    context,
    fit_view,
    decision_view,
    request,
    parse,
    select,
    protect,
    rule,
    threshold,
)
from .grade import grade, values
from . import VERSION, A


def proof(p, ids, y, cert):
    """Replay every cut with no optimizer; check the witness with a separate field expression."""
    n = len(y)
    tau = threshold(n)
    need(
        cert["binding"] == digest([p, ids, y])
        and cert["domain"] == p["box"]
        and cert["sigma"] == p["sigma"]
        and cert["n"] == n
        and set(cert["refs"]) == set(LABELS)
        and cert["family"] == "public-3.1/no cubic",
        "PROOF_BINDING",
    )
    same(cert["coordinates"], coordinates(ids), "PROOF_X")
    same(cert["threshold"], tau, "TAU", atol=1e-11, rtol=0)
    certain = []
    outer = []
    for label, t in cert["refs"].items():
        w = t["work"]
        box = np.array(p["box"])
        z = np.array(t["witness"])
        need(
            w["cap"] == CAP
            and w["boxes"] <= CAP
            and z.shape == (3,)
            and np.all((z >= box[0]) & (z <= box[1])),
            "CERT_DOMAIN",
        )
        if n == 0:
            need(t["state"] == "COMPATIBLE" and t["L"] == t["U"] == 0, "NO_POINTS")
            certain.append(label)
            outer.append(label)
            continue
        x = coordinates(ids)
        iq = np.array(ids) < 0
        v = abs(wave(p, z, label, x, stress=False)) ** 2
        c = wave(p, z, label, x[iq], cross=True, stress=False)
        v[iq] = c.real
        err = (np.r_[v, c.imag] - y) / p["sigma"]
        need(t["L"] <= err @ err <= t["U"], "WITNESS")
        f = Image(p, label, ids, y)
        same(t["U"], f.costs(z[None], z[None])[1][0], "UPPER")
        need(
            len(w["local"]) <= 5 and w["point_checks"] > 0 and w["search_evals"] <= 560,
            "SEARCH",
        )
        lo = box[:1]
        hi = box[1:]
        minimum = np.inf
        visited = 0
        for depth, (size, retained) in enumerate(w["rounds"]):
            need(len(lo) == size and size > 0 and depth < 24, "FRONTIER")
            visited += size
            vals = np.concatenate(
                [
                    f.costs(lo[j : j + 1024], hi[j : j + 1024])[0]
                    for j in range(0, len(lo), 1024)
                ]
            )
            prune = vals > tau[1]
            need(int(sum(~prune)) == retained, "COVER_COUNT")
            if prune.any():
                minimum = min(minimum, min(vals[prune]))
            l = lo[~prune]
            h = hi[~prune]
            mid = (l + h) / 2
            bins = np.array([[bool(i & b) for b in (4, 2, 1)] for i in range(8)])
            lo = np.where(bins, mid[:, None], l[:, None]).reshape(-1, 3)
            hi = np.where(bins, h[:, None], mid[:, None]).reshape(-1, 3)
        need(visited == w["boxes"], "BOXES")
        if t["U"] <= tau[0]:
            need(
                t["state"] == "COMPATIBLE" and t["why"] == "POINT" and t["L"] == 0, "IN"
            )
            certain.append(label)
            outer.append(label)
        elif not len(lo):
            need(
                t["state"] == "EXCLUDED"
                and t["why"] == "FULL_COVER"
                and t["L"] > tau[1],
                "EXCLUSION",
            )
            same(t["L"], minimum, "LOWER")
        else:
            need(
                t["state"] == UN
                and t["L"] == 0
                and (visited + len(lo) > CAP or len(w["rounds"]) == 24),
                "UNRESOLVED",
            )
            outer.append(label)
    need(
        sorted(certain) == cert["confirmed"]
        and sorted(outer) == cert["outer"]
        and cert["resolved"] == (certain == outer),
        "SET",
    )


def verify(r, p, h, ordered, replies, root):
    b = r["client"]
    s = b["sub"]
    row = r["run"]
    paid = r["paid"]
    info = context(p, row["task"], row["level"])
    phases = b["views"]
    local = row["actor"] == "local"
    ops = [v[0] for v in r["calls"]]
    expected = ["final"] if h["blocked"] else ["plan", "choose", "final"]
    if not b["error"]:
        need([v["stage"] for v in phases] == expected, "ORDER")
        need(len(replies) == (len(expected) if local else 0), "STEPS")
        if h["blocked"]:
            need(not paid and b["cost"] == [0] * 4 and s["choice"] == "domain", "RISK")
        else:
            calls = [v[1:] for v in r["calls"] if v[0] == "buy"]
            if local:
                need(
                    ops
                    == ["prior", "buy", "model"]
                    + (["buy"] if len(calls) > 1 else [])
                    + ["model", "model"],
                    "TIMELINE",
                )
            need(
                s["plan"] == phases[0]["reply"] and s["choice"] == phases[1]["reply"],
                "CHOOSE",
            )
            for i, view in enumerate(phases[:2]):
                spent = view["packet"]["spent"]
                partial = calls if i else calls[:1]
                ix = paid if i else INIT
                prelim = (
                    sorted(
                        [
                            min(f["starts"], key=lambda t: t["chi2"])
                            for f in b["fit"][:4]
                        ],
                        key=lambda v: v["chi2"],
                    )
                    if row["actor"] in ["F2", "F3", "local"]
                    else []
                )
                pack = fit_view(
                    info,
                    view["stage"],
                    partial,
                    ix,
                    ordered if i else prelim,
                    spent,
                    s["plan"] if i else None,
                )
                tr = b["trace"][: spent[1]]
                need(
                    spent
                    == [
                        price(ix),
                        len(tr),
                        sum(t[5] for t in tr),
                        sum(t[4] for t in tr),
                    ],
                    "SPEND",
                )
                match(view["packet"], pack, "FIT_VIEW")
            need(
                s["support"]
                == sorted(
                    v["label"] for v in ordered if v["label"] in s["choice"].split("|")
                )
                and s["candidates"] == ordered,
                "CHOSEN",
            )
            need(
                ("checks" in s) == bool(s["support"] and row["task"] == "design")
                and ("power" in s) == bool(s["support"] and row["task"] == "predict"),
                "TOOL",
            )
            if not local:
                need(s["choice"] == select(ordered, row["task"], price(paid)), "RULE")
        final = decision_view(info, s, b["cost"])
        match(phases[-1]["packet"], final, "POST_TOOL")
        need(
            s["inspection"] == phases[-1]["sha"] and phases[-1]["reply"] == s["intent"],
            "INSPECTION",
        )
        if not local:
            need(rule(final) == s["intent"], "INTENT")
        need(
            protect(final, s["intent"]) == s["protected"] == s["reason"]
            and s["decision"] == ("accept" if s["protected"] == "accept" else "reject"),
            "VETO",
        )
    for i, v in enumerate(phases):
        need(v["sha"] == digest(v["packet"]), "VIEW")
        if local and i < len(replies):
            req = read(
                root / "requests" / (r["key"] + "-" + str(i) + ".request.json.gz")
            )
            sample = request(v["stage"], v["packet"])
            need(all(req[k] == x for k, x in sample.items()), "REQUEST")
            if "reply" in v:
                need(v["reply"] == parse(v["stage"], replies[i]), "PARSE")
    cert = r["score"].get("reference")
    if row["task"] == "diagnose" and not h["blocked"]:
        need(cert is not None, "CERT")
        proof(p, paid, values(r["calls"]), cert)
    expected = grade(row, p, h, b, paid, r["calls"], cert)
    match(r["score"], expected, "SCORE")
    if cert and cert["resolved"]:
        valid = expected["valid"]
        submitted = s.get("support", []) if expected["accepted"] else None
        exact = (
            submitted == cert["confirmed"]
            if cert["confirmed"]
            else s.get("protected") == "missing"
        )
        need(bool(valid and exact) == expected["success"], "INDEPENDENT_SET")
    if expected.get("independent"):
        hard = expected["independent"]
        need(
            bool(
                all(hard["fine"]["tests"].values())
                and all(hard["coarse"]["tests"].values())
                and hard["difference"] < 0.004
            )
            == expected["success"],
            "HARD_TESTS",
        )


def jsonl(p):
    return [json.loads(q) for q in p.read_text().splitlines()]


def review(root, split="formal", sample_only=False):
    t = time.perf_counter()
    declaration = read(root / "schedule.json")
    rows = sample() if sample_only else agenda(split)
    if split == "formal":
        states = check()
        binding = digest(read(A / "freeze.json"))
        regenerated = bank("formal")
        for g, v in regenerated["groups"].items():
            # Serialized identity belongs to original bytes only.
            v["hidden_hash"] = states["groups"][g]["hidden_hash"]
        match(states, regenerated, "SEED")
    elif split == "dev":
        states = bank("dev")
        binding = digest(read(A / "development.json"))
    else:
        states = bank(split)
        binding = digest(states)
        rows = rows[:12]
    need(
        rows == declaration["rows"]
        and declaration["identity"] == binding
        and declaration["split"] == split,
        "SCHEDULE",
    )
    manifest = jsonl(root / "manifest.jsonl")
    need(
        len(manifest) == len(rows) == len(list((root / "shards").glob("*.gz"))), "COUNT"
    )
    if split == "formal" and not sample_only and (A / "run_manifest.jsonl").exists():
        need(manifest == jsonl(A / "run_manifest.jsonl"), "INDEX")
    tally = Counter()
    charge = np.zeros(4, int)
    total = 0
    refs = resolved = 0
    requests = []
    for m, row in zip(manifest, rows, strict=True):
        key = uid(row)
        path = root / "shards" / (key + ".gz")
        r = read(path)
        st = states["groups"][row["group"]]
        need(
            digest(st["latent"]) == st["hidden_hash"]
            and r["identity"] == binding
            and r["run"] == row,
            "STATE",
        )
        need(
            m == dict(**row, key=key, state=r["score"]["state"], sha256=sha(path)),
            "SHARD",
        )
        check_one(
            r,
            None,
            root,
            state=(st["public"], st["latent"]),
            revision=sys.modules[__name__],
        )
        tally[m["state"]] += 1
        if "client" in r:
            charge += r["client"]["cost"]
            total += r["score"]["judge_samples"]
            requests.extend(v[1]["key"] for v in r["calls"] if v[0] == "model")
        if "reference" in r["score"]:
            refs += 1
            resolved += int(r["score"]["reference"]["resolved"])
    if requests:
        ledger = jsonl(root / "requests/ledger.jsonl")
        need(
            requests == [x["key"] for x in ledger]
            and len(set(requests)) == len(requests) <= 576,
            "LEDGER",
        )
        for v in ledger:
            for k in ["request", "reply"]:
                need(
                    v[k]
                    == digest(
                        read(root / "requests" / (v["key"] + "." + k + ".json.gz"))
                    ),
                    "FIRST_FILE",
                )
    events = jsonl(root / "events.jsonl")
    need(
        [e["key"] for e in events if e["event"] == "end"] == [uid(r) for r in rows],
        "RUN_EVENTS",
    )
    need(
        not any(
            v in sys.modules
            for v in [
                "jax",
                "sax",
                "pic_models.r3.solver",
                "pic_models.r3.network",
                "pic_models.rev1.client",
            ]
        ),
        "IMPORT",
    )
    result = dict(
        protocol=VERSION,
        count=len(rows),
        requests=len(requests),
        generated=0,
        logical=charge,
        judge_samples=total,
        resolved=resolved,
        diagnostics=refs,
        tally=dict(tally),
        seconds=time.perf_counter() - t,
    )
    print(result, flush=True)
    return result
