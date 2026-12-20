"""One offline command for an existing R3 worktree or combined archive on macOS."""

import hashlib, os, subprocess, sys, tempfile, zipfile
from pathlib import Path

if sys.version_info[:2] != (3, 13) or sys.platform != "darwin":
    raise SystemExit("Use the numeric-only command on another platform.")
pkg = Path("../OptoBench-PIC-Core-R1-rev1-wheels-macos-arm64-cp313-89fd9ac29.zip")
if (
    hashlib.sha256(pkg.read_bytes()).hexdigest()
    != "65045d3213c5f26023810b5294405957e038268a01415b3fa08fbd3e4d93f9d0"
):
    raise SystemExit("R1 dependency ZIP checksum")
env = {
    k: v
    for k, v in os.environ.items()
    if k in ("LANG", "HOME", "TMPDIR", "USER", "PATH")
}
env.update(
    OMP_NUM_THREADS="1",
    VECLIB_MAXIMUM_THREADS="1",
    OPENBLAS_NUM_THREADS="1",
    PIP_NO_INDEX="1",
)


def call(*args):
    subprocess.run(
        [
            "sandbox-exec",
            "-p",
            "(version 1)(allow default)(deny network*)",
            *map(str, args),
        ],
        env=env,
        check=True,
    )


with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    with zipfile.ZipFile(pkg) as z:
        z.extractall(d)
    call(sys.executable, "-I", "-m", "venv", d / "venv")
    py = d / "venv/bin/python"
    call(
        py,
        "-I",
        "-m",
        "pip",
        "install",
        "-q",
        "--no-index",
        "--require-hashes",
        "--find-links",
        d / "PIC-Core-R1-rev1-wheels-macos-arm64-cp313",
        "--find-links",
        "artifacts/pic_core_r3/wheels",
        "-r",
        "packages/pic_models/requirements.lock",
    )
    call(py, "-I", "-m", "pip", "check")
    call(py, "-I", "-m", "pic_models.r3", "records", "--out", d / "audit")
    print((d / "audit/verification.json").read_text())
