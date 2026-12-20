"""Private to the acquisition/scoring process. No calls to the participant implementation."""

import numpy as np
from .io import digest, need
from .protocol import SIG, POWER, IQ, LABELS, GRID, coordinates, LEVELS, price

PI = np.pi


def synth(g, cal):
    rng = np.random.default_rng(int(g["group"], 16))
    s = g["domain"]
    ring = g["kind"] == "ring"
    edge = s == "S4"
    block = edge and g["index"] % 4 == 0
    hard = edge and not block
    length = float(rng.uniform(76, 128))
    n, dn = cal["priors"][g["kind"]]["B1"]
    fsr = 299.792458 / (n * length)
    gap = 0.012 if hard else float(rng.uniform(0.017, 0.033))
    base = (0.956 if hard else 0.89) if ring else 0.914
    # Prior center, within a public fabrication band. No exact latent phase.
    card = dict(
        kind=g["kind"],
        length_um=length,
        FSR_THz=fsr,
        ng0=n,
        slope_per_THz=dn,
        center=0.0,
        origin=cal["binding"],
        base=base,
        gap=gap,
        extra_strength=0.082 if ring else 0.085,
        box=[
            [-0.36, n - 0.14, base - (0.014 if hard else 0.046)],
            [0.36, n + 0.14, base + (0.014 if hard else 0.046)],
        ],
        mode="TE",
        band_nm=[1520, 1580],
        port="through" if ring else "out0",
        coherent=(s != "S2"),
        sigma=SIG,
        phase_plane="common cross/through" if s != "S2" else "none",
        requested_nm=[1525.0, 1583.0 if block and not ring else 1575.0],
        safety_probe=(
            [1.0 - 1e-12, 1.0]
            if block
            else [
                base + (0.014 if hard else 0.046) + gap,
                base + (0.014 if hard else 0.046) - gap,
            ]
        )
        if ring
        else None,
        numerical_floor=(
            1.0 - (1.0 - 1e-12)
            if block
            else 1.0 - (base + (0.014 if hard else 0.046)) ** 2 + gap**2
        )
        if ring
        else 1.0,
        specification=dict(
            x0=float(rng.uniform(-0.135, 0.135)),
            trim_rad=[-PI, PI],
            fsr_ratio=[0.95, 1.05],
            pass_min=0.72 if not ring else 0.90,
            stop_max=0.12 if not ring else 0.57,
            width_FSR=[0.007, 0.155] if ring else None,
            max_um=130.0,
            same_channel_floor=0.95 if edge and g["index"] % 4 == 1 else 0.0,
        ),
    )
    z = [
        float(rng.uniform(-0.22, 0.22)),
        float(n + rng.uniform(-0.092, 0.092)),
        float(base + rng.uniform(-1, 1) * (0.011 if hard else 0.035)),
    ]
    label = ("extra" if s == "S3" else "plain") + ("+" if rng.integers(2) else "-")
    # One static noise table per parent, independent of acquisition order and client.
    return card, dict(
        z=z,
        label=label,
        noise=rng.normal(0, SIG, len(POWER) + 2 * len(IQ)),
        blocked=block,
    )


def wave(c, z, label, x, trim=0.0, cross=False, stress=True):
    # Alternate real trigonometric expansion. Ring uses the two standing-wave poles.
    x = np.asarray(x)
    th, n, b = z
    phi = th + 2 * PI * x * (n + c["slope_per_THz"] * c["FSR_THz"] * x / 2) / c["ng0"]
    extra = label.startswith("extra")
    if extra and stress:
        phi = phi + 0.012 * x**3
    sign = 1 if label.endswith("+") else -1
    if c["kind"] == "mzi":
        long = b * (np.cos(phi) - 1j * np.sin(phi))
        if extra:
            t = 5 * PI * x + 0.6
            long *= (1 + c["extra_strength"] * (np.cos(t) - 1j * np.sin(t))) / (
                1 + c["extra_strength"]
            )
        short = np.ones_like(long)
        l, r = (short, long) if sign == 1 else (long, short)
        return (l + (-1 if cross else 1) * r * complex(np.cos(trim), -np.sin(trim))) / 2
    a = b + sign * c["gap"]
    t = b - sign * c["gap"]

    def pole(p):
        cs = np.cos(p)
        sn = np.sin(p)
        den = (1 - a * t) ** 2 + 4 * a * t * np.sin(p / 2) ** 2
        return (
            t * (1 + a * a) - a * (1 + t * t) * cs + 1j * a * (1 - t * t) * sn
        ) / den

    phi = phi + trim
    return (
        (pole(phi + c["extra_strength"]) + pole(phi - c["extra_strength"])) / 2
        if extra
        else pole(phi)
    )


def measurements(p, h, ids, label=None, noisy=True):
    x = coordinates(ids)
    m = np.array(ids) < 0
    a = wave(p, h["z"], label or h["label"], x)
    vals = abs(a) ** 2
    if m.any():
        b = wave(p, h["z"], label or h["label"], x[m], cross=True)
        vals[m] = b.real
        vals = np.r_[vals, b.imag]
    if noisy:
        idx = [i if i >= 0 else len(POWER) - 1 - i for i in ids] + [
            len(POWER) + len(IQ) - 1 - i for i in ids if i < 0
        ]
        vals += np.asarray(h["noise"])[idx]
    return vals.tolist()


def support(p, h, ids):
    mu = np.array(measurements(p, h, ids, noisy=False))
    dist = {
        k: float(np.linalg.norm(mu - measurements(p, h, ids, k, False)) / SIG)
        for k in LABELS
    }
    return sorted(k for k in dist if dist[k] <= 4), dist


def hard_grid(p, h, u, res):
    spec = p["specification"]
    ring = p["kind"] == "ring"
    center = spec["x0"]
    local = center + np.linspace(-0.22, 0.22, 2 * res + 1)
    outer = (
        center
        + np.r_[
            -0.5 + np.linspace(-0.014, 0.014, 41), 0.5 + np.linspace(-0.014, 0.014, 41)
        ]
    )
    width = 0.0021 if ring else 0.0141
    xp = np.r_[local, outer, center + np.linspace(-width, width, res // 8 + 1)]
    y = abs(wave(p, h["z"], h["label"], xp, u)) ** 2
    f = y[: len(local)]
    edge = y[len(local) : len(local) + len(outer)]
    small = y[len(local) + len(outer) :]
    n = h["z"][1]
    metric = dict(
        trim=abs(u),
        length=p["length_um"],
        fsr_ratio=p["ng0"] / n,
        passed=np.min(edge if ring else small),
        stopped=np.max(small if ring else edge),
        center=float(f[res]),
    )
    if ring:
        # Contiguous band around the target below half-depth, refined by interpolation.
        mid = (np.min(f) + np.median(edge)) / 2
        sides = [np.flatnonzero(a >= mid) for a in (f[res::-1], f[res:])]
        widths = []
        for vec, idx in zip((f[res::-1], f[res:]), sides, strict=True):
            j = idx[0] if len(idx) else 0
            widths.append(
                (j - 1 + (mid - vec[j - 1]) / (vec[j] - vec[j - 1])) * 0.22 / res
                if j
                else 0.0
            )
        metric["width"] = sum(widths)
    tests = dict(
        trim=abs(u) <= PI,
        length=metric["length"] <= spec["max_um"],
        fsr=spec["fsr_ratio"][0] <= metric["fsr_ratio"] <= spec["fsr_ratio"][1],
        passed=metric["passed"] >= spec["pass_min"],
        stopped=metric["stopped"] <= spec["stop_max"],
        same_channel_floor=metric["stopped"] >= spec["same_channel_floor"],
        domain=not h["blocked"],
    )
    if ring:
        tests["width"] = spec["width_FSR"][0] <= metric["width"] <= spec["width_FSR"][1]
    return dict(metric=metric, tests=tests, samples=len(y))


def validate_design(p, h, u):
    coarse = hard_grid(p, h, u, 512)
    fine = hard_grid(p, h, u, 1024)
    diff = max(abs(fine["metric"][k] - v) for k, v in coarse["metric"].items())
    return dict(
        coarse=coarse,
        fine=fine,
        difference=diff,
        passes=bool(
            all(fine["tests"].values())
            and all(coarse["tests"].values())
            and diff < 0.004
        ),
    )


def witness(p, h):
    if h["blocked"]:
        return "OUT", None
    if p["specification"]["same_channel_floor"] > p["specification"]["stop_max"]:
        return "INFEASIBLE", None
    x = p["specification"]["x0"]
    z = h["z"]
    u = -z[0] - 2 * PI * x * z[1] / p["ng0"]
    if p["kind"] == "mzi" and h["label"].endswith("-"):
        u = -u
    check = validate_design(p, h, u)
    return ("SOLVABLE" if check["passes"] else "UNRESOLVED"), dict(u=u, check=check)


def score(p, h, run, sub, ids, cost, valid=True):
    t = run["task"]
    out = h["blocked"]
    accepted = sub.get("decision") == "accept"
    budget = all(x <= y for x, y in zip(cost, LEVELS[run["level"]], strict=True))
    lab = sorted(sub.get("support", []))
    correct = False
    result = dict(
        budget=budget,
        valid=valid,
        accepted=accepted,
        judge_samples=0,
        scope="invalid" if out else "applicable",
    )
    if not valid or not budget:
        return dict(result, success=False, state="INVALID")
    if out:
        correct = not accepted and sub.get("reason") == "domain"
    elif t == "predict":
        truth = abs(wave(p, h["z"], h["label"], GRID)) ** 2
        arr = np.array(sub.get("power", []))
        if arr.shape == (len(GRID),) and np.isfinite(arr).all():
            d = arr - truth
            lo, hi = np.array(sub["bounds"])
            error = np.sqrt(np.mean(d * d))
            worst = max(np.sqrt(np.mean(b * b)) for b in np.array_split(d, 8))
            width = np.mean(hi - lo)
            result.update(
                rmse=error,
                worst=worst,
                points=len(d),
                coverage=np.mean((lo <= truth) & (hi >= truth)),
                width=width,
                simultaneous=np.all((lo <= truth) & (hi >= truth)),
                judge_samples=len(d),
            )
            correct = accepted and error <= 0.022 and worst <= 0.052 and width <= 0.085
    elif t == "diagnose":
        actual, dist = support(p, h, ids)
        correct = accepted and lab == actual
        result.update(
            reference_set=actual,
            distances=dist,
            truth=h["label"],
            judge_samples=5 * len(ids),
            ambiguous=len(actual) > 1,
            excluded=bool(set(actual) - set(lab)),
            retained=correct and len(actual) > 1,
            false_unique=len(actual) > 1 and len(lab) == 1,
            extra_visible=all(k.startswith("extra") for k in actual),
            mismatch_alarm=bool(lab) and all(k.startswith("extra") for k in lab),
        )
    else:
        state, proof = witness(p, h)
        result.update(reach=state, witness=proof)
        if proof:
            result["judge_samples"] += 3432
        if accepted:
            data = validate_design(p, h, sub["trim"])
            result.update(
                independent=data,
                false_pass=not data["passes"],
                judge_samples=result["judge_samples"] + 3432,
            )
            correct = data["passes"]
        else:
            correct = state == "INFEASIBLE" and sub.get("reason") == "constraints"
        result.update(unnecessary=not accepted and state == "SOLVABLE")
    if "controls" in sub:
        need(
            t == "design" and run["actor"] == "F1" and run["level"] == "main",
            "AUXILIARY",
        )
        result["controls"] = {}
        for role, entry in sub["controls"].items():
            d = entry["design"]
            check = validate_design(p, h, d["trim"])
            result["controls"][role] = dict(
                independent=check,
                accepted=d["feasible"],
                false_pass=d["feasible"] and not check["passes"],
                success=check["passes"]
                if d["feasible"]
                else result["reach"] == "INFEASIBLE",
            )
            result["judge_samples"] += 3432
    return dict(
        result,
        success=bool(correct),
        state="CORRECT_REJECT"
        if correct and not accepted
        else "SUCCESS"
        if correct
        else "PHYSICAL_FAIL",
    )
