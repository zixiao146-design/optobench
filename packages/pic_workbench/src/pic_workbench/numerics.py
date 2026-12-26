"""Bounded calculations for one physical response. No policy or evidence promotion here."""

from copy import deepcopy
from functools import lru_cache
from time import monotonic
from datetime import datetime, timezone
import numpy as np
from pic_models.r3.check_circuit import ref
from pic_models.r3.io import digest, need
from .project import NC, METRICS, PORTS, binding, cards, check, edit, engine, physical
from .storage import units

GRIDS = (257, 513, 1025, 2049)


def grids(p):
    n = p["wavelength"]["points"]
    return GRIDS if n in GRIDS else (n, *GRIDS)


def verification_cost(p):
    x = grids(p)
    return units(1, 2 * len(x), 0, 2 * sum(x))


PARAMS = ("length_um", "ng", "slope_per_THz", "phase_rad", "a", "t")
SCALES = {
    "trim": (1.0, "rad"),
    "ng": (0.01, "1"),
    "slope_per_THz": (0.001, "1/THz"),
    "phase_rad": (0.01, "rad"),
    "a": (0.01, "field"),
    "t": (0.01, "field"),
}


def axis(p):
    w = p["wavelength"]
    x = np.linspace(w["start_nm"], w["stop_nm"], w["points"])
    need(np.all(np.diff(x) > 0), "GRID_PRECISION")
    return x


def port(p):
    ports = PORTS[p["template"]]
    return ports.index(p["output"]), ports.index(p["input"])


def select(p, m):
    r, c = port(p)
    return m[:, r, c]


def trim(p):
    return float(p["control"]["value"])


def power(h):
    return np.abs(h) ** 2


def judge(p, y):
    q = p["requirements"]
    out = {}
    for k, func, sign in [("minimum", np.argmin, 1), ("maximum", np.argmax, -1)]:
        idx = int(func(y))
        z = float(y[idx])
        margin = (z - q[k]) * sign
        out[k] = dict(
            value=z,
            limit=q[k],
            margin=margin,
            index=idx,
            status="MET" if margin >= 0 else "NOT_MET",
            reason="sampled " + p["output"] + " normalized power",
        )
    active = min(out, key=lambda k: out[k]["margin"])
    margin = out[active]["margin"]
    return dict(
        out, active=active, margin=margin, status="MET" if margin >= 0 else "NOT_MET"
    )


def grid(p, n):
    return edit(p, "points", n, "count")


def response_doc(p, m, meta):
    h = select(p, m)
    return dict(
        response=digest(physical(p)),
        physical=physical(p),
        nm=axis(p).tolist(),
        real=h.real.tolist(),
        imag=h.imag.tolist(),
        power=power(h).tolist(),
        meta=meta,
    )


def comparison(m, r):
    need(
        m.shape == r.shape and np.isfinite(r).all() and np.isfinite(m).all(),
        "REFERENCE_SHAPE",
    )
    items = {}
    for key, a, b in (
        ("complex", m, r),
        ("real", m.real, r.real),
        ("imag", m.imag, r.imag),
        ("power", power(m), power(r)),
    ):
        err = np.abs(a - b)
        items[key] = dict(
            max_abs=float(err.max()),
            max_ratio=float(np.max(err / (1e-12 + 1e-10 * np.abs(b)))),
        )
    if not all(v["max_ratio"] <= 1 for v in items.values()):
        raise ArithmeticError("REFERENCE_MISMATCH " + str(items))
    return items


@lru_cache
def differentiated(kind, r, c, metric):
    import jax
    import jax.numpy as j
    from pic_models.r3 import network

    run = network.operators(kind)[0]

    def scalar(z, u, x):
        h = run(x, z, u)[:, r, c]
        y = j.real(h * j.conj(h))
        return {"minimum": j.min, "maximum": j.max, "mean": j.mean}[metric](y), y

    return jax.jit(jax.value_and_grad(scalar, argnums=(0, 1), has_aux=True))


class EvaluationSession:
    """Process-local compiled function reuse. Single writer, no shared mutable response arrays."""

    def __init__(self):
        self.ready = False

    def setup(self, st, p):
        if not self.ready:
            start = monotonic()
            from pic_models.r3 import network

            self.net = network
            self.ready = True
            st.cost["jax_init_s"] += monotonic() - start
        before = self.net.assemble.cache_info().misses
        self.net.assemble(p["template"])
        st.cost["structures"] += self.net.assemble.cache_info().misses - before

    def compute(self, st, p, metric=None):
        x = axis(p)
        kind = p["template"]

        def call():
            self.setup(st, p)
            fn = (
                differentiated(kind, *port(p), metric)
                if metric
                else self.net.operators(kind)[0]
            )
            before = fn._cache_size()
            if metric:
                wl, z, _ = self.net.prepare(kind, cards(p), x)
                (v, y), (g, u) = fn(z, trim(p), wl)
                ans = float(v), np.asarray(y), np.asarray(g), float(u)
                if not all(np.isfinite(a).all() for a in ans):
                    raise ArithmeticError("NONFINITE_GRADIENT")
            else:
                ans = self.net.evaluate(kind, cards(p), x, trim(p))
            st.cost["jit_builds" if fn._cache_size() > before else "jit_reuses"] += 1
            return ans

        return st.measure("ad" if metric else "sax", len(x), call)


def reference(st, p):
    x = axis(p)
    return st.measure("ref", len(x), lambda: ref(p["template"], cards(p), x, trim(p)))


def report(st, rev, kind, **fields):
    p = st.project(rev)
    r = dict(
        run=st.run,
        recorded=datetime.now(timezone.utc).isoformat(),
        revision=rev,
        binding=binding(p),
        engine=engine(),
        kind=kind,
        **fields,
    )
    key = st.save(r)
    st.s["reports"].setdefault(rev, {})[kind] = key
    return key


def previous(st, rev, kind):
    key = st.s["reports"].get(rev, {}).get(kind)
    if key:
        r = st.read(key)
        need(r["revision"] == rev, "REPORT_REVISION")
        if r["binding"] == binding(st.project(rev)):
            return r
    return None


def response(st, p, fresh=False, charge=False):
    key = digest(physical(p))
    cache = st.s["cache"]
    if key in cache and not fresh:
        data = st.read(cache[key])
        need(
            data["response"] == key and digest(data["physical"]) == key,
            "CACHE_IDENTITY",
        )
        st.cost["hits"] += 1
        return cache[key], data, "DISK_HIT"
    if charge:
        st.action(units(1, 1, 0, p["wavelength"]["points"]))
    st.cost["misses"] += 1
    m, meta = st.session.compute(st, p)
    data = response_doc(p, m, meta)
    h = st.save(data)
    mode = "BYPASS" if fresh else "KEY_CHANGED" if cache else "COLD"
    cache[key] = h
    return h, data, mode


def evaluate(st, rev, only="requirements", fresh=False, charge=True):
    need(only in ("requirements", "response") and type(fresh) is bool, "CAPABILITY")
    p = st.project(rev)
    h, d, mode = response(st, p, fresh, charge)
    q = judge(p, d["power"]) if only == "requirements" else NC
    key = report(st, rev, only, spectrum=h, requirements=q)
    return dict(
        response=h,
        report=key,
        cache=mode,
        numerical_status="OK",
        evidence_basis="MODEL",
        requirements=q,
        derived="RECOMPUTED" if q != NC else NC,
        sensitivity=NC,
        verification=NC,
    )


def verify(st, rev, charge=True):
    p = st.project(rev)
    if charge:
        st.action(verification_cost(p))
    rows = []
    for n in grids(p):
        g = grid(p, n)
        m, meta = st.session.compute(st, g)
        checks = comparison(m, reference(st, g))
        h = st.save(response_doc(g, m, meta))
        st.s["cache"][digest(physical(g))] = h
        q = judge(g, power(select(g, m)))
        if n in GRIDS[1:]:
            prev = rows[-1]["requirements"]
            need(
                q["minimum"]["value"] <= prev["minimum"]["value"] + 1e-13
                and q["maximum"]["value"] >= prev["maximum"]["value"] - 1e-13,
                "NESTED",
            )
        rows.append(dict(n=n, requirements=q, comparison=checks, spectrum=h))
    change = max(
        abs(rows[-1]["requirements"][k]["value"] - rows[-2]["requirements"][k]["value"])
        for k in METRICS[:2]
    )
    # Include the original user grid, even when not nested in the verification grids.
    q = {}
    for k in METRICS[:2]:
        row = min(rows, key=lambda row: row["requirements"][k]["margin"])
        q[k] = dict(row["requirements"][k], points=row["n"])
    active = min(q, key=lambda k: q[k]["margin"])
    margin = q[active]["margin"]
    q.update(active=active, margin=margin, status="MET" if margin >= 0 else "NOT_MET")
    converged = change <= 1e-6
    grade = q["status"] if converged else "UNRESOLVED"
    v = dict(
        verdict=grade,
        change=change,
        atol=1e-12,
        rtol=1e-10,
        grid_tol=1e-6,
        scope="FINITE_GRID_ONLY",
        checks=rows,
        requirements=q,
        max_ratio=max(
            z["max_ratio"] for row in rows for z in row["comparison"].values()
        ),
    )
    key = report(st, rev, "verify", **v)
    return dict(
        verification=key,
        numerical_status="OK" if converged else "UNRESOLVED",
        evidence_basis="MODEL_NUMPY_CROSSCHECK",
        requirements=q,
        grids=grids(p),
        verdict=grade,
        scope="FINITE_GRID_ONLY",
        max_ratio=v["max_ratio"],
        change=change,
    )


def sweep(st, count=17, optimize=False, charge=True):
    need(type(count) is int and 3 <= count <= 65, "SWEEP_SIZE")
    if charge:
        st.action()
    p = st.p
    ctrl = p["control"]
    lo, hi = ctrl["bounds"]
    trace = []
    seen = {}

    def sample(u):
        u = float(u)
        if u in seen:
            return -seen[u]
        a = edit(p, ctrl["id"], u, "rad")
        h, data, mode = response(st, a)
        q = judge(a, data["power"])
        trace.append(dict(value=u, requirements=q, spectrum=h, mode=mode))
        seen[u] = q["margin"]
        return -q["margin"]

    points = np.linspace(lo, hi, count)
    for u in points:
        sample(u)
    best = int(np.argmax([v["requirements"]["margin"] for v in trace]))
    status = NC
    if optimize:
        from scipy.optimize import minimize_scalar

        sample(ctrl["value"])
        fit = minimize_scalar(
            sample,
            bounds=(points[max(0, best - 1)], points[min(count - 1, best + 1)]),
            method="bounded",
            options=dict(maxiter=40, xatol=1e-9),
        )
        status = "CONVERGED" if fit.success else "ITERATION_LIMIT"
    chosen = max(trace, key=lambda v: v["requirements"]["margin"])
    rev = st.s["head"]
    kind = "optimize" if optimize else "sweep"
    if optimize:
        rev = st.node(edit(p, ctrl["id"], chosen["value"], "rad"), kind)
    key = report(
        st, rev, kind, variable=ctrl, trace=trace, selected=chosen, solver=status
    )
    return dict(
        study=key,
        solver=status,
        trials=len(trace),
        selected=chosen["value"],
        unit="rad",
        evidence_basis="MODEL",
        numerical_status="OK" if status != "ITERATION_LIMIT" else "UNRESOLVED",
        requirements=chosen["requirements"] if optimize else NC,
        best_sample=chosen["requirements"]["margin"],
    )


def local(st, p, metric):
    need(metric in METRICS, "METRIC")
    value, y, g, u = st.session.compute(st, p, metric)
    coeff = {p["control"]["id"]: u}
    for i, row in zip(p["instances"], g, strict=True):
        for j, k in enumerate(PARAMS):
            if k != "length_um" and (k != "t" or cards_for(i)["kind"] == "ring"):
                coeff[i["id"] + "." + k] = float(row[j])
    gap = None
    if metric != "mean":
        gap = float(np.sort(np.abs(y - value))[1])
    return dict(
        metric=metric,
        value=value,
        coeff=coeff,
        active_gap=gap,
        unstable=gap is not None and gap <= 1e-10,
    )


def cards_for(i):
    from .project import model

    return model(i)["card"]


def perturb(p, name, step):
    if name == p["control"]["id"]:
        return edit(p, name, trim(p) + step, "rad")
    ident, field = name.split(".")
    q = deepcopy(p)
    i = next(x for x in q["instances"] if x["id"] == ident)
    d = deepcopy(cards_for(i))
    d[field] += step
    i["model"] = dict(version="pic-models/3", card=d)
    return check(q)


def sensitivity(st, metric, parameters):
    p = st.p
    names = (
        parameters
        if parameters is not None
        else [p["control"]["id"], p["instances"][-1]["id"] + ".ng"]
    )
    need(
        isinstance(names, list)
        and 1 <= len(names) <= 6
        and len(set(names)) == len(names),
        "PARAMETERS",
    )
    allowed = {p["control"]["id"]} | {
        i["id"] + "." + k
        for i in p["instances"]
        for k in SCALES
        if k != "trim" and (k != "t" or cards_for(i)["kind"] == "ring")
    }
    need(set(names) <= allowed and metric in METRICS, "UNSUPPORTED_DERIVATIVE")
    probes = {}
    for name in names:
        scale, unit = SCALES[name.split(".")[1]]
        if name == p["control"]["id"]:
            scale = p["control"]["scale"]
        probes[name] = [
            (h, [perturb(p, name, h * s) for s in (-1, 1)])
            for h in (1e-4 * scale, 5e-5 * scale)
        ]
    nf = 1 + 4 * len(names)
    st.action(units(1, nf, 1, nf * p["wavelength"]["points"]))
    result = local(st, p, metric)
    rows = []
    for name, steps in probes.items():
        ad = result["coeff"][name]
        tests = []
        scale, unit = SCALES[name.split(".")[1]]
        if name == p["control"]["id"]:
            scale = p["control"]["scale"]
        for h, sides in steps:
            ys = [power(select(a, reference(st, a))) for a in sides]
            f = {"minimum": np.min, "maximum": np.max, "mean": np.mean}[metric]
            fd = float((f(ys[1]) - f(ys[0])) / (2 * h))
            switched = False
            if metric != "mean":
                which = np.argmin if metric == "minimum" else np.argmax
                switched = bool(which(ys[0]) != which(ys[1]))
            tests.append(
                dict(
                    h=h,
                    fd=fd,
                    error=abs(fd - ad),
                    switched=switched,
                    passed=not switched and abs(fd - ad) <= 1e-7 + 1e-5 * abs(fd),
                )
            )
        rows.append(
            dict(
                parameter=name,
                ad=ad,
                unit="normalized/" + unit,
                scale=scale,
                scaled=ad * scale,
                near_zero=abs(ad) < 1e-7,
                checks=tests,
                stable=not result["unstable"] and all(t["passed"] for t in tests),
            )
        )
    key = report(
        st,
        st.s["head"],
        "sensitivity",
        local=result,
        checks=rows,
        ports=port(p),
        control=p["control"],
    )
    return dict(
        sensitivity=key,
        metric=metric,
        metric_value=result["value"],
        rows=rows,
        evidence_basis="LOCAL_ONLY",
        numerical_status="OK" if all(t["stable"] for t in rows) else "UNSTABLE",
    )
