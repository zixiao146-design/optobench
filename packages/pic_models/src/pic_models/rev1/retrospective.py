"""Five methods, identical 256 indices. Only the host reconstructs the scoring complement."""

from pathlib import Path
import time
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import least_squares
from . import A, OLD
from ..r3.io import need, sha, digest, read, save, table
from ..r3.records import raw_check, same, match
from ..r3.model import make, observe, guard, K, freq, NOM, SLOPE

METHODS = ("I-linear", "I-PCHIP", "P-nominal", "P-transfer", "P-local")
LIMIT = 1485
MAX = 55


def fit(row, x, y, ng, slope, binding, free):
    ring = row["kind"] == "ring"
    L = row["design_um"]
    q = freq(x)
    u = (x - 1545) / 25
    coef = np.polyfit(u, y, 2)[::-1]
    flat = y - np.polyval(coef[::-1], u)
    phi = K * L * q * (ng + q * slope * 0.5)
    theta = np.angle(
        np.sum(np.exp(-1j * phi) * (flat if not ring else np.maximum(-flat, 0) ** 2))
    )
    coef[0] += 0.3 if ring else 5
    bounds = (
        [-np.pi, 0.56, 0.80, -55, -30, -40, 3.8, -0.012],
        [np.pi, 0.9998, 0.999, 25, 30, 40, 4.55, 0.012],
    )
    select = [0, 1] + ([2] if ring else []) + [3, 4, 5] + ([6, 7] if free else [])
    defaults = np.array([0.0, 0.973 if ring else 0.90, 0.941, *coef, ng, slope])

    def transform(vec):
        z = defaults.copy()
        z[select] = vec
        return make(
            row["kind"],
            L,
            z[6],
            theta + z[0],
            z[1],
            z[2] if ring else 1,
            z[7],
            row["id"],
            binding,
        ), z[3:6]

    count = 0

    def fun(vec):
        nonlocal count
        need(count < LIMIT, "BUDGET")
        count += 1
        d, base = transform(vec)
        return observe(d, x, base) - y

    lo, hi = (np.array(t)[select] for t in bounds)
    candidates = []
    for delta in [0.0, 0.08, -0.08] if ring else [0.0, 0.35]:
        defaults[0] = delta
        start = count
        res = least_squares(
            fun,
            np.clip(defaults[select], lo + 1.0e-6, hi - 1.0e-6),
            bounds=(lo, hi),
            loss="soft_l1",
            f_scale=0.45,
            x_scale="jac",
            max_nfev=MAX,
            ftol=1e-7,
        )
        card, bg = transform(res.x)
        candidates.append(
            dict(
                cost=res.cost,
                card=card,
                base=bg,
                status=res.status,
                nfev=res.nfev,
                njev=res.njev,
                forward=count - start,
                start=delta,
            )
        )
    best = min(candidates, key=lambda v: v["cost"])
    guard(best["card"], x)
    return dict(
        best=best,
        starts=candidates,
        forward=count,
        gradients=sum(c["njev"] for c in candidates),
        dimension=len(select),
    )


def solve(row, m, x, y, q, transfer):
    # All arguments here are public at the 256-point budget. No dense trace.
    if m.startswith("I-"):
        if m == "I-linear":
            pred = np.interp(q, x, y)
        else:
            pred = PchipInterpolator(x, y, extrapolate=False)(q)
        return dict(pred=pred, status="INTERPOLATED", fit=None)
    prior = transfer if m == "P-transfer" else [NOM, SLOPE]
    record = fit(row, x, y, *prior, digest(prior), m == "P-local")
    best = record["best"]
    pred = observe(best["card"], q, best["base"])
    return dict(
        pred=pred, status="OK" if best["status"] > 0 else "ITERATION_LIMIT", fit=record
    )


def cases(split):
    fold = "preflight" if split == "dev" else "holdout"
    roles = read(OLD / "catalog/roles.json")
    rows = {r["id"]: r for r in roles}
    registry = read(OLD / "real" / fold / "registry.json")
    for reg in registry:
        if reg["role"] != split or reg["state"] != "SPECTRUM":
            continue
        r = rows[reg["id"]]
        d = read(OLD / "arrays" / fold / (r["id"] + ".json.gz"))
        x, y, mask = raw_check(r, OLD / "data", d)
        ix = np.flatnonzero((x >= 1522) & (x <= 1568))
        paid = ix[np.linspace(0, len(ix) - 1, 256, dtype=int)]
        known = paid[mask[paid]]
        test = np.setdiff1d(ix[mask[ix]], paid)
        need(
            np.array_equal(d["tracks"]["B"]["train"], paid)
            and np.array_equal(test, d["tracks"]["B"]["test"]),
            "B_INDICES",
        )
        yield r, reg, x, y, paid, known, test


def perform(split, dest):
    if split == "holdout":
        check_freeze()
    prior = read(OLD / "real/preflight/calibration.json")["priors"]
    for row, reg, x, y, paid, known, test in cases(split):
        X = x[known]
        Y = y[known]
        q = x[test]
        inside = (q >= X[0]) & (q <= X[-1])
        for method in METHODS:
            file = dest / "traces" / (row["id"] + "-" + method + ".gz")
            if file.exists():
                continue
            tic = time.perf_counter()
            good = inside if method.startswith("I-") else np.ones(len(q), bool)
            try:
                rec = solve(
                    row,
                    method,
                    X,
                    Y,
                    q[good],
                    prior[row["kind"]]["B1"] if method == "P-transfer" else None,
                )
                if not np.isfinite(rec["pred"]).all():
                    raise ValueError("NONFINITE")
            except (
                ValueError,
                RuntimeError,
                FloatingPointError,
                np.linalg.LinAlgError,
            ) as exc:
                rec = dict(pred=[], fit=None, status="FAILED", error=str(exc))
                good[:] = False
            save(
                file,
                dict(
                    id=row["id"],
                    kind=row["kind"],
                    method=method,
                    seconds=time.perf_counter() - tic,
                    paid=paid,
                    known=known,
                    test=test,
                    score=test[good],
                    observations=digest([X, Y]),
                    **rec,
                ),
                True,
            )
    return verify(split, dest, dest)


def check_freeze():
    need(sha(Path(__file__)) == read(A / "inputs.json")["retrospective"], "BINDING")


def recompute(r, x, y, q, v, priors):
    from ..r3.check_circuit import ref

    m = v["method"]
    if m == "I-linear":
        j = np.clip(np.searchsorted(x, q), 1, len(x) - 1)
        w = (q - x[j - 1]) / (x[j] - x[j - 1])
        return (1 - w) * y[j - 1] + w * y[j]
    if m == "I-PCHIP":
        # Independently implement Hermite interpolation including one-sided endpoints.
        h = np.diff(x)
        d = np.diff(y) / h
        t = np.zeros(len(x))
        keep = d[1:] * d[:-1] > 0
        a = 2 * h[1:] + h[:-1]
        b = 2 * h[:-1] + h[1:]
        t[1:-1][keep] = (a + b)[keep] / (a[keep] / d[:-1][keep] + b[keep] / d[1:][keep])
        for i, j, k in [(0, 0, 1), (-1, -1, -2)]:
            slope = ((2 * h[j] + h[k]) * d[j] - h[j] * d[k]) / (h[j] + h[k])
            t[i] = np.sign(d[j]) * min(max(slope * np.sign(d[j]), 0), 3 * abs(d[j]))
        j = np.clip(np.searchsorted(x, q) - 1, 0, len(h) - 1)
        u = (q - x[j]) / h[j]
        return (
            y[j]
            + u * u * (3 - 2 * u) * (y[j + 1] - y[j])
            + h[j] * (u * (1 - u) ** 2 * t[j] + u * u * (u - 1) * t[j + 1])
        )
    f = v["fit"]
    best = f["best"]
    need(
        best == min(f["starts"], key=lambda w: w["cost"])
        and f["forward"] == sum(z["forward"] for z in f["starts"]) <= LIMIT,
        "FIT",
    )
    need(f["gradients"] == sum(z["njev"] for z in f["starts"]), "NJE")

    def predict(c, b, x):
        df = (1 / x - 1 / 1550.0) * (299792458 / 1000.0)
        out = ref(c["kind"], [c], x, frequency=df)[:, 2 if c["kind"] == "mzi" else 1, 0]
        return 20 * np.log10(
            np.maximum(abs(out), 1e-6)
        ) + np.polynomial.polynomial.polyval((x - 1545) / 25, b)

    for z in f["starts"]:
        c = z["card"]
        need(
            c["origin"] == r["id"]
            and c["length_um"] == r["design_um"]
            and z["forward"] == z["nfev"] + z["njev"] * f["dimension"]
            and z["nfev"] <= MAX,
            "EVAL",
        )
        if m != "P-local":
            same(
                [c["ng"], c["slope_per_THz"]],
                priors["B1" if m == "P-transfer" else "A0"],
                "SHARING",
            )
        loss = np.sum(
            0.45**2 * (np.hypot(1, (predict(c, z["base"], x) - y) / 0.45) - 1)
        )
        same(z["cost"], loss, "LOSS", atol=1e-6)
    need((best["status"] > 0) == (v["status"] == "OK"), "CONVERGENCE")
    return predict(best["card"], best["base"], q)


def verify(split, base, out):
    out.mkdir(exist_ok=True, parents=True)
    prior = read(OLD / "real/preflight/calibration.json")["priors"]
    rows = []
    deltas = []
    for r, reg, x, y, paid, known, test in cases(split):
        k = r["id"]
        X = x[known]
        Y = y[known]
        inside = (x[test] >= X[0]) & (x[test] <= X[-1])
        score = {}
        for m in METHODS:
            v = read(base / "traces" / (k + "-" + m + ".gz"))
            need(
                v["id"] == k
                and v["method"] == m
                and v["observations"] == digest([X, Y])
                and np.array_equal(v["test"], test)
                and np.array_equal(v["paid"], paid)
                and np.array_equal(v["known"], known),
                "DISCLOSURE",
            )
            ix = test[inside] if m.startswith("I-") else test
            if v["status"] == "FAILED":
                need(v.get("error") and v["pred"] == [], "FAILURE")
                ix = test[:0]
            need(np.array_equal(ix, v["score"]), "EVAL_DOMAIN")
            if len(ix):
                pred = recompute(r, X, Y, x[ix], v, prior[r["kind"]])
                same(v["pred"], pred, "PREDICTION", atol=3e-8)
                err = v["pred"] - y[ix]
                rmse = np.sqrt(np.mean(err**2))
                worst = max(np.sqrt(np.mean(z * z)) for z in np.array_split(err, 8))
                score[m] = rmse
            f = v["fit"] or dict(forward=0, gradients=0)
            rows.append(
                dict(
                    id=k,
                    kind=r["kind"],
                    die=reg["die"],
                    method=m,
                    status=v["status"],
                    paid=len(paid),
                    valid=len(X),
                    test=len(test),
                    exterior=int(sum(~inside)),
                    scored=len(ix),
                    coverage=len(ix) / len(test),
                    rmse=rmse if len(ix) else None,
                    worst=worst if len(ix) else None,
                    states=f["forward"],
                    gradients=f["gradients"],
                    fit_points=f["forward"] * len(X),
                    prediction_points=len(ix),
                    seconds=v["seconds"],
                )
            )
        for j, m in enumerate(METHODS):
            for other in METHODS[:j]:
                deltas.append(
                    dict(
                        id=k,
                        die=reg["die"],
                        kind=r["kind"],
                        left=m,
                        right=other,
                        delta=score[m] - score[other]
                        if m in score and other in score and inside.all()
                        else None,
                    )
                )
    need(len(rows) == (42 if split == "holdout" else 18) * 5, "N")
    table(out / "devices.csv", rows)
    table(out / "paired.csv", deltas)
    summary = []
    for key in ["mzi", "ring"] + sorted(
        {r["die"] for r in rows if r["die"] is not None}, key=str
    ):
        for m in METHODS:
            g = [r for r in rows if key in (r["kind"], r["die"]) and r["method"] == m]
            ok = [r for r in g if r["rmse"] is not None]
            mean = lambda k: np.mean([r[k] for r in ok]) if ok else None
            cv = [r["rmse"] for r in ok if r["status"] != "ITERATION_LIMIT"]
            summary.append(
                dict(
                    group=key,
                    method=m,
                    n=len(g),
                    scored=len(ok),
                    failed=len(g) - len(cv),
                    capped=len(ok) - len(cv),
                    rmse=mean("rmse"),
                    worst=mean("worst"),
                    converged_mean=np.mean(cv) if cv else None,
                    seconds=sum(r["seconds"] for r in g),
                    states=sum(r["states"] for r in g),
                    gradients=sum(r["gradients"] for r in g),
                )
            )
    table(out / "summary.csv", summary)
    print(
        split,
        len(rows),
        "failures",
        sum(r["status"] == "FAILED" for r in rows),
        "iteration limit",
        sum(r["status"] == "ITERATION_LIMIT" for r in rows),
    )
