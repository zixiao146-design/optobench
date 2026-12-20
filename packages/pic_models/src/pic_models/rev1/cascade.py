"""Public JSON interface for one ideal phase control. No knowledge of case IDs."""

from pathlib import Path
import numpy as np
import time, math
from ..r3.io import need, read, save, digest, sha
from ..r3.check_circuit import ref
from ..r3.records import match, same
from ..r3.model import guard

SCHEMA = "OB-PIC-3.1/cascade"
GRIDS = (257, 513, 1025, 2049)
TOL = 1e-6
BUDGET = 153


def code():
    r = Path(__file__).resolve().parents[1]
    return digest(
        [
            sha(r / k)
            for k in [
                "rev1/cascade.py",
                "r3/model.py",
                "r3/network.py",
                "r3/check_circuit.py",
            ]
        ]
    )


def axis(s, n):
    return np.linspace(
        s["center_nm"] - s["halfwidth_nm"], s["center_nm"] + s["halfwidth_nm"], n
    )


def gate(q, backend=False):
    try:
        c = q["cards"]
        s = q["spec"]
        need(
            set(q) == {"cards", "spec", "schema", "cards_sha256"}
            and q["schema"] == SCHEMA
            and q["cards_sha256"] == digest(c),
            "CARD_BINDING",
        )
        need(
            set(s)
            == {
                "kind",
                "center_nm",
                "halfwidth_nm",
                "minimum",
                "maximum",
                "input",
                "output",
                "trim_rad",
            },
            "SPEC",
        )
        need(
            s["kind"] in ("double", "hybrid")
            and [d["kind"] for d in c]
            == ["mzi", "mzi" if s["kind"] == "double" else "ring"],
            "TOPOLOGY",
        )
        need(s["input"] in ["in0", "in1"] and s["output"] in ["out0", "out1"], "PORT")
        need(
            len(s["trim_rad"]) == 2
            and -np.pi <= s["trim_rad"][0] < s["trim_rad"][1] <= np.pi,
            "CONTROL",
        )
        need(
            0 < s["halfwidth_nm"] and 1520 <= axis(s, 2)[0] < axis(s, 2)[1] <= 1580,
            "BAND",
        )
        need(0 <= s["minimum"] <= 1 and 0 <= s["maximum"] <= 1, "SPEC")
        for card in c:
            need(
                card["binding"]
                and card["origin"]
                and card["schema"] == "pic-models/3"
                and card["mode"] == "TE"
                and card["lambda_nm"] == 1550
                and card["band_nm"] == [1520, 1580]
                and card["port"] == ("through" if card["kind"] == "ring" else "out0")
                and card["plane"],
                "CARD",
            )
            need(
                1 <= card["length_um"] <= 8000
                and 3 <= card["ng"] <= 5
                and abs(card["slope_per_THz"]) <= 0.1
                and abs(card["phase_rad"]) < 1e5
                and 0 < card["a"] <= 1
                and 0 < card["t"] <= 1,
                "PARAMETER",
            )
            if card["kind"] == "ring":
                need(1 - card["a"] * card["t"] >= 0.001, "POLE")
            if backend:
                guard(card, axis(s, 2))
        if s["minimum"] > s["maximum"]:
            return "INFEASIBLE"
    except (KeyError, ValueError, TypeError, IndexError, ArithmeticError):
        return "DOMAIN"
    return "READY"


def entry(m, s):
    return m[:, 2 + int(s["output"][-1]), int(s["input"][-1])]


def margin(s, lo, hi):
    return min(lo - s["minimum"], s["maximum"] - hi)


def optimize(q):
    t = time.perf_counter()
    trace = []
    runs = []
    state = gate(q, True)
    result = dict(
        input=digest(q),
        implementation=code(),
        gate=state,
        trace=trace,
        runs=runs,
        selected=None,
        gradients=0,
    )
    if state == "READY":
        from scipy.optimize import minimize_scalar
        from ..r3.network import evaluate

        s = q["spec"]
        wl = axis(s, 65)

        def objective(u):
            need(len(trace) < BUDGET, "BUDGET")
            mat, meta = evaluate(s["kind"], q["cards"], wl, u)
            h = entry(mat, s)
            power = abs(h) ** 2
            lo, hi = power.min(), power.max()
            item = dict(
                u=u,
                minimum=lo,
                maximum=hi,
                margin=margin(s, lo, hi),
                real=h.real,
                imag=h.imag,
                backend=meta["backend"],
                ports=meta["ports"],
                cards=meta["cards"],
                elements=meta["count"],
            )
            trace.append(item)
            return -item["margin"]

        grid = np.linspace(*s["trim_rad"], 33)
        losses = [objective(u) for u in grid]
        for j in np.argsort(losses, kind="stable")[:3]:
            bounds = [grid[max(0, j - 1)], grid[min(j + 1, 32)]]
            res = minimize_scalar(
                objective,
                bounds=bounds,
                method="bounded",
                options=dict(maxiter=40, xatol=1e-9),
            )
            runs.append(
                dict(
                    seed=int(j),
                    bounds=bounds,
                    status=int(res.status),
                    nfev=int(res.nfev),
                    u=res.x,
                    loss=res.fun,
                )
            )
        result["selected"] = int(np.argmax([x["margin"] for x in trace]))
    result.update(
        seconds=time.perf_counter() - t, forward=len(trace), samples=len(trace) * 65
    )
    return result


def certify(q, u):
    s = q["spec"]
    need(s["trim_rad"][0] <= u <= s["trim_rad"][1], "TRIM")
    rows = []
    for n in GRIDS:
        wl = axis(s, n)
        z = entry(ref(s["kind"], q["cards"], wl, u), s)
        power = abs(z) ** 2
        l = float(power.min())
        h = float(power.max())
        if rows:
            need(
                l <= rows[-1]["low"] + 1e-13 and h >= rows[-1]["high"] - 1e-13, "NESTED"
            )
        rows.append(
            dict(
                n=n,
                low=l,
                high=h,
                min_nm=wl[np.argmin(power)],
                max_nm=wl[np.argmax(power)],
                lower_margin=l - s["minimum"],
                upper_margin=s["maximum"] - h,
            )
        )
    delta = max(abs(rows[-1][k] - rows[-2][k]) for k in ["low", "high"])
    ok = min(rows[-1][k] for k in ("lower_margin", "upper_margin")) >= 0
    verdict = "NUMERICAL_UNRESOLVED" if delta > TOL else "MEETS" if ok else "UNRESOLVED"
    return dict(
        u=u,
        grids=rows,
        delta=delta,
        verdict=verdict,
        samples=sum(GRIDS),
        scope="SAMPLED_MODEL_ONLY",
    )


def verify(q, c):
    need(c["input"] == digest(q) and c["implementation"] == code(), "BINDING")
    state = gate(q)
    n = c["forward"]
    need(
        state == c["gate"]
        and n == len(c["trace"]) <= BUDGET
        and c["samples"] == n * 65
        and c["gradients"] == 0,
        "COST",
    )
    if state != "READY":
        need(not n and c["selected"] is None and not c["runs"], "NONZERO")
        return dict(verdict=state, samples=0)
    s = q["spec"]
    wl = axis(s, 65)
    need(len(c["runs"]) == 3 and n == 33 + sum(r["nfev"] for r in c["runs"]), "STEPS")
    for i, v in enumerate(c["trace"]):
        need(s["trim_rad"][0] <= v["u"] <= s["trim_rad"][1], "TRIM")
        if i < 33:
            need(v["u"] == np.linspace(*s["trim_rad"], 33)[i], "SEED")
        need(
            v["ports"] == ["in0", "in1", "out0", "out1"]
            and v["cards"] == list(map(digest, q["cards"]))
            and v["backend"] == "filipsson_gunnar"
            and v["elements"] == 1040,
            "SAX_BINDING",
        )
        h = entry(ref(s["kind"], q["cards"], wl, v["u"]), s)
        same(np.array(v["real"]) + 1j * np.array(v["imag"]), h, "FIELD", 1e-12, 1e-10)
        power = abs(h) ** 2
        same(
            [v["minimum"], v["maximum"], v["margin"]],
            [power.min(), power.max(), margin(s, power.min(), power.max())],
            "SPECTRUM",
        )
    start = 33
    for run, j in zip(
        c["runs"],
        np.argsort([-v["margin"] for v in c["trace"][:33]], kind="stable")[:3],
    ):
        segment = c["trace"][start : start + run["nfev"]]
        start += len(segment)
        need(
            run["seed"] == j
            and run["nfev"] <= 40
            and all(run["bounds"][0] <= e["u"] <= run["bounds"][1] for e in segment)
            and any(
                e["u"] == run["u"] and -e["margin"] == run["loss"] for e in segment
            ),
            "SEARCH",
        )
    best = int(np.argmax([x["margin"] for x in c["trace"]]))
    need(best == c["selected"], "BEST")
    return certify(q, c["trace"][best]["u"])


def pipeline(q, out):
    out.mkdir(parents=True, exist_ok=False)
    save(out / "spec.json", q)
    save(out / "candidate.json.gz", optimize(q))
    c = read(out / "candidate.json.gz")
    proof = verify(read(out / "spec.json"), c)
    save(out / "verification.json", proof)
    print(
        q["spec"]["kind"],
        q["spec"]["center_nm"],
        proof["verdict"],
        c["forward"],
        round(c["seconds"], 3),
        flush=True,
    )
    return proof


def replay(d, expected=None):
    q = read(d / "spec.json")
    if expected is not None:
        need(digest(q) == digest(expected), "INPUT")
    proof = verify(q, read(d / "candidate.json.gz"))
    match(read(d / "verification.json"), proof, "VERDICT")
    return proof
