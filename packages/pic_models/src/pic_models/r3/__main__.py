"""PIC Core R3. All actions offline; no command here regenerates archived model replies."""

from pathlib import Path
import argparse, sys, time
from .io import sha, save, read, need, digest


def demo(a, out):
    from .real import get, calibrate, fits
    from .network import evaluate
    from .model import twin
    from .check_circuit import ref
    from .demo import build, design
    import numpy as np

    regs = read(a / "catalog/roles.json")
    dev = [r for r in regs if r["role"] == "dev"]
    pre = calibrate(dev, a / "data")
    # Check actual shared directions, tolerate only rebuild-level drift.
    saved = read(a / "real/preflight/calibration.json")
    for k in pre["priors"]:
        need(
            np.allclose(
                pre["priors"][k]["B1"], saved["priors"][k]["B1"], atol=1e-9, rtol=0
            ),
            "CALIBRATION",
        )
    save(out / "fresh-calibration.json", pre)
    build(a, out / "networks")
    for series, name, target in [
        ("mzi", "ArminTabesh523_W500DL100MachZehnder1", 1541.2),
        ("ring", "IME_die35_426", 1543.6),
    ]:
        r = next(v for v in regs if v["id"] == name)
        prior = pre["priors"][series]
        forecasts = {
            key: 299792.458 / (r["design_um"] * v[0]) for key, v in prior.items()
        }
        save(out / (series + "-zero.json"), forecasts)
        x, y, mask, _ = get(r, a / "data")
        f = fits(r, x, y, mask, prior, "B", pre["binding"])
        d = f["runs"]["B1"]["best"]
        xx = x[f["test"]]
        yy = y[f["test"]]
        mat, trace = evaluate(series, [d["card"]], xx)
        check = ref(series, [d["card"]], xx)
        need(np.all(abs(mat - check) <= 1e-12 + 1e-10 * abs(check)), "DEMO_REFERENCE")
        text = (
            "loss / coupling exchange"
            if series == "ring"
            else "conditional on layout, arm and reference"
        )
        members = [f["runs"][k]["best"]["card"] for k in ("B1", "low", "high")]
        if series == "ring":
            members += [twin(c) for c in members]
        params = d["base"]
        s = mat[:, mat.shape[1] // 2, 0]
        u = (xx - 1545) / 25
        level = (
            20 * np.log10(np.maximum(1e-6, abs(s)))
            + params[0]
            + params[1] * u
            + params[2] * u * u
        )
        need(
            np.allclose(level, f["pred"]["B1"], atol=3e-8, rtol=2e-10),
            "DEMO_OBSERVATION",
        )
        observed_rmse = np.sqrt(np.mean((level - yy) ** 2))
        plan = design(series, members, members, "set", target)
        packet = dict(
            source=name,
            calibrated=d,
            trace=trace,
            observations=x[f["train"]],
            paid=len(f["train"]),
            spectrum_nm=xx,
            measured_db=yy,
            forecast_db=level,
            rmse_db=observed_rmse,
            diagnosis=text,
            compatible=members,
            control=plan,
            claim="MODEL_ONLY",
        )
        save(out / (series + ".json.gz"), packet)
        print(
            name,
            "N",
            len(xx),
            "dB RMSE",
            float(observed_rmse),
            "trim rad",
            plan["trim"],
            "worst",
            plan["worst"],
        )


def review_all(a, out, identity):
    from .records import review, real_review
    from .results import summarize
    from .features import features

    start = time.perf_counter()
    report = review(a, a / "formal", identity=identity)
    report["real"] = real_review(a)
    report["totals"] = summarize(a, out)
    report["features"] = features(a, out)
    report["imports"] = [
        v
        for v in (
            "jax",
            "sax",
            "pic_models.r3.real",
            "pic_models.r3.solver",
            "pic_models.r3.network",
        )
        if v in sys.modules
    ]
    need(not report["imports"], "NON_INDEPENDENT")
    report["generated"] = 0
    report["elapsed"] = time.perf_counter() - start
    report["tables"] = {p.name: sha(p) for p in sorted(out.glob("*.csv"))}
    if identity:
        need(
            all(sha(a / "plots" / n) == v for n, v in report["tables"].items()),
            "EXPORT",
        )
    save(out / "verification.json", report)
    print(
        "records",
        report["count"],
        report["tally"],
        report["real"],
        "tables",
        len(report["tables"]),
    )


def main():
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--assets", type=Path, default=Path("artifacts/pic_core_r3"))
    sub = cmd.add_subparsers(dest="cmd", required=True)
    for name in (
        "records",
        "demo",
        "qualify",
        "check",
        "run",
        "resume",
        "study",
        "inspect",
    ):
        p = sub.add_parser(name)
        if name in ("run", "resume"):
            p.add_argument(
                "split", choices=["dev", "select", "sample", "matrix", "formal"]
            )
        if name == "study":
            p.add_argument("stage", choices=["preflight", "holdout"])
        if name == "inspect":
            p.add_argument("key")
        if name == "records":
            p.add_argument("--numeric-only", action="store_true")
        if name != "inspect":
            p.add_argument("--out", required=True, type=Path)
    args = cmd.parse_args()
    a = args.assets
    op = args.cmd
    if op == "inspect":
        import re

        need(re.fullmatch("[0-9a-f]{24}", args.key), "KEY")
        import json

        r = read(a / "formal/shards" / (args.key + ".gz"))
        print(
            json.dumps(
                dict(
                    run=r["run"],
                    public=r["public"],
                    score=r["score"],
                    budget=r["client"]["cost"],
                    observations=r["calls"][1:],
                    answer=r["client"]["sub"],
                ),
                ensure_ascii=False,
            )
        )
        return
    out = args.out
    if op in ("run", "resume"):
        from .run import run, plan
        from .engine import execute
        from .protocol import schedule
        from .records import review, match

        if op == "run":
            need(not out.exists(), "OUTPUT_EXISTS")
        else:
            need((out / "schedule.json").exists(), "NO_SCHEDULE")
        start = time.perf_counter()
        if args.split in ("dev", "select"):
            run(a, args.split, out)
        elif args.split == "sample":
            rows = run(a, "formal", out, limit=24)
            info = review(a, out, subset=True)
            for m in rows:
                rel = Path("shards") / (m["key"] + ".gz")
                match(read(out / rel)["score"], read(a / "formal" / rel)["score"])
            save(out / "verified.json", info)
        else:
            # Explicitly offline re-execution of the four numeric methods only.
            need(plan(a) == read(a / "freeze.json"), "FREEZE_CHANGED")
            cal = read(a / "real/preflight/calibration.json")
            rows = execute(
                out, "formal", cal, list(schedule("formal")), digest(plan(a))
            )
            need(len(rows) == 3840, "COUNT")
            for m in rows:
                p = Path("shards") / (m["key"] + ".gz")
                match(read(out / p)["score"], read(a / "formal" / p)["score"])
        print("elapsed", round(time.perf_counter() - start, 2), "s")
    elif op == "study":
        from .real import study

        phase = args.stage
        study(
            a / "catalog",
            a / "data",
            out,
            ["dev", "selection"] if phase == "preflight" else ["holdout"],
            None
            if phase == "preflight"
            else read(a / "real/preflight/calibration.json"),
        )
    else:
        out.mkdir(parents=True, exist_ok=False)
        if op == "records":
            if args.numeric_only:
                from ..rev1.legacy import legacy
                legacy(a, out)
            else:
                review_all(a, out, True)
        if op == "demo":
            demo(a, out)
        if op == "check":
            from .checks import probes, relative, derivatives, counterexamples

            v = dict(
                rejected=probes(a),
                derivatives=derivatives(a),
                counterexamples=counterexamples(),
            )
            save(out / "tests.json", v)
            save(out / "relative.json.gz", relative(a))
            print(
                "rejections",
                len(v["rejected"]),
                "directional checks",
                len(v["derivatives"]["fit"]),
            )
        if op == "qualify":
            from .real import register
            from .records import membership

            inputs = read(a / "catalog/roles.json")
            registered = register(
                [r for r in inputs if r["kind"] != "archive_check"], a / "data"
            )
            membership(registered)
            original = {
                v["id"]: v
                for z in ["preflight", "holdout"]
                for v in read(a / "real" / z / "registry.json")
            }
            need(
                all(
                    r["raw_sha256"] == original[r["id"]]["raw_sha256"]
                    for r in registered
                ),
                "INPUTS",
            )
            save(
                out / "registry.json",
                registered
                + [r for r in original.values() if r["kind"] == "archive_check"],
            )
            print(len(registered), "rechecked, 2 metadata only")


if __name__ == "__main__":
    main()
