"""One-command numeric-only reproduction from sources on the release Mac."""

import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time
import zipfile

ROOT = Path(__file__).resolve().parents[2]
DEP = "OptoBench-PIC-Core-R1-rev1-wheels-macos-arm64-cp313-89fd9ac29.zip"
HASH = "65045d3213c5f26023810b5294405957e038268a01415b3fa08fbd3e4d93f9d0"


def main():
    if (
        sys.version_info[:2] != (3, 13)
        or platform.system() != "Darwin"
        or platform.machine() != "arm64"
    ):
        raise SystemExit(
            "本脚本只装 Apple Silicon CPython 3.13 的两个离线 wheel。其他平台见 README 的纯数值命令。"
        )
    start = time.perf_counter()
    archive = ROOT.parent / DEP
    with archive.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != HASH:
            raise ValueError("依赖包摘要异常")
    output = Path(tempfile.mkdtemp(prefix="OB-PIC-3.1-review-")).resolve()
    print("独立核对目录", output, flush=True)
    env = {
        k: v
        for k, v in os.environ.items()
        if k in ("HOME", "LANG", "PATH", "TMPDIR", "USER", "LC_CTYPE")
    }
    env.update(
        OMP_NUM_THREADS="1",
        VECLIB_MAXIMUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
        PIP_NO_INDEX="1",
        PIP_DISABLE_PIP_VERSION_CHECK="1",
        PYTHONNOUSERSITE="1",
        PYTHONDONTWRITEBYTECODE="1",
    )

    def run(*cmd):
        subprocess.run(
            [
                "sandbox-exec",
                "-p",
                '(version 1)(allow default)(deny network*)(deny file-read* file-write* (regex #"/[.]optobench-private/"))',
                *map(str, cmd),
            ],
            check=True,
            env=env,
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
        )

    with tempfile.TemporaryDirectory(prefix="OB-PIC-deps-") as tmp:
        tmp = Path(tmp).resolve()
        py = tmp / "venv/bin/python"
        with zipfile.ZipFile(archive) as z:
            for name in z.namelist():
                leaf = Path(name).name
                if leaf.startswith(("numpy-", "scipy-")) and leaf.endswith(".whl"):
                    (tmp / leaf).write_bytes(z.read(name))
        run(sys.executable, "-I", "-m", "venv", tmp / "venv")
        run(
            py,
            "-I",
            "-m",
            "pip",
            "install",
            "--no-index",
            "--no-cache-dir",
            "--require-hashes",
            "--find-links",
            tmp,
            "-r",
            "packages/pic_models/numeric-mac.lock",
        )
        run(py, "-I", "-m", "pip", "check")
        env["PYTHONPATH"] = str(ROOT / "packages/pic_models/src")
        run(
            py,
            "-s",
            "-B",
            "-m",
            "pic_models.rev1",
            "all",
            "--numeric-only",
            "--out",
            output / "check",
        )
    for name, expected in [("legacy", 11), ("revision", 9)]:
        receipt = json.loads(
            (output / "check" / name / "verification.json").read_text()
        )
        if (
            receipt["count"] != 3984
            or len(receipt["tables"]) != expected
            or receipt["generated"] != 0
        ):
            raise ValueError(name)
        print(
            name,
            "逐条核验",
            receipt["count"],
            "汇总表",
            expected,
            "新增请求",
            receipt["generated"],
        )
    print("收据", output / "check", "耗时秒", round(time.perf_counter() - start, 2))


if __name__ == "__main__":
    main()
