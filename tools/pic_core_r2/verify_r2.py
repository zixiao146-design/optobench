"""R2: fresh produces data. Records independently checks the published arrays."""

import argparse
import hashlib
import importlib.metadata as md
import importlib.util
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit as a  # noqa: E402
import probes  # noqa: E402

ROOT = a.ROOT
ART = ROOT / "artifacts/pic_core_r2"
BASE = "ddd70342460626aa071301432963fcc9f65b6e27"
R1 = "OptoBench-PIC-Core-R1-records-ddd703424"
DEPS = "OptoBench-PIC-Core-R1-rev1-wheels-macos-arm64-cp313-89fd9ac29.zip"
CORE = "artifacts/pic_core_r1_1/wheels/pic_core-1.0.1-py3-none-any.whl"
WHEEL = "artifacts/pic_core_r2/wheels/pic_models-2.0.0-py3-none-any.whl"
EXPECTED = {
    R1 + ".zip": "be6e3adfb803e4534f82f5bbfb9af22067c380e5c9da706ed291ec5335fa68aa",
    DEPS: "65045d3213c5f26023810b5294405957e038268a01415b3fa08fbd3e4d93f9d0",
    CORE: "78cb6da82a61a880ba627ad46af940a142888ac72b0339ca63443a67f83595b7",
    "OptoBench-v1.1-82dbbf718.zip": "3746d8a35b66638c7e558e491ad289459b6caebf22a54840e1f4855258022fbb",
}


def dump(p, v):
    part = p.with_suffix(".tmp")
    part.write_text(json.dumps(v, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    part.replace(p)


def hashes(base):
    return {
        str(p.relative_to(base)): a.sha(p)
        for p in sorted(base.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts
    }


def identity():
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

    old = ROOT / "baseline" / (R1 + ".zip")
    if not old.exists():
        old = ROOT.parent / (R1 + ".zip")
    for f in (old, ROOT.parent / DEPS, ROOT / CORE):
        a.demand(
            a.sha(f) == EXPECTED[CORE if f.name.endswith(".whl") else f.name], f.name
        )
    v = "OptoBench-v1.1-82dbbf718.zip"
    with ZipFile(old) as z:
        a.demand(
            hashlib.sha256(z.read(R1 + "/legacy/" + v)).hexdigest() == EXPECTED[v],
            "v1.1",
        )
        a.demand(
            a.read(ROOT / "packages/pic_models/src/pic_models/data/model.json")[
                "version"
            ]
            == "2.0.0",
            "model contract",
        )
    state = "unpacked archive"
    if (ROOT / ".git").exists():
        git("merge-base", "--is-ancestor", BASE, "HEAD")
        git("diff", "--exit-code", "--no-renames", "--diff-filter=DMRTUXB", BASE, "--")
        a.demand(a.sha(ROOT.parent / v) == EXPECTED[v], "sibling v1.1")
        allowed = (
            "artifacts/pic_core_r2/",
            "docs/pic_core_r2/",
            "packages/pic_models/",
            "tools/pic_core_r2/",
            "examples/pic_core_r2/",
        )
        for p in (
            git("diff", "--name-only", BASE, "--")
            + "\n"
            + git("ls-files", "--others", "--exclude-standard")
        ).splitlines():
            a.demand(not p or p.startswith(allowed), p)
        state = dict(
            head=git("rev-parse", "HEAD"), branch=git("branch", "--show-current")
        )
    pr = a.read(a.PROTOCOL)
    a.demand(
        a.sha(a.PROTOCOL)
        == "a85cc7d6f2b2aea2f75f62d610a1dc47c83c19e6dcbd4bc558a7dd67e42b73b4",
        "frozen protocol",
    )
    for p, h in {
        **pr["inputs"],
        "files.json": pr["index_sha256"],
        "eligibility.json": pr["eligibility_sha256"],
    }.items():
        a.demand(a.sha(a.DATA / p) == h, p)
    return dict(
        base=BASE, git=state, baseline=EXPECTED, preregistration=a.sha(a.PROTOCOL)
    )


def install():
    lock = ROOT / "packages/pic_models/requirements.lock"
    versions = {}
    for line in lock.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        package, checksum = line.split(" --hash=sha256:")
        name, version = package.split("==")
        a.demand(md.version(name) == version, name)
        versions[name] = version
        if name in ("pic-core", "pic-models"):
            a.demand(
                a.sha(ROOT / (CORE if name == "pic-core" else WHEEL)) == checksum,
                "wheel lock",
            )
    a.demand(len(versions) == 41, "dependency count")
    locations = {}
    for name, wheel in [("pic_core", CORE), ("pic_models", WHEEL)]:
        path = Path(importlib.util.find_spec(name).origin).resolve().parent
        a.demand(
            path.is_relative_to(Path(sys.prefix).resolve())
            and "site-packages" in path.parts,
            "import source",
        )
        locations[name] = str(path)
        with ZipFile(ROOT / wheel) as z:
            expected = {
                n
                for n in z.namelist()
                if n.startswith(name + "/") and not n.endswith("/")
            }
            actual = {name + "/" + f for f in hashes(path)}
            a.demand(actual == expected, "installed file list")
            for n in expected:
                data = z.read(n)
                a.demand((path.parent / n).read_bytes() == data, n)
                if name == "pic_models":
                    a.demand(
                        (a.DATA.parent.parent / n).read_bytes() == data, "source " + n
                    )
    subprocess.run([sys.executable, "-I", "-m", "pip", "check"], check=True)
    return dict(location=locations, versions=versions, pip_check=0)


def regression():
    p = ART / "r1"
    fresh = a.read(p / "fresh/verification.json")
    check = a.read(p / "records/verification.json")
    for r, mode in [(fresh, "fresh"), (check, "records")]:
        a.demand(
            r["exit_code"] == 0
            and r["mode"] == mode
            and r["executed_backend"] == (mode == "fresh")
            and list(r["gates"]) == ["G" + str(i) for i in range(7)]
            and all(g["state"] == "PASS" for g in r["gates"].values()),
            "R1 receipts",
        )
    a.demand(
        check["producer_receipt_sha256"] == a.sha(p / "fresh/verification.json")
        and check["manifest_sha256"] == a.sha(p / "fresh/manifest.sha256"),
        "R1 binding",
    )
    for file, h in fresh["evidence"].items():
        a.demand(a.sha(p / "fresh" / file) == h, file)
    for suite, n in [("demo", 24), ("dev", 192)]:
        summary = a.read(p / "fresh" / suite / "summary.json")
        a.demand(
            summary["n"] == summary["passed"] == n and summary["max_scaled_error"] <= 1,
            "compatibility",
        )
    d = a.read(p / "fresh/native/targeted.json")
    a.demand(
        len(d["contexts"]) == 4
        and len(d["precision"]) == 10
        and d["cli"]["exit_code"] == 4
        and d["restored"],
        "R1 D1 D2",
    )
    m = a.read(p / "mutations/probes.json")
    ctrl = a.read(p / "portability/portability.json")
    a.demand(
        m["checks"] == len(m["rejections"]) == 17
        and all(x["rejected"] for x in m["rejections"])
        and ctrl["controls"]["five_budgets_rejected"]
        and ctrl["controls"]["half_budget_accepted"],
        "R1 mutations",
    )
    return dict(
        demo=24,
        dev=192,
        contexts=4,
        precision=10,
        rejections=17,
        mode="verified original archived rerun; no new R1 production in R2 command",
    )


def bindings():
    files = [
        a.PROTOCOL,
        ROOT / WHEEL,
        ROOT / "packages/pic_models/requirements.lock",
        ROOT / "examples/pic_core_r2/public_sample.json",
    ]
    files += [HERE / n for n in ["verify_r2.py", "audit.py", "probes.py"]]
    files += list(a.DATA.parent.glob("*.py"))
    return {
        **{str(f.relative_to(ROOT)): a.sha(f) for f in sorted(files)},
        "r1_runs": hashes(ART / "r1"),
    }


def tally(root):
    external = [
        a.read(root / "external" / (k + ".json")) for k in ["mzi", "lossless", "probe"]
    ]
    synthetic = a.read(root / "synthetic/ring.json")
    p = a.read(root / "measured/predictions.json")
    return dict(
        sax_calls=sum(k["backend_calls"] for k in external),
        leaf_executions=sum(k["leaf_calls"] for k in external),
        sax_ad=1,
        central_endpoints=4,
        r1_beta_ad=p["r1_beta_derivatives"],
        exact_calibrations=p["fit"]["solves"],
        synthetic_forward=1,
        synthetic_fits=len(synthetic["fits"]),
        residual_calls=sum(r["actual_calls"] for r in synthetic["fits"]),
        compute_seconds=a.read(root / "execution.json")["seconds"],
    )


def execute(out, source):
    start = time.perf_counter()
    records = source is not None
    out.mkdir(parents=True)
    data = (source if records else out) / "data"
    r = dict(
        schema="R2-receipt-1",
        mode="records" if records else "fresh",
        command=sys.orig_argv,
        python=platform.python_version(),
        platform=platform.platform(),
        started=time.strftime("%FT%T%z"),
        production=[],
        backend_executed=False,
        gates={},
        exit_code=1,
    )

    def gate(key, value):
        r["gates"][key] = dict(status="PASS", result=value)

    try:
        gate("G0", identity())
        r["installed"] = install()
        r["inputs"] = bindings()
        if records:
            prev = a.read(source / "verification.json")
            a.demand(
                prev["mode"] == "fresh"
                and prev["exit_code"] == 0
                and prev["inputs"] == r["inputs"]
                and prev["backend_executed"]
                and len(prev["production"]) == 2
                and all(x["exit_code"] == 0 for x in prev["production"]),
                "producer binding",
            )
            r.update(
                producer_command=prev["command"],
                producer_sha256=a.sha(source / "verification.json"),
            )
        else:
            with tempfile.TemporaryDirectory() as temp:
                for cmd in [
                    ["-m", "pic_models", "fresh", "--out", str(data)],
                    [str(HERE / "probes.py"), str(data / "input_tests.json")],
                ]:
                    argv = [sys.executable, "-I", *cmd]
                    then = time.perf_counter()
                    code = subprocess.run(argv, cwd=temp).returncode
                    r["production"].append(
                        dict(
                            argv=argv,
                            seconds=time.perf_counter() - then,
                            exit_code=code,
                        )
                    )
                    a.demand(code == 0, "fresh production")
                    r["backend_executed"] = True
        gate("G1", a.sources(data / "instruments"))
        external = a.external(data / "external")
        gate("G2", external)
        tests = a.read(data / "input_tests.json")
        a.demand(
            len(tests["rejected"]) == 13
            and tests["same_si"]
            and all(t["reason"] for t in tests["rejected"]),
            "input limits",
        )
        gate(
            "G3",
            dict(
                rejections=len(tests["rejected"]),
                axis="asymmetric round trip",
                source="production probes plus recomputed fields",
            ),
        )
        gate(
            "G4",
            dict(ad=external["ad"], ring=a.ring(a.read(data / "synthetic/ring.json"))),
        )
        measured = a.study(data / "measured")
        r["B"] = dict(
            status="CONDITIONAL_EFFECTIVE_NG",
            groups=measured["calibration"],
            ng=measured["effective_ng"],
        )
        r["C"] = measured
        r["production_cost"] = tally(data)
        tests = probes.semantic(data)
        dump(out / "semantic.json", tests)
        gate(
            "G5",
            dict(rejected=len(tests["rejected"]), one_ulp=tests["one_ulp_accepted"]),
        )
        gate("G6", regression())
        r["outputs"] = hashes(data)
        if records:
            a.demand(
                prev["outputs"] == r["outputs"]
                and prev["production_cost"] == r["production_cost"],
                "immutable production",
            )
            a.demand(
                prev["B"] == r["B"]
                and prev["C"] == r["C"]
                and prev["gates"]["G5"] == r["gates"]["G5"],
                "claim binding",
            )
            a.demand(
                not any(
                    k in sys.modules for k in ["jax", "pic_models", "pic_core", "sax"]
                ),
                "records must not import solver",
            )
        r["A"] = "ENGINEERING_VERIFIED"
        r["exit_code"] = 0
    except Exception as exc:
        r["failure"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        r["wall_seconds"] = time.perf_counter() - start
        dump(out / "verification.json", r)
    print(r["mode"], r["A"], r["B"], r["C"], r["production_cost"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--fresh", action="store_true")
    mode.add_argument("--records", action="store_true")
    parser.add_argument("--source", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    src = (args.source or ART / "fresh").resolve() if args.records else None
    if (
        (args.source and args.fresh)
        or args.out.exists()
        or (src and args.out.resolve().is_relative_to(src))
    ):
        parser.error("select new output and use --source only for records")
    execute(args.out.resolve(), src)
