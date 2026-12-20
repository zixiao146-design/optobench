"""Offline macOS 3.13 acceptance from the final ZIP. No model calls."""

import hashlib, os, sys, tempfile, time, subprocess, zipfile, json, platform, resource, datetime
from pathlib import Path


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify(man, d):
    count = 0
    for line in man.read_text().splitlines():
        h, name = line.split("  ", 1)
        path = d / name
        assert (
            path.resolve().is_relative_to(d.resolve())
            and not path.is_symlink()
            and sha(path) == h
        ), name
        count += 1
    return count


def check(main, receipt):
    if not __debug__:
        raise RuntimeError("请不要用 -O 跳过校验")
    main = main.resolve()
    folder = main.parent
    dest = receipt.resolve()
    assert not dest.exists()
    meta = dict(
        platform=platform.platform(),
        python=sys.version,
        start=datetime.datetime.now().astimezone().isoformat(),
        exit="INCOMPLETE",
        generated=0,
        steps=[],
    )
    start = time.perf_counter()
    try:
        assert platform.system() == "Darwin" and sys.version_info[:2] == (3, 13)
        manifest = main.with_suffix(".sha256")
        assert verify(manifest, folder) == 3
        meta["artifacts"] = manifest.read_text().splitlines()
        files = [folder / line.split("  ", 1)[1] for line in meta["artifacts"]]
        assert (
            main == files[0]
            and sha(files[2])
            == "65045d3213c5f26023810b5294405957e038268a01415b3fa08fbd3e4d93f9d0"
        )
        with tempfile.TemporaryDirectory(prefix="ob-pic-r3-check-") as tmp:
            tmp = Path(tmp).resolve()
            for arch in files:
                with zipfile.ZipFile(arch) as z:
                    for n in z.namelist():
                        assert (tmp / n).resolve().is_relative_to(tmp) and not (
                            tmp / n
                        ).exists()
                        z.extract(n, tmp)
            root = tmp / "OptoBench-PIC-Core-R3-rev1"
            wheelhouse = tmp / "PIC-Core-R1-rev1-wheels-macos-arm64-cp313"
            meta["files"] = verify(root / "SHA256SUMS.txt", root)
            meta["dependencies"] = verify(wheelhouse / "SHA256SUMS.txt", wheelhouse)
            meta["version"] = json.loads((root / "release.json").read_text())
            assert meta["version"]["commit"][:9] in main.stem
            import re

            links = []
            for module in [
                root / "README.md",
                *(root / "docs/pic_core_r3_rev1").glob("*.md"),
            ]:
                for target in re.findall(r"\]\(([^)]+)\)", module.read_text()):
                    if "://" not in target:
                        linked = (module.parent / target).resolve()
                        assert linked.is_relative_to(root) and linked.is_file(), (
                            module,
                            target,
                        )
                        links.append(str(linked.relative_to(root)))
            meta["document_links"] = links
            assert len(links) >= 10
            assert (
                sha(root / "artifacts/pic_core_r3_rev1/freeze.json")
                == "63bfbfa69483ee6f5cb93112eceef95891fd769f1bbc9fdfe98673992f74f52e"
            )
            assert (
                meta["version"]["protocol"]
                == "7560c13d7142cc7aeb3933fd3c55ce3a5e47c6c4"
            )
            env = {
                k: v
                for k, v in os.environ.items()
                if k in ("HOME", "LANG", "PATH", "TMPDIR", "USER", "LC_CTYPE")
            }
            env.update(
                OMP_NUM_THREADS="1",
                VECLIB_MAXIMUM_THREADS="1",
                OPENBLAS_NUM_THREADS="1",
                JAX_PLATFORMS="cpu",
                JAX_ENABLE_X64="true",
                PIP_NO_INDEX="1",
                PIP_DISABLE_PIP_VERSION_CHECK="1",
            )
            py = tmp / "env/bin/python"

            def run(*args):
                t = time.perf_counter()
                result = subprocess.run(
                    [
                        "sandbox-exec",
                        "-p",
                        '(version 1)(allow default)(deny network*)(deny file-read* file-write* (regex #"/[.]optobench-private/"))',
                        *map(str, args),
                    ],
                    env=env,
                    cwd=root,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                )
                item = dict(
                    argv=list(map(str, args)),
                    status=result.returncode,
                    seconds=time.perf_counter() - t,
                    stdout=result.stdout,
                    stderr=result.stderr,
                )
                meta["steps"].append(item)
                print(
                    args[-1], result.returncode, round(item["seconds"], 2), flush=True
                )
                if result.returncode:
                    print(result.stderr[-1800:])
                    raise RuntimeError(args)

            run(sys.executable, "-I", "-m", "venv", tmp / "env")
            run(
                py,
                "-I",
                "-m",
                "pip",
                "install",
                "--no-index",
                "--require-hashes",
                "--find-links",
                wheelhouse,
                "--find-links",
                "artifacts/pic_core_r3/wheels",
                "--find-links",
                "artifacts/pic_core_r3_rev1/wheels",
                "-r",
                "packages/pic_models/requirements.lock",
            )
            run(py, "-I", "-m", "pip", "check")
            run(
                py,
                "-I",
                "-c",
                """import pic_models,pic_core,sys,numpy,scipy,jax,sax,importlib.metadata as m
from pathlib import Path
s=Path(pic_models.__file__).parent
for lib in [pic_core,pic_models,numpy,scipy,jax,sax]:
 print(lib.__name__,lib.__file__,m.version(lib.__name__))
 assert Path(lib.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
assert m.version('pic-models')=='3.1.0' and m.version('pic-core')=='1.0.1'
d=Path('packages/pic_models/src/pic_models')
for q in d.rglob('*'):
 if q.is_file(): assert (s/q.relative_to(d)).read_bytes()==q.read_bytes()
print(jax.devices())""",
            )
            run(py, "-I", "tools/pic_core_r3/test_r3.py")
            run(py, "-I", "tools/pic_core_r3_rev1/tests.py")

            def cli(*args):
                run(py, "-I", "-m", "pic_models.rev1", *args)

            cli("identity", "--out", tmp / "installed")
            run(py, "-I", "-m", "pic_models.r3", "demo", "--out", tmp / "demo")
            run(py, "-I", "-m", "pic_models.r3", "check", "--out", tmp / "mutants")
            cli("inspect", "3f6b5df8d1c6223cab4f0478")
            example = json.loads(meta["steps"][-1]["stdout"])
            assert (
                example["score"]["intent"] == "accept"
                and example["score"]["protected"] == "uncertain"
            )
            assert not example["client"]["views"][-1]["packet"]["feasible"]
            cli("sample", "--out", tmp / "sample")
            cli("resume", "--out", tmp / "sample")
            cli("cascades", "--out", tmp / "networks")
            cli("retrospective", "--out", tmp / "retrospective")
            cli("all", "--numeric-only", "--out", tmp / "all")
            run(py, "-I", "tools/pic_core_r3_rev1/analysis.py", tmp / "analysis")
            meta["recount"] = {}
            for name in [
                "counts.json",
                "guard.csv",
                "unknown.csv",
                "review_cases.csv",
                "gemma.csv",
            ]:
                derived = tmp / "analysis" / name
                assert sha(derived) == sha(
                    root / "artifacts/pic_core_r3_rev1/analysis" / name
                )
                meta["recount"][name] = sha(derived)
            # JSON is supplied externally and is not one of the frozen IDs.
            for name in ["double1", "hybrid0"]:
                v = json.loads(
                    (
                        root / "artifacts/pic_core_r3_rev1/specs/new" / (name + ".json")
                    ).read_text()
                )
                v["spec"].update(center_nm=v["spec"]["center_nm"] + 0.03, minimum=0.21)
                path = tmp / (name + ".json")
                path.write_text(json.dumps(v))
                cli("cascade", "--input", path, "--out", tmp / name)
                cli("verify", "--directory", tmp / name)
                meta[name] = json.loads((tmp / name / "verification.json").read_text())
                assert meta[name]["verdict"] == "MEETS"
            for p in [
                "all/legacy/verification.json",
                "all/revision/verification.json",
                "installed/identity.json",
                "sample/receipt.json",
                "demo/networks/verification.json",
                "mutants/tests.json",
            ]:
                meta[p] = json.loads((tmp / p).read_text())
            old, new = (
                meta["all/legacy/verification.json"],
                meta["all/revision/verification.json"],
            )
            assert (
                old["count"] == new["count"] == 3984
                and old["real"]["spectra"] == 97
                and len(old["tables"]) == 11
            )
            assert (
                old["generated"] == new["generated"] == 0 and not new["solver_imports"]
            )
            assert (
                meta["sample/receipt.json"]["count"] == 24
                and meta["sample/receipt.json"]["requests"] == 0
            )
            assert len(meta["mutants/tests.json"]["rejected"]) == 72
            assert meta["demo/networks/verification.json"]["matrix_entries"] == 38808
            assert meta["installed/identity.json"]["original_sources"] == 49
            for p in [
                "networks/cascade.csv",
                "retrospective/devices.csv",
                "retrospective/summary.csv",
            ]:
                meta[p] = (tmp / p).read_text().splitlines()
            assert (
                len(meta["networks/cascade.csv"]) == 25
                and len(meta["retrospective/devices.csv"]) == 211
            )
            import csv

            def values(path):
                return list(csv.DictReader(path.open()))

            fresh = values(tmp / "retrospective/devices.csv")
            frozen = values(
                root / "artifacts/pic_core_r3_rev1/retrospective_baselines/devices.csv"
            )
            for actual, expected in zip(fresh, frozen, strict=True):
                for k in ("id", "method", "paid", "scored", "status"):
                    assert actual[k] == expected[k], k
                for k in ("rmse", "worst"):
                    assert abs(float(actual[k]) - float(expected[k])) <= 3.0e-8, k
            assert verify(root / "SHA256SUMS.txt", root) == meta["files"]
            assert (
                verify(wheelhouse / "SHA256SUMS.txt", wheelhouse)
                == meta["dependencies"]
            )
            meta["exit"] = 0
    finally:
        meta.update(
            elapsed=time.perf_counter() - start,
            peak_child_rss_bytes=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
        )
        with dest.open("x") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
        print(dest, sha(dest))


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]))
