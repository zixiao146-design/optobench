"""Recompute R1 gates or check published evidence without resending any model request."""

import argparse
import csv
from importlib import metadata, util
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from frozen import ROOT, sha, require, run as check_frozen  # noqa: E402

EVIDENCE = ROOT / "artifacts/pic_core_r1"
PACKAGE = ROOT / "packages/pic_core"
ADAPTER = ROOT / "integrations/pic_core_v11/verify_public.py"
VALIDATE = PACKAGE / "tests/validate_native.py"
EXAMPLES = ROOT / "examples/pic_core_r1"


def read(p):
    return json.loads(p.read_text())


def rows(file):
    with file.open(newline="") as f:
        return list(csv.DictReader(f))


def run(args):
    with tempfile.TemporaryDirectory() as empty:
        env = {**os.environ, "OPTOBENCH_V11_HOME": empty, "PYTHONDONTWRITEBYTECODE": "1"}
        env.pop("PYTHONPATH", None)
        r = subprocess.run([sys.executable, "-I", *args], env=env, cwd=empty)
        require(r.returncode == 0, f"{Path(args[0]).name} exit {r.returncode}")


def check_install():
    import pic_core

    require(util.find_spec("optobench") is None, "use a dedicated pic-core venv")
    require("site-packages" in Path(pic_core.__file__).parts, "wheel required")
    packages = rows(PACKAGE / "wheels.csv")
    for r in packages:
        require(metadata.version(r["name"]) == r["version"], r["name"])
    (wheel,) = [x for x in packages if x["name"] == "pic-core"]
    file = EVIDENCE / "wheels" / wheel["wheel"]
    require(sha(file) == wheel["sha256"], "wheel digest")
    with zipfile.ZipFile(file) as z:
        for path in (PACKAGE / "src/pic_core").glob("*.py"):
            installed = Path(pic_core.__file__).with_name(path.name)
            require(
                path.read_bytes() == installed.read_bytes() == z.read("pic_core/" + path.name),
                path.name,
            )
    subprocess.run([sys.executable, "-m", "pip", "check"], check=True)
    return len(packages)


def check_compat(base):
    results = {}
    ids = set()
    for s, n in (("demo", 24), ("dev", 192)):
        root = base / s
        summary = read(root / "summary.json")
        table = rows(root / "questions.csv")
        records = [json.loads(x) for x in (root / "sidecar.jsonl").read_text().splitlines()]
        scored = [r for r in records if r["operation"] != "check"]
        require(
            len(records) - len(scored)
            == summary["extra_interface_checks"]
            == (2 if s == "demo" else 0),
            "check",
        )
        require(summary["passed"] == summary["n"] == len(scored) == len(table) == n, "coverage")
        require(
            summary["tool_timeout_s"] == 2
            and summary["atol"] == 1e-12
            and summary["rtol"] == 1e-10,
            "limits",
        )
        require(
            summary["operations"] == dict(forward=n // 3, test=n // 3, design=n // 3), "task cells"
        )
        require(
            set(summary["measured_models_including_checks"])
            == {"mzi", "single", "neighbor", "split"},
            "model coverage",
        )
        for r, t in zip(table, scored, strict=True):
            require(r["id"] == t["id"] and r["id"] not in ids and r["passes"] == "1", "ID")
            ids.add(r["id"])
            require(
                r["action"] == t["operation"] and t["work"]["evaluations"] == int(r["old_units"]),
                "work",
            )
            require(t["probes"] == int(r["probes"]) == len(t["calls"]) > 0, "probe count")
            require(
                all(
                    x["model"] == r["device"] + "_phase"
                    and x["cost"]["backend_evaluations"] == 1
                    and x["ports"] == (["through"] if r["device"] == "ring" else ["out0", "out1"])
                    for x in t["calls"]
                ),
                "dispatch",
            )
            require(sum(c["cost"]["samples"] for c in t["calls"]) == int(r["samples"]), "samples")
            for k in ("complex", "real", "imag", "power"):
                require(float(r[k]) == t["max_abs"][k], "trace metric")
        for key in summary["totals"]:
            require(sum(int(r[key]) for r in table) == summary["totals"][key], "total")
        for k, v in summary["max_abs"].items():
            require(v == max(float(r[k]) for r in table), "maxima")
        results[s] = {
            k: summary[k] for k in ("n", "passed", "totals", "max_abs", "extra_interface_checks")
        }
    return results


def native(k, base):
    import numpy as np

    root = base / "native"
    r = read(root / "native.json")[k]
    require(r["state"] == "PASS", r)
    v = r["evidence"]
    if k == "G1":
        count = check_install()
        require(
            v["isolated"] and not v["optobench"] and v["through_points"] == 101 and v["x64"],
            "scope",
        )
        return {**v, "locked_wheels": count}
    if k == "G3":
        table = rows(root / "ring.csv")
        saved = read(root / "ring.json")
        require(
            len(table) == 101 and saved["cost"]["wavelength_samples"] == 101, "wavelength count"
        )
        c = saved["quantities"]["complex"]
        for i, row in enumerate(table):
            z = complex(c["real"][i][0][0], c["imag"][i][0][0])
            require(z == complex(float(row["real"]), float(row["imag"])), "ring data")
            require(
                abs(z - complex(float(row["ref_real"]), float(row["ref_imag"]))) <= 1e-10,
                "ring field",
            )
        require(
            max(
                v[x]
                for x in (
                    "max_reference",
                    "max_power",
                    "max_phase",
                    "arm_error",
                    "power_loss_error",
                    "lossless_power_error",
                    "critical_abs",
                    "K_to_t",
                )
            )
            <= 1e-10,
            "physics",
        )
        require(
            max(v["unit_errors"].values()) <= 1e-10
            and v["slope_rel"] <= 1e-8
            and abs(v["ng_calc"] / 4.2 - 1) < 1e-8
            and v["ng_effect"] > 1e-6,
            "dispersion",
        )
    if k == "G4":
        require(v["asymmetric_fixture"] and v["backend"] == "filipsson_gunnar", "format")
        table = rows(root / "scattering.csv")
        for regime, file in (("lossy", "mzi.json"), ("lossless", "lossless.json")):
            doc = read(root / file)
            norm = doc["provenance"]["normalized"]
            require(norm["netlist"] == read(root / "netlist.json"), "netlist")
            c = doc["quantities"]["complex"]
            s = np.array(c["real"]) + 1j * np.array(c["imag"])
            require(s.shape == (5, 4, 4), "matrix")
            ref = np.full_like(s, np.nan)
            for row in table:
                if row["regime"] != regime:
                    continue
                ix = (
                    int((float(row["wavelength_nm"]) - 1530) / 10),
                    norm["axes"]["outgoing"].index(row["outgoing"]),
                    norm["axes"]["incident"].index(row["incident"]),
                )
                require(s[ix] == complex(float(row["real"]), float(row["imag"])), "matrix entry")
                ref[ix] = complex(float(row["ref_real"]), float(row["ref_imag"]))
            require(
                np.max(abs(s - ref)) <= 1e-10 and np.max(abs(s - s.transpose(0, 2, 1))) <= 1e-10,
                "S",
            )
            require(np.max(np.linalg.svd(s, compute_uv=False)) <= 1 + 1e-10, "passivity")
            if regime == "lossless":
                require(np.max(abs(s.conj().transpose(0, 2, 1) @ s - np.eye(4))) <= 1e-10, "unity")
    if k == "G5":
        require(v == read(root / "gradient.json") and len(v["checks"]) == 4, "gradient coverage")
        require(
            {(r["step"], r["parameter"]) for r in v["checks"]}
            == {(h, p) for h in (1e-3, 1e-4) for p in ("length2_m", "alpha2_per_m")},
            "probes",
        )
        for r in v["checks"]:
            central = (r["plus"] - r["minus"]) / (2 * r["step"])
            require(
                abs(r["autodiff"]) > 1e-4
                and abs(r["autodiff"] - central) <= 1e-6 + 1e-4 * abs(central),
                "gradient",
            )
    if k == "G6":
        errors = read(root / "rejections.json")
        require(
            len(errors) == v["rejected"] and len({r["case"] for r in errors}) == 19, "error states"
        )
        require({r["execution"] for r in errors} == {"INPUT_ERROR", "BACKEND_ERROR"}, "errors")
        require(len(set(v["input_identities"])) == 4 and len(set(v["models"])) == 2, "identity")
        for n in ("ring", "arm", "mzi", "lossless", "outside"):
            res = read(root / (n + ".json"))
            require(res["physical_validation"] == "NOT_VALIDATED", "evidence")
        require(res["model_scope"] == "OUT_OF_DOMAIN" and not res["quantities"], "outside")
    return v


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--records", action="store_true", help="逐项核对既有记录，避免重复执行 216 题")
    args = p.parse_args()
    dst = args.out.resolve()
    if dst.is_relative_to(EVIDENCE.resolve()):
        p.error("请选择发布证据以外的新输出目录")
    dst.mkdir(parents=True, exist_ok=True)
    base = EVIDENCE if args.records else dst
    proof = dict(
        mode="record audit" if args.records else "fresh run",
        platform=platform.platform(),
        python=platform.python_version(),
        gates={},
    )

    def dump():
        (dst / "verification.json").write_text(
            json.dumps(proof, ensure_ascii=False, indent=2) + "\n"
        )

    for i in range(7):
        k = f"G{i}"
        entry = proof["gates"][k] = {}
        entry["evidence"] = (
            "verification.json"
            if i == 0
            else ("demo & dev / summary.json" if i == 2 else "native/native.json")
        )
        entry["command"] = (
            "python scripts/verify_v11.py (snapshot & Git)"
            if i == 0 and (ROOT / ".git").exists()
            else "python scripts/verify_v11.py (snapshot)"
            if i == 0
            else [
                "python integrations/pic_core_v11/verify_public.py --suite " + s + " --out " + s
                for s in ("demo", "dev")
            ]
            if i == 2
            else "python -I packages/pic_core/tests/validate_native.py --inputs examples/pic_core_r1 --out native"
        )
        try:
            if i == 0:
                evidence = check_frozen()
                if args.records:
                    for line in (EVIDENCE / "evidence.sha256").read_text().splitlines():
                        h, path = line.split("  ", 1)
                        require(sha(ROOT / path) == h, path)
            elif i == 2:
                run([Path(__file__).with_name("check_bundle.py")])
                if not args.records:
                    for suite in ("demo", "dev"):
                        run([ADAPTER, "--suite", suite, "--out", dst / suite])
                evidence = check_compat(base)
            else:
                if i == 1 and not args.records:
                    run([VALIDATE, "--inputs", EXAMPLES, "--out", dst / "native"])
                evidence = native(k, base)
            entry.update(state="PASS", result=evidence)
        except (ModuleNotFoundError, FileNotFoundError, metadata.PackageNotFoundError) as e:
            entry.update(state="BLOCKED", reason=str(e))
        except Exception as e:
            entry.update(state="FAIL", reason=str(e))
        print(k, entry["state"], entry.get("reason", ""), flush=True)
        dump()
    return int(any(x["state"] != "PASS" for x in proof["gates"].values()))


if __name__ == "__main__":
    raise SystemExit(main())
