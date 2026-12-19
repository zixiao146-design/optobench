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
import time
import shlex
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from frozen import ROOT, sha, require, run as check_frozen  # noqa: E402


EVIDENCE = ROOT / "artifacts/pic_core_r1_records"
WHEEL_DIR = ROOT / "artifacts/pic_core_r1_1/wheels"
PACKAGE = ROOT / "packages/pic_core"
ADAPTER = ROOT / "integrations/pic_core_v11/verify_public.py"
VALIDATE = PACKAGE / "tests/validate_native.py"
EXAMPLES = ROOT / "examples/pic_core_r1"


def read(p):
    return json.loads(p.read_text())


def rows(file):
    with file.open(newline="") as f:
        return list(csv.DictReader(f))


def run(args, log):
    with tempfile.TemporaryDirectory() as empty:
        env = {
            **os.environ,
            "OPTOBENCH_V11_HOME": empty,
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        env.pop("PYTHONPATH", None)
        start = time.perf_counter()
        r = subprocess.run([sys.executable, "-I", *args], env=env, cwd=empty)
        log.append(
            dict(
                command=list(map(str, r.args)),
                exit_code=r.returncode,
                cwd="empty temporary directory",
                seconds=time.perf_counter() - start,
            )
        )
        require(r.returncode == 0, f"{Path(args[0]).name} exit {r.returncode}")


def check_install(processes):
    import pic_core

    require(util.find_spec("optobench") is None, "use a dedicated pic-core venv")
    require("site-packages" in Path(pic_core.__file__).parts, "wheel required")
    require(
        Path(pic_core.__file__).is_relative_to(sys.prefix)
        and pic_core.__version__ == "1.0.1",
        "explicit 1.0.1 wheel install required",
    )
    packages = rows(PACKAGE / "wheels.csv")
    locked = (PACKAGE / "requirements.lock").read_text().splitlines()
    require(len(packages) == len({p["name"] for p in packages}) == 40, "wheel count")
    require(
        [f"{p['name']}=={p['version']} --hash=sha256:{p['sha256']}" for p in packages]
        == [line for line in locked if line and not line.startswith("#")],
        "lock inventory",
    )
    installed_hashes = {}

    for r in packages:
        require(metadata.version(r["name"]) == r["version"], r["name"])
    (wheel,) = [x for x in packages if x["name"] == "pic-core"]
    file = WHEEL_DIR / wheel["wheel"]
    require(sha(file) == wheel["sha256"], "wheel digest")
    with zipfile.ZipFile(file) as z:
        source_files = sorted((PACKAGE / "src/pic_core").glob("*.py"))
        names = {p.name for p in source_files}
        require(
            names
            == {p.name for p in Path(pic_core.__file__).parent.glob("*.py")}
            == {
                Path(n).name
                for n in z.namelist()
                if n.startswith("pic_core/") and n.endswith(".py")
            },
            "installed source file set",
        )
        for path in source_files:
            installed = Path(pic_core.__file__).with_name(path.name)
            installed_hashes[path.name] = sha(installed)
            require(
                path.read_bytes()
                == installed.read_bytes()
                == z.read("pic_core/" + path.name),
                path.name,
            )
    run(["-m", "pip", "check"], processes)
    return dict(
        locked_wheels=len(packages),
        wheel_sha256=sha(file),
        installed_sha256=installed_hashes,
        imported=str(Path(pic_core.__file__).resolve()),
    )


def check_compat(base):
    import record_checks as semantic

    results = {}
    ids = set()
    for s, n in (("demo", 24), ("dev", 192)):
        root = base / s
        summary = read(root / "summary.json")
        table = rows(root / "questions.csv")
        records = [
            json.loads(x) for x in (root / "sidecar.jsonl").read_text().splitlines()
        ]
        require(
            summary["field_columns"]
            == ["port_index", "actual_re", "actual_im", "reference_re", "reference_im"]
            and summary["core"] == "1.0.1"
            and summary["suite"] == s,
            "V1 格式",
        )
        for trace in records:
            semantic.comparisons(trace)
        scored = [r for r in records if r["operation"] != "check"]
        require(
            len(records) - len(scored)
            == summary["extra_interface_checks"]
            == (2 if s == "demo" else 0),
            "check",
        )
        require(
            summary["passed"] == summary["n"] == len(scored) == len(table) == n,
            "coverage",
        )
        require(
            summary["tool_timeout_s"] == 2
            and summary["atol"] == 1e-12
            and summary["rtol"] == 1e-10,
            "limits",
        )
        require(
            summary["operations"] == dict(forward=n // 3, test=n // 3, design=n // 3),
            "task cells",
        )
        require(
            set(summary["measured_models_including_checks"])
            == {"mzi", "single", "neighbor", "split"},
            "model coverage",
        )
        for r, t in zip(table, scored, strict=True):
            require(
                r["id"] == t["id"] and r["id"] not in ids and r["passes"] == "1", "ID"
            )
            ids.add(r["id"])
            require(
                r["action"] == t["operation"]
                and t["work"]["evaluations"] == int(r["old_units"]),
                "work",
            )
            require(
                t["probes"] == int(r["probes"]) == len(t["calls"]) > 0, "probe count"
            )
            require(
                all(
                    x["model"] == r["device"] + "_phase"
                    and x["cost"]["backend_evaluations"] == 1
                    and x["ports"]
                    == (["through"] if r["device"] == "ring" else ["out0", "out1"])
                    for x in t["calls"]
                ),
                "dispatch",
            )
            require(
                sum(c["cost"]["samples"] for c in t["calls"]) == int(r["samples"]),
                "samples",
            )
            require(
                float(r["max_scaled_error"]) == t["max_scaled_error"]
                and int(r["comparisons"]) == t["measurements"],
                "V1 题级汇总",
            )
            for k in ("complex", "real", "imag", "power"):
                require(float(r[k]) == t["max_abs"][k], "trace metric")
        require(
            summary["max_scaled_error"] == max(t["max_scaled_error"] for t in scored)
            and set(summary["max_abs"]) == {"complex", "real", "imag", "power"},
            "V1 套件级汇总",
        )
        require(
            set(summary["totals"])
            == {"probes", "samples", "old_units", "comparisons", "inverse"},
            "V1 费用分项",
        )
        for key in summary["totals"]:
            require(sum(int(r[key]) for r in table) == summary["totals"][key], "total")
        for k, v in summary["max_abs"].items():
            require(v == max(float(r[k]) for r in table), "maxima")
        results[s] = {
            k: summary[k]
            for k in (
                "n",
                "passed",
                "totals",
                "max_abs",
                "max_scaled_error",
                "extra_interface_checks",
            )
        }
    return results


def native(k, base, install=None):
    import record_checks as semantic
    import numpy as np

    root = base / "native"
    r = read(root / "native.json")[k]
    require(r["state"] == "PASS", r)
    v = r["evidence"]
    if k == "G1":
        require(install and v["versions"]["pic-core"] == "1.0.1", "installed wheel")
        require(
            v["isolated"]
            and not v["optobench"]
            and v["through_points"] == 101
            and v["x64"],
            "scope",
        )
        return {**v, **install}
    if k == "G3":
        semantic.ring_table(root, v)
        table = rows(root / "ring.csv")
        saved = read(root / "ring.json")
        require(
            len(table) == 101 and saved["cost"]["wavelength_samples"] == 101,
            "wavelength count",
        )
        c = saved["quantities"]["complex"]
        for i, row in enumerate(table):
            z = complex(c["real"][i][0][0], c["imag"][i][0][0])
            require(z == complex(float(row["real"]), float(row["imag"])), "ring data")
            require(
                abs(z - complex(float(row["ref_real"]), float(row["ref_imag"])))
                <= 1e-10,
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
        require(
            v["asymmetric_fixture"] and v["backend"] == "filipsson_gunnar", "format"
        )
        table = rows(root / "scattering.csv")
        require(len(table) == 160, "S matrix count")
        for regime, file in (("lossy", "mzi.json"), ("lossless", "lossless.json")):
            doc = read(root / file)
            norm, s, power = semantic.result(doc, "sax_mzi")
            require(
                norm["sweep"]["values"]
                == [float(str(k) + "e-9") for k in range(1530, 1580, 10)],
                "matrix grid",
            )
            require(norm["netlist"] == read(root / "netlist.json"), "netlist")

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
                require(
                    s[ix] == complex(float(row["real"]), float(row["imag"])),
                    "matrix entry",
                )
                require(
                    np.isnan(ref[ix])
                    and float(row["wavelength_nm"]) == 1530 + 10 * ix[0],
                    "matrix index",
                )
                ref[ix] = complex(float(row["ref_real"]), float(row["ref_imag"]))
                semantic.close(float(row["power"]), power[ix], 1e-14, "V3 矩阵功率")
                semantic.close(
                    float(row["abs_error"]), abs(s[ix] - ref[ix]), 1e-14, "V3 矩阵误差"
                )
            require(
                np.max(abs(s - ref)) <= 1e-10
                and np.max(abs(s - s.transpose(0, 2, 1))) <= 1e-10,
                "S",
            )
            require(
                np.max(np.linalg.svd(s, compute_uv=False)) <= 1 + 1e-10, "passivity"
            )
            if regime == "lossless":
                require(
                    np.max(abs(s.conj().transpose(0, 2, 1) @ s - np.eye(4))) <= 1e-10,
                    "unity",
                )
    if k == "G5":
        semantic.gradient(root, v)
    if k == "G6":
        semantic.rejections(root, v)
        require(
            len(set(v["input_identities"])) == 4 and len(set(v["models"])) == 2,
            "identity",
        )
        require(v["json_round_trip"] and v["port_permutation"], "format checks")
    return v


GATES = tuple(f"G{i}" for i in range(7))
CHECKS = (
    "核对 v1.1 ZIP、140 项与旧公开测试。有 .git 时同时检查祖先与原资产。",
    "安装文件、锁、wheel 与源文件逐字节核对并检查原生环境。",
    "公开协议导入，按端口逐点重算混合容差和计数。最终判分仅在生产时执行。",
    "核对环与传播臂的复场、功率及逐点独立参考，检查单位、色散和极限摘要。",
    "从两组完整复数矩阵复算互易、被动性与无损幺正性，核对网表与参考。",
    "按命名端口、波长和参数复算目标、解析导数、差分、误差和 CSV。",
    "逐例核对状态、数值许可、Decimal 记录和 90/120 位独立参考。",
)


def inputs():
    files = [
        PACKAGE / name for name in ("pyproject.toml", "requirements.lock", "wheels.csv")
    ]
    files.append(ROOT / "docs/pic_core_r1_1/plan.md")
    for directory, pattern in [
        (PACKAGE / "src/pic_core", "*.py"),
        (PACKAGE / "tests", "*.py"),
        (PACKAGE / "tests", "*.json"),
        (ADAPTER.parent, "*.py"),
        (EXAMPLES, "*.json"),
        (WHEEL_DIR, "*.whl"),
    ]:
        files.extend(directory.glob(pattern))
    files.extend(
        Path(__file__).with_name(name + ".py")
        for name in [
            "verify_r1",
            "record_checks",
            "probe_records",
            "probe_portability",
            "check_bundle",
            "frozen",
        ]
    )
    return {str(f.relative_to(ROOT)): sha(f) for f in sorted(files)}


def data_files(base):
    return {
        str(f.relative_to(base)): sha(f)
        for d in ("demo", "dev", "native")
        for f in sorted((base / d).glob("*"))
        if f.is_file()
    }


def save(dst, doc):
    part = dst.with_suffix(".tmp")
    part.write_text(
        json.dumps(doc, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    part.replace(dst)


def producer(source):
    manifest = (source / "manifest.sha256").read_text().splitlines()
    stored = read(source / "verification.json")
    hashes = data_files(source)
    expected = {**hashes, "verification.json": sha(source / "verification.json")}
    require(
        manifest == [f"{expected[k]}  {k}" for k in sorted(expected)],
        "fresh evidence manifest",
    )
    require(
        stored["mode"] == "fresh"
        and stored["exit_code"] == 0
        and tuple(stored["gates"]) == GATES
        and all(x["state"] == "PASS" for x in stored["gates"].values()),
        "missing or unsuccessful producer",
    )
    require(
        stored["inputs"] == inputs() and stored["evidence"] == hashes, "fresh binding"
    )
    require(
        stored["executed_backend"]
        and len(stored["production"]) == 3
        and all(r["exit_code"] == 0 for r in stored["production"]),
        "producer execution",
    )
    return stored


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--records", action="store_true")
    parser.add_argument(
        "--source", type=Path, help="已保存的 fresh 目录，仅配合 --records"
    )
    args = parser.parse_args()
    if args.source and not args.records:
        parser.error("--source requires --records")
    dst = args.out.resolve()
    base = (args.source or EVIDENCE / "fresh").resolve() if args.records else dst
    if dst.exists() or (args.records and dst.is_relative_to(base)):
        parser.error("请指定尚不存在且与原证据分离的目录")
    dst.mkdir(parents=True)
    start = time.perf_counter()
    command = shlex.join([sys.executable, *sys.orig_argv[1:]])
    proof = dict(
        schema="pic-core-1.0.1",
        mode="records" if args.records else "fresh",
        started=time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        platform=platform.platform(),
        python=platform.python_version(),
        audit_command=command,
        cwd=os.getcwd(),
        producer_command=None if args.records else command,
        executed_backend=False,
        production=[],
        audit_processes=[],
        gates={},
        evidence_root=str(base),
        exit_code=None,
    )
    prior = None
    native_cmd = [VALIDATE, "--inputs", EXAMPLES, "--out", base / "native"]
    compat_cmds = [[ADAPTER, "--suite", s, "--out", base / s] for s in ("demo", "dev")]
    for i, k in enumerate(GATES):
        timer = time.perf_counter()
        entry = proof["gates"][k] = dict(
            audit_command=command,
            checks=CHECKS[i],
            producer_command=None,
            producer_executed=False,
        )
        try:
            if i == 0:
                proof["inputs"] = inputs()
                if args.records:
                    prior = producer(base)
                    proof.update(
                        producer_command=prior["producer_command"],
                        producer_receipt_sha256=sha(base / "verification.json"),
                        manifest_sha256=sha(base / "manifest.sha256"),
                        evidence=prior["evidence"],
                    )
                result = check_frozen(proof["audit_processes"])
            else:
                if args.records and not prior:
                    raise FileNotFoundError("无法确认 fresh 证据绑定")
                if i > 1 and proof["gates"]["G1"]["state"] != "PASS":
                    raise FileNotFoundError("未通过安装件核对")
                if i == 1:
                    install = check_install(proof["audit_processes"])
                if i == 2:
                    run(
                        [Path(__file__).with_name("check_bundle.py")],
                        proof["audit_processes"],
                    )
                commands = compat_cmds if i == 2 else [native_cmd]
                entry["producer_command"] = (
                    prior["gates"][k]["producer_command"]
                    if args.records
                    else [
                        shlex.join([sys.executable, "-I", *map(str, c)])
                        for c in commands
                    ]
                )
                if not args.records and i in (1, 2):
                    entry["producer_executed"] = True
                    for c in commands:
                        run(c, proof["production"])
                    proof["executed_backend"] = True
                if not args.records and i >= 3:
                    entry["producer_executed"] = True
                    entry["shared_production"] = "G1"
                result = check_compat(base) if i == 2 else native(k, base, install)
                if args.records:
                    old = prior["gates"][k]["result"]
                    if i == 1:
                        old = {**old, "imported": install["imported"]}
                    require(old == result, k + " 当前复算与生产收据不一致")
            entry.update(state="PASS", result=result)
        except (ImportError, FileNotFoundError, metadata.PackageNotFoundError) as exc:
            entry.update(state="BLOCKED", reason=str(exc))
        except Exception as exc:
            entry.update(state="FAIL", reason=f"{type(exc).__name__}: {exc}")
        entry["seconds"] = time.perf_counter() - timer
        print(k, entry["state"], entry.get("reason", ""), flush=True)
        save(dst / "verification.json", proof)
    proof["exit_code"] = int(any(x["state"] != "PASS" for x in proof["gates"].values()))
    if not args.records:
        proof["evidence"] = data_files(dst)
    proof["seconds"] = time.perf_counter() - start
    save(dst / "verification.json", proof)
    if not args.records:
        sig = {**proof["evidence"], "verification.json": sha(dst / "verification.json")}
        (dst / "manifest.sha256").write_text(
            "".join(f"{sig[k]}  {k}\n" for k in sorted(sig))
        )
    return proof["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
