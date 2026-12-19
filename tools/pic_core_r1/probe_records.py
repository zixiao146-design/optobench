"""直接调用语义检查器，在临时副本复现审计反例。既不读取也不修改清单。"""

import argparse
import csv
from pathlib import Path
import json
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_r1 as gates  # noqa: E402
from frozen import require  # noqa: E402


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False) + "\n")


def mutate(base, name):
    here = base / "native"
    if name.startswith("V1"):
        suite = base / "demo"
        rows = gates.rows(suite / "questions.csv")
        traces = [
            json.loads(x) for x in (suite / "sidecar.jsonl").read_text().splitlines()
        ]
        summary = gates.read(suite / "summary.json")
        t = next(x for x in traces if x["operation"] != "check")
        if name == "V1":
            for k in ("complex", "real", "imag", "power"):
                rows[0][k] = "1.0"
                t["max_abs"][k] = summary["max_abs"][k] = 1.0
        elif name == "V1-ratio":
            rows[0]["max_scaled_error"] = "2.0"
            t["max_scaled_error"] = summary["max_scaled_error"] = 2.0
        else:
            t["fields"][0][1] += 1e-4
        with (suite / "questions.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        (suite / "sidecar.jsonl").write_text(
            "".join(json.dumps(x) + "\n" for x in traces)
        )
        write(suite / "summary.json", summary)
    elif name.startswith("V2"):
        g = gates.read(here / "gradient.json")
        if name == "V2":
            g.update(value=123.0, gradient=[0.0, 0.0], lambda_m=99.0)
        elif name == "V2-top":
            g["gradient"] = [0.0, 0.0]
        elif name == "V2-workpoint":
            g["value"] = 123.0
        elif name == "V2-csv":
            p = here / "gradient.csv"
            data = gates.rows(p)
            data[0]["plus"] = "123"
            with p.open("w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(data[0]))
                w.writeheader()
                w.writerows(data)
        else:
            g["checks"][0][name[3:]] = 123.0
        n = gates.read(here / "native.json")
        n["G5"]["evidence"] = g
        write(here / "gradient.json", g)
        write(here / "native.json", n)
    elif name.startswith("V3"):
        r = gates.read(here / "ring.json")
        if name == "V3":
            r["quantities"]["power"]["values"][0][0][0] = 100.0
        elif name == "V3-valid":
            r["quantities"]["power"]["valid"] = False
        else:
            r["quantities"]["complex"]["real"].pop()
        write(here / "ring.json", r)
    else:
        rows = gates.read(here / "rejections.json")
        if name == "V4":
            next(x for x in rows if x["case"] == "unit").update(
                execution="BACKEND_ERROR", scope="IN_DOMAIN"
            )
        else:
            next(x for x in rows if x["case"] == "edge_reject")["result"][
                "quantities"
            ] = {"power": {"valid": True}}
        write(here / "rejections.json", rows)


def audit(base):
    checks = {"G2": gates.check_compat}
    for gate in ("G3", "G4", "G5", "G6"):
        checks[gate] = lambda b, k=gate: gates.native(k, b)
    for helper in checks.values():
        helper(base)
    probes = []
    for key, names in {
        "G2": "V1 V1-ratio V1-field",
        "G5": "V2 V2-top V2-workpoint V2-scale V2-plus V2-central V2-relative_error V2-csv",
        "G3": "V3 V3-valid V3-shape",
        "G6": "V3 V4 V4-risk",
    }.items():
        for name in names.split():
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                for folder in ("demo", "dev") if key == "G2" else ("native",):
                    shutil.copytree(base / folder, root / folder)
                mutate(root, name)
                try:
                    checks[key](root)
                except ValueError as exc:
                    probes.append(
                        dict(gate=key, mutation=name, rejected=True, reason=str(exc))
                    )
                else:
                    raise AssertionError(f"{key} accepted {name}")
    return dict(
        clean=list(checks), manifest_used=False, checks=len(probes), rejections=probes
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, default=gates.EVIDENCE / "fresh")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    require(not args.out.exists(), "新输出目录已存在")
    report = audit(args.source)
    args.out.mkdir(parents=True)
    write(args.out / "probes.json", report)
    print("semantic rejections", report["checks"])
