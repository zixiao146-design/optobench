"""Independent installed-package replay in a clean output directory. No model service."""

import argparse
import json
from pathlib import Path
import os
import subprocess
import sys
import time
import resource

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools/pic_workbench_r4"
A = ROOT / "artifacts/pic_workbench_r4"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    env = dict(
        os.environ,
        JAX_PLATFORMS="cpu",
        JAX_ENABLE_X64="true",
        OMP_NUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
        VECLIB_MAXIMUM_THREADS="1",
        PYTHONDONTWRITEBYTECODE="1",
    )
    env.pop("PYTHONPATH", None)
    stages = []

    def call(name, *args):
        command = [sys.executable, "-I", *map(str, args)]
        start = time.monotonic()
        with (out / (name + ".log")).open("wb") as log:
            r = subprocess.run(
                command, cwd=out, env=env, stdout=log, stderr=subprocess.STDOUT
            )
        stages.append(
            dict(
                stage=name,
                command=command,
                exit=r.returncode,
                seconds=time.monotonic() - start,
            )
        )
        (out / "stages.json").write_text(
            json.dumps(stages, ensure_ascii=False, indent=2)
        )
        if r.returncode:
            raise SystemExit("失败，见 " + str(out / (name + ".log")))
        print(name, "PASS", flush=True)

    call("identity", TOOLS / "identity.py")
    call(
        "tests",
        "-m",
        "unittest",
        "discover",
        "-s",
        ROOT / "packages/pic_workbench/tests",
        "-v",
    )
    call("archive", TOOLS / "live.py", "--mode", "check")
    call("qualify", TOOLS / "qualify.py", "--out", out / "checks")
    sys.path.insert(0, str(TOOLS))
    from live import same
    from pic_models.r3.io import read, sha, save

    same(read(A / "boundary.json"), read(out / "checks/boundary.json"))
    call("sequence", TOOLS / "live.py", "--mode", "replay", "--out", out / "sequence")
    report = read(out / "sequence/replay.json")
    save(
        out / "receipt.json",
        dict(
            stages=stages,
            identity=read(out / "identity.log"),
            boundary=sha(A / "boundary.json"),
            new_boundary=sha(out / "checks/boundary.json"),
            comparison=report,
            max_child_rss_bytes_mac=resource.getrusage(
                resource.RUSAGE_CHILDREN
            ).ru_maxrss,
        ),
    )
    print("R4 PASS", out / "receipt.json")


if __name__ == "__main__":
    main()
