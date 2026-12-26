"""Install the Mac R4 distribution into a NEW environment, using only verified local wheels."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
DEPS = "OptoBench-PIC-Core-R1-rev1-wheels-macos-arm64-cp313-89fd9ac29.zip"
HASH = "65045d3213c5f26023810b5294405957e038268a01415b3fa08fbd3e4d93f9d0"
LOCK = ROOT / "packages/pic_workbench/requirements.lock"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--env", type=Path, required=True)
    cli.add_argument("--wheels", type=Path, default=ROOT.parent / DEPS)
    args = cli.parse_args()
    if (
        sys.version_info[:2] != (3, 13)
        or sys.platform != "darwin"
        or platform.machine() != "arm64"
    ):
        raise SystemExit("此离线依赖包限 CPython 3.13 macOS arm64")
    env = args.env.absolute()
    if env.exists() or env.is_symlink():
        raise SystemExit("请使用新目录，已有目录不会被改写")
    fp = args.wheels
    if not fp.is_file() or sha(fp) != HASH:
        raise SystemExit("缺少匹配的离线依赖包 " + str(fp))
    lock = {
        line.split(":")[-1]: line.split()[0]
        for line in LOCK.read_text().splitlines()
        if line and not line.startswith("#")
    }
    isolated = dict(
        os.environ,
        PIP_CONFIG_FILE=os.devnull,
        PIP_NO_INDEX="1",
        PIP_DISABLE_PIP_VERSION_CHECK="1",
        PYTHONNOUSERSITE="1",
    )
    isolated.pop("PYTHONPATH", None)

    def call(*argv):
        subprocess.run(argv, env=isolated, check=True, cwd=tmp)

    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        with zipfile.ZipFile(fp) as z:
            for name in z.namelist():
                if name.endswith(".whl"):
                    (tmp / Path(name).name).write_bytes(z.read(name))
        for scope, wheel in [
            ("pic_core_r3", "pic_core-1.0.1"),
            ("pic_core_r3_rev1", "pic_models-3.1.0"),
            ("pic_workbench_r4", "pic_workbench-4.0.0"),
        ]:
            file = ROOT / "artifacts" / scope / "wheels" / (wheel + "-py3-none-any.whl")
            (tmp / file.name).write_bytes(file.read_bytes())
        seen = {sha(p): p.name for p in tmp.glob("*.whl")}
        if set(lock) != set(seen):
            raise SystemExit("wheel / lock 集合不一致 " + str(set(lock) ^ set(seen)))
        call(sys.executable, "-I", "-m", "venv", env)
        py = env / "bin/python"
        call(
            py,
            "-I",
            "-m",
            "pip",
            "--isolated",
            "install",
            "--no-index",
            "--no-cache-dir",
            "--find-links",
            tmp,
            "--require-hashes",
            "-r",
            LOCK,
        )
        call(py, "-I", "-m", "pip", "check")
        call(py, "-I", Path(__file__).with_name("identity.py").resolve())
        receipt = dict(
            dependency_zip=HASH,
            lock=sha(LOCK),
            wheels=seen,
            python=sys.version,
            platform=platform.platform(),
        )
        (env / "r4-install.json").write_text(json.dumps(receipt, indent=2))
        print(str(env / "bin/pic-workbench"), "capabilities")


if __name__ == "__main__":
    main()
