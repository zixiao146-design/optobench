"""Read-only semantic review. No import of solvers, SAX, JAX, local inference or fit."""

from collections import Counter
import csv, json
import numpy as np
from .io import need, read, digest, sha, encode
from .judge import synth, wave, measurements, score
from .protocol import (
    schedule,
    uid,
    GRID,
    LEVELS,
    LABELS,
    SIG,
    price,
    INIT,
    legal,
    coordinates,
)
from .check_circuit import verify
from .run import plan


def same(a, b, why="NUMERIC", atol=2e-11, rtol=2e-10):
    a = np.asarray(a)
    b = np.asarray(b)
    need(
        a.shape == b.shape
        and np.isfinite(a).all()
        and np.isfinite(b).all()
        and np.all(abs(a - b) <= atol + rtol * abs(b)),
        why,
    )


def match(a, b, why="SCORE"):
    if isinstance(b, dict):
        need(isinstance(a, dict) and a.keys() == b.keys(), why)
        for k, v in b.items():
            match(a[k], v, why + "." + k)
    elif (
        isinstance(b, (list, np.ndarray))
        and len(b) > 0
        and isinstance(b[0], (int, float, np.number))
    ):
        same(a, b, why)
    elif isinstance(b, (float, np.floating)):
        same(a, b, why)
    else:
        need(encode(a) == encode(b), why)


def independent(c, model, x, u=0.0, cross=False):
    return wave(c, model["z"], model["label"], x, u, cross, False)


def check_design(p, d, selected):
    s = p["specification"]
    ring = p["kind"] == "ring"
    width = 0.0021 if ring else 0.0141
    short = (
        s["x0"]
        + np.r_[
            np.linspace(-width, width, 7),
            np.linspace(-0.514, -0.486, 5),
            np.linspace(0.486, 0.514, 5),
        ]
    )
    full = np.r_[short, s["x0"] + np.linspace(-0.205, 0.205, 301)]
    need(len(d["checks"]) >= 2, "CANDIDATES")
    for check in d["checks"]:
        worst = []
        feasible = []
        need(len(check["profiles"]) == len(selected), "ALL_BRANCHES")
        for v, h in zip(check["profiles"], selected):
            need(v["label"] == h["label"], "LABEL")
            y = abs(independent(p, h, full, check["trim"])) ** 2
            same(v["power"], y, "DESIGN_POWER")
            a, b = (y[7:17], y[:7]) if ring else (y[:7], y[7:17])
            ratio = p["ng0"] / h["z"][1]
            margin = {
                "passed": min(a) - s["pass_min"],
                "stopped": s["stop_max"] - max(b),
                "fsr": min(ratio - 0.95, 1.05 - ratio),
                "length": 130 - p["length_um"],
                "trim": np.pi - abs(check["trim"]),
                "floor": max(b) - s["same_channel_floor"],
            }
            if ring:
                w = np.sum(y[17:] < 0.5 * (min(y[17:]) + np.median(a))) * 0.41 / 300
                margin["width"] = min(w - 0.007, 0.155 - w)
                same(v["width"], w, "WIDTH")
            match(v["margin"], margin, "CONSTRAINTS")
            feasible.append(min(margin.values()) >= 0)
            worst.append(1 - min(a) + max(b))
            same(v["loss"], worst[-1], "COST")
        same(check["worst"], max(worst), "WORST")
        need(check["feasible"] == all(feasible), "FEASIBLE")
    optimum = min(d["checks"], key=lambda x: (not x["feasible"], x["worst"]))
    need(
        optimum["trim"] == d["trim"] and optimum["feasible"] == d["feasible"], "OPTIMUM"
    )
    if d["trace"]:
        need(d["trace"][0]["trim"] == d["initial"], "START")
    for step in d["trace"]:

        def values(u):
            y = abs(np.stack([independent(p, h, short, u) for h in selected])) ** 2
            l = np.mean(y[:, :7], 1) + 1 - np.mean(y[:, 7:], 1)
            return l if ring else 2 - l

        u = step["trim"]
        dh = 1.0e-6
        same(step["loss"], values(u), "OPT_LOSS")
        same(
            step["derivative"],
            (values(u + dh) - values(u - dh)) / (2 * dh),
            "OPT_GRAD",
            atol=2e-7,
            rtol=3e-6,
        )


def check_one(r, cal, root, *, state=None, revision=None):
    row = r["run"]
    p, h = synth(row, cal) if state is None else state
    key_fn = uid if revision is None else revision.uid
    need(key_fn(row) == r["key"], "RUN_ID")
    if r["score"]["state"] in ("INFRA", "TIMEOUT"):
        need(r.get("error") and not r["score"]["success"], "FAILURE")
        return
    match(r["public"], p, "PUBLIC")
    need(r["hidden_hash"] == digest(h), "DEVICE")
    b = r["client"]
    sub = b["sub"]
    paid = []
    replies = []
    need(r["calls"][0][0] == "prior", "ZERO")
    for i, (op, arg, reply) in enumerate(r["calls"]):
        if op == "buy":
            need(legal(arg, paid, p) and (paid or arg == INIT), "ACTIONS")
            same(reply, measurements(p, h, arg), "READING")
            paid.extend(arg)
        elif op == "prior":
            if revision is not None and h["blocked"]:
                need(i == 0 and reply and arg == {"rejected": True},"DOMAIN_PRIOR")
                continue
            need(i == 0 and reply and arg["z"] == [0.0, p["ng0"], p["base"]], "PRIOR")
            same(arg["grid"], GRID, "GRID")
            same(
                arg["power"],
                abs(independent(p, dict(label="plain+", z=arg["z"]), GRID)) ** 2,
                "ZERO_ARRAY",
            )
        else:
            need(op == "model" and row["actor"] == "local", "MODEL")
            key = r["key"] + "-" + str(len(replies))
            need(key == arg["key"], "SEQUENCE")
            request = read(root / "requests" / (key + ".request.json.gz"))
            need(
                digest({k: request[k] for k in ("system", "format", "prompt")})
                == arg["binding"],
                "PROMPT",
            )
            need(
                request["model"] == "gemma3:4b"
                and request["options"]
                == dict(num_ctx=8192, temperature=0, num_predict=110, seed=1129),
                "MODEL_ID",
            )
            first = read(root / "requests" / (key + ".reply.json.gz"))
            need(
                reply == first.get("response") or ("error" in first and b["error"]),
                "FIRST",
            )
            prompt = json.loads(request["prompt"])
            need(prompt["source"] == p and prompt["task"] == row["task"], "PAYLOAD")
            if "coordinates" in prompt:
                same(prompt["coordinates"], coordinates(paid), "DISPLAYED_X")
            replies.append(reply)
    need(paid == r["paid"], "PAID")
    tr = b["trace"]
    charge = [price(paid), len(tr), sum(t[5] for t in tr), sum(t[4] for t in tr)]
    need(
        charge == b["cost"]
        and all(z <= m for z, m in zip(charge, LEVELS[row["level"]])),
        "LEDGER",
    )
    need(
        all(
            len(t) == 7
            and t[4] > 0
            and t[6] >= 0
            and t[5] == int(t[0] in ("jac", "opt"))
            for t in tr
        ),
        "TRACE",
    )
    s = b["reduced"]
    need(
        s["primitives"] == 2 * charge[1]
        and s["transfer_elements"] == charge[3] * (2 if row["kind"] == "mzi" else 1),
        "PRIMITIVES",
    )
    if b["selection"]:
        t = b["selection"]
        x = coordinates(t["options"])
        curves = []
        for mode, label, z, *_ in tr:
            if mode != "spread":
                continue
            m = dict(label=label, z=z)
            curves.append(
                np.where(
                    np.array(t["options"]) < 0,
                    independent(p, m, x, cross=True),
                    abs(independent(p, m, x)) ** 2,
                )
            )
        same(
            t["variance"],
            np.var(curves, axis=0) / np.where(np.array(t["options"]) < 0, 2, 1),
            "SPREAD",
        )
    final = {}
    for fit in b["fit"]:
        ids = fit["ids"]
        need(ids == paid[: len(ids)], "FUTURE")
        tgt = measurements(p, h, ids)
        x = coordinates(ids)
        m = np.array(ids) < 0
        for mod in fit["starts"]:
            z = np.array(mod["z"])
            need(np.all(z >= p["box"][0]) and np.all(z <= p["box"][1]), "FIT_DOMAIN")
            est = abs(independent(p, mod, x)) ** 2
            iq = independent(p, mod, x[m], cross=True)
            est[m] = iq.real
            chi = np.sum(((np.r_[est, iq.imag] - tgt) / SIG) ** 2)
            same(chi, mod["chi2"], "CHI", atol=3.0e-7)
            same(mod["red"], chi / (len(tgt) - 3), "RED", atol=1.0e-7)
        if len(ids) == len(paid):
            final[mod["label"]] = min(fit["starts"], key=lambda t: t["chi2"])
    ordered = sorted(final.values(), key=lambda t: t["chi2"])
    if sub.get("candidates"):
        need(ordered == sub["candidates"], "FIT_ORDER")
        if revision is None and row["actor"] != "local":
            need(
                sub["support"]
                == sorted(
                    x["label"] for x in ordered if x["chi2"] <= ordered[0]["chi2"] + 16
                ),
                "SELECTION",
            )
    if revision is None and replies and not b["error"]:
        obj = json.loads(replies[-1])
        need((obj["decision"] == "accept") == (sub["decision"] == "accept"), "REPLY")
        if paid:
            need(
                json.loads(replies[0])["plan"] == sub["plan"]
                and sorted(obj["support"].split("|")) == sub["support"],
                "PARSE",
            )
    selected = [v for v in ordered if v["label"] in sub.get("support", [])]
    if "power" in sub:
        a = np.stack([abs(independent(p, o, GRID)) ** 2 for o in selected])
        same(sub["curves"], a, "SPECTRA")
        same(sub["power"], a.mean(0), "FORECAST")
        same(sub["bounds"], [a.min(0), a.max(0)], "ENVELOPE")
    if "checks" in sub:
        check_design(p, sub, selected)
        if "controls" in sub:
            need(set(sub["controls"]) == {"point", "nominal"}, "AUX")
            costs = np.array(sub["primary_cost"])
            for role, v in sub["controls"].items():
                check_design(p, v["design"], [v["choice"]])
                need(
                    v["choice"]
                    == (
                        ordered[0]
                        if role == "point"
                        else dict(z=[0.0, p["ng0"], p["base"]], label="plain+")
                    ),
                    "CONTROL",
                )
                costs += v["cost"]
            same(costs, charge, "CHARGES", 0, 0)
    if revision is not None:
        return revision.verify(r, p, h, ordered, replies, root)
    valid = b["error"] is None and sub.get("decision") in ("accept", "reject")
    if valid and sub["decision"] == "accept":
        valid = (
            bool(sub.get("support"))
            and {"design": "trim", "predict": "power", "diagnose": "support"}[
                row["task"]
            ]
            in sub
        )
    need(not valid or set(sub["support"]) <= set(LABELS), "SUBMISSION")
    match(r["score"], score(p, h, row, sub, paid, charge, valid), "GRADE")


def review(a, root, subset=False, identity=True, *, states=None):
    manifest = [
        json.loads(r) for r in (root / "manifest.jsonl").read_text().splitlines()
    ]
    rows = list(schedule("formal", 4))
    if subset:
        rows = [
            r
            for r in rows
            if r["index"] == 0 and r["actor"] == "F1" and r["level"] == "main"
        ]
    need(len(rows) == len(manifest) == len(set(r["key"] for r in manifest)), "COUNT")
    cal = read(a / "real/preflight/calibration.json")
    freeze = read(a / "freeze.json")
    if identity:
        need(plan(a) == freeze, "BINDING")
    tally = Counter()
    cost = np.zeros(4, int)
    g = 0
    for j, (m, row) in enumerate(zip(manifest, rows, strict=True)):
        key = uid(row)
        p = root / "shards" / (key + ".gz")
        r = read(p)
        need(
            r["identity"] == digest(freeze)
            and row == r["run"]
            and (
                row | {"key": key, "state": r["score"]["state"], "sha256": m["sha256"]}
            )
            == m,
            "PAIR",
        )
        state = None
        if states is not None:
            v = states[row["group"]]
            need(v["keys"][key]==m["sha256"] and v["hidden_hash"]==r["hidden_hash"], "DEVICE_BINDING")
            state = v["public"], v["latent"]
        check_one(r, cal, root, state=state)
        if identity:
            need(sha(p) == m["sha256"], "ARCHIVE")
        tally[m["state"]] += 1
        if "client" in r:
            cost += r["client"]["cost"]
            g += sum(c[0] == "model" for c in r["calls"])
        if (j + 1) % 500 == 0:
            print("reviewed", j + 1, flush=True)
    if not subset:
        need(
            manifest
            == [
                json.loads(r)
                for r in (a / "run_manifest.jsonl").read_text().splitlines()
            ],
            "INDEX",
        )
        ledger = [
            json.loads(x)
            for x in (root / "requests/ledger.jsonl").read_text().splitlines()
        ]
        need(len(ledger) == len(set(q["key"] for q in ledger)) == g <= 288, "REQUESTS")
        if identity:
            for q in ledger:
                for key in ("request", "reply"):
                    need(
                        q[key]
                        == digest(
                            read(
                                root / "requests" / (q["key"] + "." + key + ".json.gz")
                            )
                        ),
                        "BINDING",
                    )
    return dict(
        count=len(rows), tally=dict(tally), logical=cost, requests=g, identity=identity
    )


def raw_check(r, raw, packet):
    from scipy.io import loadmat

    def raw_level(key):
        mat = loadmat(raw / (key + ".mat"), simplify_cells=True)
        if "testResult" in mat:
            t = mat["testResult"]
            return t["header"]["wavelength"], t["rows"]["channel_2"]
        return mat["scandata"]["wavelength"] * 1e9, mat["scandata"]["power"]

    x, y = raw_level(r["id"])
    valid = np.isfinite(y) & (y > -65) & (y <= 5) & (x >= 1522) & (x <= 1568)
    if r["reference"]:
        xr, v = raw_level(r["reference"])
        need(np.array_equal(x, xr), "REF")
        valid &= (v > -65) & (v <= 5)
        y = y - v
    ix = np.flatnonzero(valid)
    need(
        np.array_equal(ix, packet["ix"]) and len(ix) == packet["base"]["valid"], "MASK"
    )
    same(packet["x"], x[ix], "AXIS", 1.0e-9, 0)
    same(packet["y"], y[ix], "LEVEL")
    need(np.all(np.diff(x) > 0), "ORDER")
    return x, y, valid


def check_spectrum(r, d, raw, cal, rows):
    from .check_circuit import ref

    x, y, valid = raw_check(r, raw, d)
    need(d["binding"] == cal["binding"] and r["design_um"] > 0, "BINDING")
    prior = cal["priors"][r["kind"]]
    for k, (n, s) in prior.items():
        same(d["zero"][k], 299792.458 / (r["design_um"] * n), "ZERO_FSR")
    idx = np.flatnonzero((x >= 1522) & (x <= 1568))
    for tr in ["B", "C"]:
        g = d["tracks"][tr]
        paid = (
            idx[x[idx] < 1554.0]
            if tr == "C"
            else idx[np.linspace(0, len(idx) - 1, 256, dtype=int)]
        )
        test = np.setdiff1d(np.flatnonzero(valid), paid)
        need(
            np.array_equal(paid, g["train"]) and np.array_equal(test, g["test"]),
            "DISCLOSURE",
        )
        xx = x[test]
        for k in prior:
            f = g["runs"][k]
            best = f["best"]
            c = best["card"]
            need(
                c["origin"] == r["id"]
                and c["binding"] == cal["binding"]
                and c["kind"] == r["kind"]
                and c["length_um"] == r["design_um"],
                "CARD",
            )
            if tr == "B" or k != "B1":
                same([c["ng"], c["slope_per_THz"]], prior[k], "TRANSFER")
            need(
                f["paid"] == int(sum(valid[paid]))
                and f["samples"] == f["paid"] * f["evaluations"],
                "FIT_BUDGET",
            )
            if c["kind"] == "ring":
                d2 = f["compat"][1]
                need(d2["t"] == c["a"] and d2["a"] == c["t"], "TWIN")
            need(best == min(f["starts"], key=lambda r: r["cost"]), "FIT_MIN")

            def instrument(xt):
                df = (np.reciprocal(xt) - 1.0 / 1550.0) * (299792458.0 / 1000)
                same(
                    df,
                    299792458 * (1550 - xt) / (1550000 * xt),
                    "AXIS_THz",
                    atol=7e-14,
                    rtol=0,
                )
                z = ref(c["kind"], [c], xt, frequency=df)[
                    :, 2 if c["kind"] == "mzi" else 1, 0
                ]
                offset = (xt - 1545) / 25
                return 20 * np.log10(
                    np.maximum(abs(z), 1e-6)
                ) + np.polynomial.polynomial.polyval(offset, best["base"])

            same(g["pred"][k], instrument(xx), "RAW_DB", atol=3e-8)
            j = paid[valid[paid]]
            loss = np.sum(0.45**2 * (np.hypot(1, (instrument(x[j]) - y[j]) / 0.45) - 1))
            same(best["cost"], loss, "FIT_LOSS", atol=1e-6)
        for k in ["A0", "B1", "B2", "linear"]:
            src = ["B1", "low", "high"] if k == "B2" else [k]
            arr = np.stack([g["pred"][v] for v in src])
            er = np.median(arr, axis=0) - y[test]
            a = rows[(r["id"], tr, k)]
            same(float(a["rmse_db"]), np.linalg.norm(er) / np.sqrt(len(er)), "SUMMARY")
            same(
                float(a["worst_db"]),
                max(np.sqrt(np.mean(v * v)) for v in np.array_split(er, 8)),
                "WORST",
            )
            same(float(a["mean_width_db"]), np.mean(np.ptp(arr, axis=0)), "WIDTH")
            need(
                int(a["scored"]) == len(test) and int(a["paid"]) == len(paid),
                "DENOMINATOR",
            )


def membership(rows):
    pairs = {}
    dies = {}
    series = {}
    files = {}
    for r in rows:
        role = r["role"]
        need(pairs.setdefault(r["group"], role) == role, "SPLIT")
        if r["kind"] == "ring":
            need(dies.setdefault(r["die"], role) == role, "DIE")
        if r["kind"] == "mzi":
            need(series.setdefault(r["series"], role) == role, "SERIES")
        if r.get("raw_sha256"):
            need(files.setdefault(r["raw_sha256"], role) == role, "DUPLICATE")


def real_review(a):
    cal = read(a / "real/preflight/calibration.json")
    roles = read(a / "catalog/roles.json")
    membership(roles)
    registries = []
    count = 0
    for phase in ("preflight", "holdout"):
        q = a / "real" / phase
        need(read(q / "calibration.json") == cal, "PRIORS")
        if phase == "holdout":
            need(read(a / "real/predictions.json") == read(q / "zero.json"), "PRIOR")
        reg = read(q / "registry.json")
        registries.extend(reg)
        scores = list(csv.DictReader((q / "devices.csv").open()))
        by = {(s["id"], s["track"], s["method"]): s for s in scores}
        need(len(scores) == len(by), "DUPLICATES")
        for rec in reg:
            k = rec["id"]
            raw = a / "data" / (k + ".mat")
            r = next(t for t in roles if t["id"] == k)
            need(r["group"] == rec["group"] and r["role"] == rec["role"], "SPLIT")
            if r["kind"] == "archive_check":
                continue
            need(sha(raw) == rec["raw_sha256"], "MAT")
            if rec["state"] not in ("SPECTRUM", "REPEAT"):
                continue
            d = read(a / "arrays" / phase / (k + ".json.gz"))
            need(
                d["raw_sha256"] == rec["raw_sha256"]
                and d["zero"] == read(q / "zero.json")[k],
                "INPUT",
            )
            check_spectrum(r, d, a / "data", cal, by)
            f = d["features"]["1" if r["kind"] == "ring" else "41"]
            if f["reg"] and f["ratio"] <= 1.25:
                fr = 299792.458 / np.array(f["positions"])
                order = np.arange(len(fr))
                fit = np.polynomial.polynomial.polyfit(
                    fr - 299792.458 / 1550.0, -order, 2 if len(fr) > 3 else 1
                )
                target = 1.0e3 / fit[1]
                same(f["reg"], target, "FSR_FIT", atol=1e-7)
                for m in ("A0", "B1"):
                    same(
                        float(by[k, "A", m]["APE_pct"]),
                        100 * abs(d["zero"][m] / target - 1),
                        "APE",
                        atol=1.0e-7,
                    )
            count += 1
            if count % 20 == 0:
                print("spectra", count, flush=True)
    membership(registries)
    need(
        len(roles) == len(registries) == len({r["id"] for r in registries}) == 115,
        "COHORT",
    )
    for kind in ("mzi", "ring"):
        cs = [
            d["best"]["card"]
            for d in cal["runs"].values()
            if d["best"]["card"]["kind"] == kind
        ]
        same(
            cal["priors"][kind]["B1"],
            np.median([[c["ng"], c["slope_per_THz"]] for c in cs], axis=0),
            "MEDIAN",
        )
    network = read(a / "circuits/network.json.gz")
    for g in network["gradients"][::3]:
        c = g["card"]
        need(
            c
            == read(a / "arrays/preflight" / (c["origin"] + ".json.gz"))["tracks"]["B"][
                "runs"
            ]["B1"]["best"]["card"],
            "LEAF_BINDING",
        )
    return dict(
        spectra=count, registry=len(registries), max_complex_error=verify(network)
    )
