"""Run direct semantic mutations. Never infer a semantic rejection from a hash."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit as a  # noqa: E402


def expect(name, fn, why, rows):
    try:
        fn()
    except ValueError as exc:
        a.demand(why in str(exc), f"{name}: unexpected rejection {exc}")
        rows.append(dict(case=name, reason=str(exc)))
    else:
        raise AssertionError("accepted " + name)


def semantic(root):
    rows = []

    def change(case, check, original, mutate, why):
        altered = deepcopy(original)
        mutate(altered)
        # Compute the new digest as a control. No digest is supplied to the checker.
        h = hashlib.sha256(json.dumps(altered, sort_keys=True).encode()).hexdigest()
        expect(case, lambda: check(altered), why, rows)
        rows[-1]["new_digest"] = h

    def setkey(k, v):
        return lambda row: row.update({k: v})

    m = a.read(root / "external/mzi.json")
    axis = a.read(root / "external/axis.json")

    def transpose(r):
        for k, v in r["permuted"].items():
            r["permuted"][k] = np.array(v).T.tolist()

    change("transposed", a.axis, axis, transpose, "transpose")
    change(
        "relabel_ports", a.axis, axis, setkey("order", axis["source"]), "port identity"
    )

    def negative(r):
        r["matrix"]["imag"] = (-np.array(r["matrix"]["imag"])).tolist()

    def loss(r):
        # Exaggerate field loss while retaining consistency between field and power.
        for k, v in r["matrix"].items():
            r["matrix"][k] = (
                np.array(v) * (0.99 ** (2 if k == "power" else 1))
            ).tolist()

    def verify(r):
        return a.matrix(r, "mzi")

    change("phase_sign", verify, m, negative, "pointwise")
    change("attenuation", verify, m, loss, "pointwise")
    change(
        "power_only",
        verify,
        m,
        lambda r: r["matrix"]["power"][0][2].__setitem__(0, 100),
        "field-power",
    )
    change("status", verify, m, setkey("valid", False), "matrix status")
    change("level", verify, m, setkey("level", "INDEPENDENT_EM"), "evidence level")
    change("derivative", a.gradient, m["gradient"], setkey("ad", 0), "gradient")
    change(
        "endpoints",
        a.gradient,
        m["gradient"],
        lambda r: r["checks"][0].update(plus=0.5),
        "endpoints",
    )
    obs = a.read(root / "instruments/inspection.json")
    change(
        "fabricated_phase",
        a.check_inspection,
        obs,
        setkey("quantity", "complex_S"),
        "observable",
    )
    change(
        "reference",
        a.check_inspection,
        obs,
        setkey("reference", "known"),
        "false reference",
    )
    ring = a.read(root / "synthetic/ring.json")
    change(
        "discard_branch",
        a.ring,
        ring,
        lambda d: d["fits"][1].update(power_compatible=False),
        "compatibility",
    )
    p = root / "measured"
    pred = a.read(p / "predictions.json")
    change(
        "group_overlap",
        a.split,
        pred,
        lambda d: d["roles"]["holdout"].append("MZIa75"),
        "overlap",
    )

    def swap(r):
        r["roles"]["holdout"][0], r["roles"]["development"][0] = "MZIa25", "MZIa50"

    change("seen_as_blind", a.split, pred, swap, "reuse")
    with tempfile.TemporaryDirectory() as temp:
        # Only the summary file changes. The original prediction binding still holds.
        folder = Path(temp)
        for f in p.iterdir():
            if f.name != "score.json":
                (folder / f.name).symlink_to(f.resolve())

        def verify_score(v):
            (folder / "score.json").write_text(json.dumps(v))
            a.study(folder)

        score = a.read(p / "score.json")
        change(
            "chip_claim",
            verify_score,
            score,
            setkey("independent_chips", 5),
            "measurement level",
        )
        if score["accepted"]:
            change(
                "stats",
                verify_score,
                score,
                lambda d: d["metrics"]["A0"].update(mape_pct=30),
                "MAPE",
            )

            def wrong(d):
                next(r for r in d["rows"] if r["accepted"])["error_GHz"]["B0"] += 2

            change("residual", verify_score, score, wrong, "FSR residual")
    shifted = deepcopy(m)
    shifted["peak_singular"] = float(np.nextafter(shifted["peak_singular"], 1))
    verify(shifted)
    return dict(manifest_used=False, one_ulp_accepted=True, rejected=rows)


def inputs():
    from pic_models.leaf import BASE, run, derivative, validate

    rows = []
    for name, changed, why in [
        ("unit", {"unit": "pm"}, "UNIT"),
        ("nan", {"wl": [float("nan")]}, "DOMAIN"),
        ("infinite", {"loss_db_cm": float("inf")}, "DOMAIN"),
        ("wavelength", {"wl": [1519.9991]}, "DOMAIN"),
        ("mode", {"mode": "TM"}, "CONFIGURATION"),
        ("width", {"width_nm": 499}, "CONFIGURATION"),
        ("bad_port", {"ports": list(reversed(BASE["ports"]))}, "ORDER"),
        ("length", {"lengths_um": [0, 500]}, "DOMAIN"),
        ("missing", {}, "MISSING"),
    ]:
        s = {**BASE, **changed}
        if name == "missing":
            s.pop("unit")
        # Absent source makes it impossible to reach backend execution.
        expect(name, lambda: run(s, Path("must-not-be-read")), why, rows)
    for k in ["width", "height", "lambda", "loss"]:
        expect("d_" + k, lambda: derivative(k), "UNSUPPORTED", rows)
    for unit, value in [("um", 1.54937), ("m", 1.54937e-6), ("nm", 1549.37)]:
        a.demand(
            validate(dict(BASE, unit=unit, wl=[value]))[0] == 1549.37e-9,
            "unit equivalence",
        )
    return dict(rejected=rows, same_si=True)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.write_text(json.dumps(inputs(), indent=2) + "\n")
