"""核验两套不同的来源。只执行公开核验，永不写回旧工作树。"""

from pathlib import Path
import hashlib
import os
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile

BASE = "82dbbf718ac5308122a4d491b5593cfa25e564b0"
FREEZE = "561c2056873157456b76f397e7494386c447ce0d"
LEGACY = "OptoBench-v1.1-82dbbf718.zip"
ZIP_SHA = "3746d8a35b66638c7e558e491ad289459b6caebf22a54840e1f4855258022fbb"
ROOT = Path(__file__).resolve().parents[2]
ALLOWED = (
    "artifacts/pic_core_r1_records/",
    "docs/pic_core_r1_records/",
    "packages/pic_core/",
    "tools/pic_core_r1/",
    "docs/pic_core_r1/",
    "docs/pic_core_r1_1/",
    "artifacts/pic_core_r1_1/",
    "examples/pic_core_r1/",
    "artifacts/pic_core_r1/",
    "integrations/pic_core_v11/",
)


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode().strip()


def legacy_path():
    bundled = ROOT / "legacy" / LEGACY
    return bundled if bundled.exists() else ROOT.parent / LEGACY


def snapshot(target):
    z = legacy_path()
    require(sha(z) == ZIP_SHA, "原 ZIP 摘要改变")
    with ZipFile(z) as f:
        require(f.testzip() is None, "zip crc")
        f.extractall(target)
    old = Path(target) / z.stem
    rows = (old / "SHA256SUMS.txt").read_text().splitlines()
    manifest = {n: h for h, n in (r.split("  ", 1) for r in rows)}
    require(len(rows) == len(manifest) == 140, "原清单数量")
    require(
        {str(p.relative_to(old)) for p in old.rglob("*") if p.is_file()}
        == set(manifest) | {"SHA256SUMS.txt"},
        "发布文件列表",
    )
    for n, h in manifest.items():
        require(sha(old / n) == h, n)
    return old


def git_check():
    records_base = "89fd9ac29218c3a22c040cf85556f5c3cf1d98fe"
    git("merge-base", "--is-ancestor", records_base, "HEAD")
    git(
        "diff",
        "--exit-code",
        records_base,
        "--",
        "artifacts/pic_core_r1_1",
        "docs/pic_core_r1_1",
        "packages/pic_core",
        "integrations/pic_core_v11",
        "examples/pic_core_r1",
    )
    previous = "a83b173399017b496086233bc78d9a95b4dfec70"
    git("merge-base", "--is-ancestor", previous, "HEAD")
    git(
        "diff",
        "--exit-code",
        previous,
        "--",
        "docs/pic_core_r1",
        "artifacts/pic_core_r1",
    )
    git("merge-base", "--is-ancestor", FREEZE, BASE)
    git("merge-base", "--is-ancestor", BASE, "HEAD")
    git("diff", "--exit-code", "--no-renames", "--diff-filter=DMRTUXB", BASE, "--")
    additions = git(
        "diff", "--no-renames", "--name-only", "--diff-filter=A", BASE, "--"
    ).splitlines()
    additions += git("ls-files", "--others", "--exclude-standard").splitlines()
    for path in additions:
        require(path.startswith(ALLOWED), path)
    return {
        "git_base": BASE,
        "revision_base": previous,
        "records_base": records_base,
        "unchanged_tracked": len(
            git("ls-tree", "-r", "--name-only", BASE).splitlines()
        ),
        "unexpected_additions": 0,
        "changed_or_deleted": 0,
    }


def run(processes=None):
    with tempfile.TemporaryDirectory() as d:
        old = snapshot(d)
        env = {
            **os.environ,
            "OPTOBENCH_V11_HOME": str(Path(d) / "empty"),
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        Path(env["OPTOBENCH_V11_HOME"]).mkdir()
        env.pop("PYTHONPATH", None)

        def execute(cwd, *args, source=False):
            e = env.copy()
            if source:
                e["PYTHONPATH"] = str(cwd / "src")
            start = time.perf_counter()
            result = subprocess.run(
                [sys.executable, *args],
                cwd=cwd,
                env=e,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
            if processes is not None:
                processes.append(
                    dict(
                        command=list(result.args),
                        cwd="worktree" if cwd == ROOT else "v1.1 ZIP snapshot",
                        exit_code=result.returncode,
                        seconds=time.perf_counter() - start,
                    )
                )
            require(result.returncode == 0, result.stdout[-1000:])
            return result.stdout.strip()

        data = {
            "zip_sha256": ZIP_SHA,
            "manifest_verified": 140,
            "release_public": execute(old, "scripts/verify_v11.py"),
        }
        if (ROOT / ".git").exists():
            data.update(git_check())
            data["git_public"] = execute(ROOT, "scripts/verify_v11.py")
            testroot = ROOT
        else:
            data["git"] = "NOT_AVAILABLE_IN_RELEASE"
            testroot = old
        tests = execute(
            testroot,
            "-m",
            "unittest",
            "discover",
            "-s",
            "tests",
            "-p",
            "test_v11*.py",
            source=True,
        )
        require("Ran 8 tests" in tests and tests.endswith("OK"), tests)
        data["v11_tests"] = 8
        require(
            not any(Path(env["OPTOBENCH_V11_HOME"]).iterdir()), "private home changed"
        )
        return data
