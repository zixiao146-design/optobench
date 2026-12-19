"""D1/D2 targeted producer plus a backend-free record check."""

import argparse
from copy import deepcopy
from decimal import (
    Inexact,
    Rounded,
    ROUND_FLOOR,
    ROUND_CEILING,
    getcontext,
    localcontext,
)
import json
import math
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import mpmath as mp

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from high_precision_review import reference  # noqa: E402

CONTEXTS = [
    (28, ROUND_FLOOR, False),
    (5, ROUND_CEILING, True),
    (5, ROUND_FLOOR, False),
    (28, ROUND_CEILING, True),
]
COORDS = [("nm", 1549.99), ("um", 1.54999), ("m", 1.54999e-6), ("nm", 1519.9991)]
RISK = {
    "long_lossless_near_t1",
    "long_critical_near_t1",
    "phase_of_rounded_long_wavelength",
    "edge_reject",
    "power_only",
    "mixed_sweep",
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def state(ctx):
    return dict(
        prec=ctx.prec,
        rounding=ctx.rounding,
        Emin=ctx.Emin,
        Emax=ctx.Emax,
        clamp=ctx.clamp,
        capitals=ctx.capitals,
        flags=sorted(k.__name__ for k, v in ctx.flags.items() if v),
        traps=sorted(k.__name__ for k, v in ctx.traps.items() if v),
    )


def cases():
    docs = json.loads((HERE / "audit_cases.json").read_text())
    base = docs["long_lossless_regular_t"]
    for k, t in (("edge_accept", 0.978), ("edge_reject", 0.979)):
        docs[k] = dict(base, parameters=dict(base["parameters"], t=t))
    docs["power_only"] = dict(docs["long_lossless_near_t1"], observables=["power"])
    docs["mixed_sweep"] = dict(
        docs["edge_accept"],
        sweep=dict(kind="wavelength", unit="nm", values=[1550.0, 1520.0]),
    )
    return docs


def high_precision(doc, result):
    case = dict(request=doc, result=result)
    ref90, ref120 = reference(case, 90), reference(case, 120)
    rows = []
    with mp.workdps(120):
        for i, (low, high) in enumerate(zip(ref90, ref120, strict=True)):
            truth = mp.mpc(*high)
            gap = abs(truth - mp.mpc(*low))
            require(gap < mp.mpf("1e-60"), "reference convergence")
            err = None
            if result["execution"] == "COMPLETED":
                c = result["quantities"]["complex"]
                err = float(abs(truth - mp.mpc(c["real"][i][0][0], c["imag"][i][0][0])))
                require(math.isfinite(err) and err <= 1e-8, "ring accuracy")
            rows.append(
                dict(
                    reference_90=low,
                    reference_120=high,
                    reference_delta=float(gap),
                    absolute_complex_error=err,
                )
            )
    return rows


def make(out):
    import pic_core as pc
    import pic_core.api as api

    docs = cases()
    base = docs["decimal_default"]
    contexts = []
    original = state(getcontext())
    for prec, rounding, trap in CONTEXTS:
        with localcontext() as ctx:
            ctx.prec, ctx.rounding, ctx.traps[Inexact] = prec, rounding, trap
            ctx.clear_flags()
            ctx.flags[Rounded] = trap
            before = state(ctx)
            results = []
            for unit, x in COORDS:
                d = dict(base, sweep=dict(kind="wavelength", unit=unit, values=[x]))
                r = pc.from_document(d)
                require(
                    ctx is getcontext() and state(ctx) == before,
                    "Decimal context changed",
                )
                results.append(dict(unit=unit, x=x, result=r.to_dict()))
            with patch.object(
                api, "calculate", side_effect=RuntimeError("injected test fault")
            ):
                bad = pc.from_document(base)
            require(
                ctx is getcontext() and state(ctx) == before,
                "context leaked on failure",
            )
            contexts.append(
                dict(
                    before=before,
                    after=state(ctx),
                    readings=results,
                    fault=bad.to_dict(),
                )
            )
        require(state(getcontext()) == original, "host context restoration")
    records = {}
    for name, d in docs.items():
        r = pc.from_document(deepcopy(d)).to_dict()
        records[name] = dict(request=d, result=r, reference=high_precision(d, r))
    risk = HERE.parents[2] / "examples/pic_core_r1/risk.json"
    require(
        json.loads(risk.read_text()) == docs["long_lossless_near_t1"], "risk fixture"
    )
    cli = [
        "-I",
        "-m",
        "pic_core",
        "simulate",
        "--spec",
        str(risk),
        "--out",
        str(out / "risk.json"),
    ]
    p = subprocess.run([sys.executable, *cli], text=True, capture_output=True)
    require(p.returncode == 4, ("CLI risk", p.stdout, p.stderr))
    return dict(
        contexts=contexts,
        precision=records,
        cli=dict(exit_code=p.returncode, stdout=p.stdout.strip()),
        mpmath=mp.__version__,
        input="exact normalized binary64",
        restored=state(getcontext()) == original,
    )


def rejected(r, execution, scope):
    require(
        r["execution"] == execution
        and r["model_scope"] == scope
        and r["quantities"] == {}
        and r["diagnostics"]
        and r["cost"]["backend_evaluations"] == 0
        and r["numerical_checks"]["finite"] == "NOT_CHECKED"
        and r["physical_validation"] == "NOT_VALIDATED",
        "rejected request contract",
    )


def check(out):
    data = json.loads((out / "targeted.json").read_text())
    require(data["restored"] and data["mpmath"] == "1.3.0", "target environment")
    hashes = set()
    for c, (prec, rounding, trap) in zip(data["contexts"], CONTEXTS, strict=True):
        s = c["before"]
        require(
            s == c["after"]
            and s["prec"] == prec
            and s["rounding"] == rounding
            and ("Inexact" in s["traps"]) == trap
            and s["flags"] == (["Rounded"] if trap else []),
            "host changed",
        )
        rejected(c["fault"], "BACKEND_ERROR", "IN_DOMAIN")
        for v, (unit, x) in zip(c["readings"], COORDS, strict=True):
            require((v["unit"], v["x"]) == (unit, x), "context fixture")
            r = v["result"]
            if x == 1519.9991:
                rejected(r, "INPUT_ERROR", "OUT_OF_DOMAIN")
                continue
            p = r["provenance"]
            require(
                p["normalized"]["sweep"]
                == dict(kind="wavelength", unit="m", values=[1.54999e-6])
                and r["execution"] == "COMPLETED"
                and r["model_scope"] == "IN_DOMAIN"
                and r["quantities"]
                == data["precision"]["decimal_default"]["result"]["quantities"],
                "SI mismatch",
            )
            hashes.add(p["input_sha256"])
    require(len(hashes) == 1, "unit identities")
    docs = cases()
    require(set(data["precision"]) == set(docs), "precision coverage")
    gaps = []
    for name, d in docs.items():
        row = data["precision"][name]
        r = row["result"]
        require(row["request"] == d, name)
        norm = r["provenance"]["normalized"]
        params = dict(d["parameters"])
        if "K" in params:
            params["t"] = math.sqrt(1 - params.pop("K"))
        expected = d["sweep"]["values"]
        if d["sweep"]["unit"] == "nm":
            expected = [float(str(v) + "e-9") for v in expected]
        require(
            norm["parameters"] == params and norm["sweep"]["values"] == expected,
            "reference inputs",
        )
        b = r["numerical_checks"]["field_accuracy"]
        require(b["target_abs"] == 1e-8, "precision policy")
        if name in RISK:
            rejected(r, "NUMERICAL_RISK", "IN_DOMAIN")
            require(
                b["status"] == "REJECT"
                and (b["estimated_abs"] is None or b["estimated_abs"] > 1e-8),
                "risk status",
            )
        else:
            require(
                r["execution"] == "COMPLETED"
                and b["status"] == "PASS"
                and 0 <= b["estimated_abs"] <= 1e-8,
                "ordinary input",
            )
        ref = high_precision(d, r)
        require(json.loads(json.dumps(ref)) == row["reference"], "reference mismatch")
        gaps.extend(item["reference_delta"] for item in ref)
    risk = json.loads((out / "risk.json").read_text())
    rejected(risk, "NUMERICAL_RISK", "IN_DOMAIN")
    require(
        data["cli"]["exit_code"] == 4
        and risk["provenance"]
        == data["precision"]["long_lossless_near_t1"]["result"]["provenance"],
        "CLI status",
    )
    return dict(
        contexts=len(CONTEXTS),
        unit_identity=hashes.pop(),
        precision_cases=len(docs),
        risks=sorted(RISK),
        max_reference_delta=max(gaps),
        cli_exit=4,
    )


def produce(out):
    out.mkdir(parents=True, exist_ok=True)
    data = make(out)
    (out / "targeted.json").write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n"
    )
    return check(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(produce(args.out))
