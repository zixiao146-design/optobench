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
            root = tmp / "OptoBench-PIC-Core-R3"
            wheelhouse = tmp / "PIC-Core-R1-rev1-wheels-macos-arm64-cp313"
            meta["files"] = verify(root / "SHA256SUMS.txt", root)
            meta["dependencies"] = verify(wheelhouse / "SHA256SUMS.txt", wheelhouse)
            meta["version"] = json.loads((root / "release.json").read_text())
            assert meta["version"]["commit"][:9] in main.stem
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
assert m.version('pic-models')=='3.0.0' and m.version('pic-core')=='1.0.1'
d=Path('packages/pic_models/src/pic_models')
for q in d.rglob('*'):
 if q.is_file(): assert (s/q.relative_to(d)).read_bytes()==q.read_bytes()
print(jax.devices())""",
            )
            run(py, "-I", "tools/pic_core_r3/test_r3.py")
            for cmd in [
                "qualify",
                "demo",
                "check",
                "run sample",
                "resume sample",
                "records",
            ]:
                key = cmd.split()[-1]
                run(py, "-I", "-m", "pic_models.r3", *cmd.split(), "--out", tmp / key)
            for key in [
                "records/verification.json",
                "sample/verified.json",
                "check/tests.json",
                "demo/networks/verification.json",
            ]:
                meta[key] = json.loads((tmp / key).read_text())
            assert (
                meta["records/verification.json"]["count"] == 3984
                and meta["sample/verified.json"]["count"] == 24
            )
            verified = meta["records/verification.json"]
            archived = json.loads(
                (root / "artifacts/pic_core_r3/review/cli.json").read_text()
            )
            for k in [
                "tally",
                "features",
                "requests",
                "logical",
                "count",
                "identity",
                "tables",
                "generated",
                "imports",
            ]:
                assert verified[k] == archived[k], k
            assert (
                len(verified["tables"]) == 11
                and verified["generated"] == 0
                and not verified["imports"]
            )
            assert (
                verified["real"]["spectra"] == 97
                and verified["real"]["registry"] == 115
            )
            assert meta["sample/verified.json"]["requests"] == 0
            tests = meta["check/tests.json"]
            expected = json.loads(
                (root / "artifacts/pic_core_r3/review/rejected.json").read_text()
            )
            assert len(tests["rejected"]) == 72 and tests["rejected"] == expected
            assert len(tests["derivatives"]["fit"]) == 32
            circuit = meta["demo/networks/verification.json"]
            assert circuit["matrix_entries"] == 38808 and len(circuit["cascades"]) == 8
            assert circuit["networks"] == 20 and circuit["endpoint_evaluations"] == 24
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
