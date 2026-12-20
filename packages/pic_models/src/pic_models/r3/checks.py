"""Field-level rejection tests. None use a changed file hash as the reason for rejection."""

import numpy as np
from .io import read, need
from .protocol import schedule, uid, groups, LABELS
from .model import guard, field, make, twin, power
from .records import check_one, membership, raw_check
from .check_circuit import verify
from ..source import authorize


def probes(a):
    results = {}

    def reject(name, reason, func):
        try:
            func()
        except ValueError as e:
            need(reason in str(e), name + ": " + str(e))
            results[name] = str(e)
        else:
            raise AssertionError(name)

    good = dict(
        phase="CALIBRATED_COMMON_REFERENCE",
        reference="DEEMBEDDED_POWER",
        independence="VERIFIED_DISTINCT_DIE",
        evidence=dict(phase="log:8", reference="plane:9", independence="map:1"),
        chip="chip2",
        device="r1",
        role="HOLDOUT",
        mode="TE",
        port="through",
        reference_plane="connector",
        training_dies=["chip1"],
    )
    for claim, k in [
        ("complex_field", "phase"),
        ("deembedded_power", "reference"),
        ("chip_test", "independence"),
    ]:
        authorize(good, claim)
        for key in [
            k,
            "chip" if k == "independence" else "reference_plane",
            "device",
            "evidence",
        ]:
            for v in (
                (None, "", "unknown", "?", "invalid-enum")
                if key == k
                else (None, "", "unknown")
            ):
                reject(
                    f"{claim}.{key}.{v!r}",
                    "NO_",
                    lambda: authorize(dict(good, **{key: v}), claim),
                )
    reject("die-leak", "NO_", lambda: authorize(dict(good, chip="chip1"), "chip_test"))
    c = make("ring", 84.0, 4.2, 0.3, 0.97, 0.92)
    for k, v, why in [
        ("port", "drop", "PORT_MODE"),
        ("mode", "TM", "PORT_MODE"),
        ("lambda_nm", 1551, "DOMAIN"),
        ("plane", "", "DOMAIN"),
    ]:
        reject(k, why, lambda: guard(dict(c, **{k: v}), [1550]))
    for n, w in enumerate(([1600], [1.55e-6], [1551, 1550])):
        reject("axis" + str(n), "DOMAIN", lambda: guard(c, w))
    for alpha in [0.0, 3.2257350912270276e-10]:
        reject(
            f"near-pole-{alpha}",
            "NUMERICAL_RISK",
            lambda: guard(
                dict(
                    c, t=0.999999999999, a=np.exp(-0.0062 * alpha / 2), length_um=6200
                ),
                [1550.0],
            ),
        )
    d = read(a / "circuits/network.json.gz")
    for name, v, key, val, reason in [
        ("power", d["spectra"][0]["data"]["power"][0][2], 0, 99.0, "POWER"),
        ("port-map", d["spectra"][0]["meta"]["ports"], 0, "out0", "PORTS"),
        (
            "parameter-disconnected",
            d["spectra"][0]["meta"]["leaf_inputs"][0],
            1,
            4.0,
            "CARD",
        ),
        ("gradient", d["gradients"][0], "grad", 0.0, "WORKING_POINT"),
        ("workpoint", d["gradients"][0], "trim", 1.0, "WORKING_POINT"),
        ("derivative-step", d["gradients"][1]["fd"][0], "h", 0.01, "STEP"),
        ("dropped-branch", d["designs"][0], "check", [], "SET"),
    ]:
        old = v[key]
        v[key] = val
        reject(name, reason, lambda: verify(d))
        v[key] = old
    cal = read(a / "real/preflight/calibration.json")
    f = a / "formal"

    def record(task):
        r = next(
            x
            for x in schedule("formal")
            if x["actor"] == "F1" and x["level"] == "main" and x["task"] == task
        )
        return read(f / "shards" / (uid(r) + ".gz"))

    b = record("predict")
    r = record("design")
    for name, item, v, key, val, reason in [
        ("reset", b, b["client"]["cost"], 0, 0, "LEDGER"),
        ("count", b, b["client"]["cost"], 1, 3, "LEDGER"),
        ("reading", b, b["calls"][1][2], 0, 123.0, "READING"),
        ("missing-prediction", b, b["client"]["sub"], "power", [], "FORECAST"),
        ("summary", b, b["score"], "rmse", 1.0, "GRADE"),
        ("test-rule", b, b["score"], "success", False, "GRADE"),
        (
            "bandwidth",
            r,
            r["client"]["sub"]["checks"][0]["profiles"][0]["margin"],
            "fsr",
            999.0,
            "CONSTRAINTS",
        ),
        (
            "claim",
            r,
            r["score"]["independent"]["fine"]["tests"],
            "length",
            False,
            "GRADE",
        ),
        (
            "opt-gradient",
            r,
            r["client"]["sub"]["trace"][0]["derivative"],
            0,
            999.0,
            "OPT_GRAD",
        ),
    ]:
        old = v[key]
        v[key] = val
        reject(name, reason, lambda: check_one(item, cal, f))
        v[key] = old
    rows = read(a / "catalog/roles.json")
    reject("reassign", "SPLIT", lambda: membership(rows + [dict(rows[0], role="fake")]))
    row = next(x for x in rows if x["id"] == "IME_die6_424")
    blob = read(a / "arrays/preflight/IME_die6_424.json.gz")
    for name, key, why in [
        ("wavelength", "x", "AXIS"),
        ("mask", "ix", "MASK"),
        ("db", "y", "LEVEL"),
    ]:
        blob[key][0] += 1
        reject(name, why, lambda: raw_check(row, a / "data", blob))
        blob[key][0] -= 1
    return results


def counterexamples():
    q = np.linspace(-3, 3, 161)
    m = make("mzi", 100, 4.18, 0.4, 0.9, 1, slope=0.0)
    t = dict(m, length_um=102, ng=m["ng"] * 100 / 102)
    r = make("ring", 82, 4.18, 0, 0.96, 0.98)
    diff = np.max(abs(power(m, q) - power(t, q)))
    symmetry = np.max(abs(power(r, q) - power(twin(r), q)))
    gain = np.max(
        abs(1.45 * abs(0.8 * field(m, q)) ** 2 - (1.45 * 0.8**2) * power(m, q))
    )

    # A cubic propagation term inside the same fitted proper domain.
    def missing(x):
        return (
            abs(
                (
                    1
                    + 0.9
                    * np.exp(
                        -1j
                        * (
                            0.4
                            + 2 * np.pi * 100 * 4.18 * x * 1.0e6 / 299792458
                            + 0.025 * x**3
                        )
                    )
                )
                / 2
            )
            ** 2
        )

    near = np.linspace(-0.12, 0.12, 35)
    fit = np.sqrt(np.mean((missing(near) - power(m, near)) ** 2))
    fail = np.max(abs(missing(q) - power(m, q)))
    need(
        max(diff, symmetry, gain) < 1.0e-12 and fit < 1e-4 and fail > 0.1,
        "COUNTEREXAMPLES",
    )
    return dict(
        ng_length=diff,
        parameters=[[100, 4.18], [102, t["ng"]]],
        ring_exchange=symmetry,
        H0=[field(r, 0).real, field(twin(r), 0).real],
        gain_loss=gain,
        narrow_rmse=fit,
        extended_worst=fail,
    )


def derivatives(a):
    from .judge import wave, synth
    from .solver import response
    from .network import evaluate
    from .model import nm

    cal = read(a / "real/preflight/calibration.json")
    q = np.linspace(-0.75, 0.75, 41)
    records = []
    sax_checks = []
    for g in groups("dev"):
        if g["index"] != 2 or g["domain"] != "S1":
            continue
        p, h = synth(g, cal)
        z = np.array(h["z"])
        v = np.array([0.21, -0.04, 0.015])
        for label in LABELS:
            u = 0.12
            b, c, j, k, grad = response(p, z, label, q, u, True)
            need(
                np.max(abs(b - wave(p, z, label, q, u, stress=False))) < 1e-12,
                "REFERENCE",
            )
            if label == "plain+":
                ring = p["kind"] == "ring"
                card = make(
                    p["kind"],
                    p["length_um"],
                    z[1],
                    z[0],
                    z[2] + (p["gap"] if ring else 0),
                    z[2] - p["gap"] if ring else 1.0,
                    p["slope_per_THz"],
                    origin="reduced-test",
                    binding=p["origin"],
                )
                m, _ = evaluate(p["kind"], [card], nm((q * p["FSR_THz"])[::-1]), u)
                e = abs(m[::-1, len(m[0]) // 2, 0] - b)
                need(np.all(e <= 1.0e-12 + 1.0e-10 * abs(b)), "SAX_MATCH")
                sax_checks.append(dict(kind=p["kind"], max_error=max(e)))
            for step in (5e-5, 2.5e-5):
                ends = [
                    response(p, z + delta * v, label, q, u) for delta in (-step, step)
                ]
                for i, d in enumerate((j, k)):
                    err = np.max(abs((ends[1][i] - ends[0][i]) / (2 * step) - d @ v))
                    need(err < 1e-6, "FITTING_DERIVATIVE")
                    records.append(
                        dict(kind=p["kind"], label=label, step=step, port=i, error=err)
                    )
    return dict(fit=records, reduced_sax=sax_checks)


def relative(a):
    from scipy.io import loadmat
    from ..source import checked

    # Published, already detrended SiN only. No fitting to the SOI devices.
    out = []
    for name in ["overcouple", "undercouple"]:
        m = loadmat(checked("zen/" + name + ".mat"), simplify_cells=True)
        t = m["tx"]
        p = m["phi"]
        f = m["freq"]
        h = np.sqrt(t) * np.exp(1j * p)
        need(np.all(np.diff(f) > 0) and max(abs(abs(h) ** 2 - t)) < 1e-12, "SIN")
        out.append(
            dict(
                author=name,
                group="wafer242/gap3",
                frequency_Hz=f,
                tx=t,
                phi_rad=p,
                re=h.real,
                im=h.imag,
                relative_only=True,
                phase_swing=p[-1] - p[0],
                source="Zenodo 5083349 Fig.2",
            )
        )
    return out
