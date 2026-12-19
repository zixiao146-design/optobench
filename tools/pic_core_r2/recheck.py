"""Post-package acceptance for a new Mac release. Write a receipt outside the ZIP."""

import hashlib
import json
import os
from pathlib import Path
import platform
import shlex
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile


def check(ok, label):
    if not ok:
        raise ValueError(label)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def get(p):
    return json.loads(p.read_text())


def prepare(z, dst):
    with ZipFile(z) as arc:
        check(
            all(
                not Path(f).is_absolute() and ".." not in Path(f).parts
                for f in arc.namelist()
            ),
            "bad path",
        )
        check(len(arc.namelist()) == len(set(arc.namelist())), "zip repeats")
        arc.extractall(dst)


def installed_in(prefix, locations):
    env = Path(prefix).resolve(strict=True)
    return set(locations) == {"pic_core", "pic_models"} and all(
        Path(v).resolve(strict=True).is_relative_to(env)
        and Path(v).resolve(strict=True).name == name
        for name, v in locations.items()
    )


def main():
    start = time.perf_counter()
    archive = Path(sys.argv[1]).resolve()
    scratch = Path(tempfile.mkdtemp(prefix="ob-r2-replay.")).resolve()
    prepare(archive, scratch)
    root = scratch / archive.stem
    build = get(root / "BUILD.json")
    check(
        archive.stem == "OptoBench-PIC-Core-R2-" + build["commit"][:9], "archive name"
    )
    dep = archive.parent / build["dependency_archive"]
    for line in archive.with_suffix(".sha256").read_text().splitlines():
        h, name = line.split("  ", 1)
        check(sha(archive.parent / name) == h, name)
    check(sha(dep) == build["baseline_hashes"][dep.name], "dependency binding")
    (scratch / dep.name).symlink_to(dep)
    prepare(dep, scratch)
    policy = scratch / "offline.sb"
    policy.write_text(
        '(version 1)\n(allow default)\n(deny network*)\n(deny file-read* file-write* (regex #"/[.]optobench-private/"))\n'
    )
    env = dict(
        os.environ,
        PIP_NO_INDEX="1",
        PIP_DISABLE_PIP_VERSION_CHECK="1",
        PYTHONDONTWRITEBYTECODE="1",
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        VECLIB_MAXIMUM_THREADS="1",
        JAX_ENABLE_X64="true",
        JAX_PLATFORMS="cpu",
        MPLCONFIGDIR=str(scratch / "mpl"),
    )
    for name in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "OPTOBENCH_V11_HOME"):
        env.pop(name, None)
    commands = []

    def run(argv):
        begin = time.perf_counter()
        p = subprocess.run(
            ["/usr/bin/sandbox-exec", "-f", str(policy), *map(str, argv)],
            cwd=root,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        (scratch / f"command{len(commands)}.log").write_text(p.stdout)
        entry = dict(
            argv=list(map(str, argv)),
            exit_code=p.returncode,
            seconds=time.perf_counter() - begin,
            log_sha256=hashlib.sha256(p.stdout.encode()).hexdigest(),
        )
        commands.append(entry)
        print(entry["argv"][0:4], p.returncode, round(entry["seconds"], 3), flush=True)
        if p.returncode:
            print(p.stdout[-2000:])
            raise RuntimeError(str(scratch))
        return p.stdout

    # Execute the exact published quick-start commands, recording the expanded venv path.
    block = (
        (root / "README.md")
        .read_text()
        .split("```bash\n")[1]
        .split("```")[0]
        .strip()
        .splitlines()
    )
    py = scratch / "pic-r2-env/bin/python"
    for cmd in block:
        if cmd.startswith("source "):
            check((root / cmd.split()[1]).is_file(), "venv activate")
            env.update(
                VIRTUAL_ENV=str(py.parents[1]),
                PATH=str(py.parent) + os.pathsep + env["PATH"],
            )
        elif cmd.startswith("("):
            run(["/bin/zsh", "-efc", cmd])
        else:
            run(shlex.split(cmd))
    run([py, "-I", "tools/pic_core_r2/test_r2.py"])
    live = root / "results"
    art = root / "artifacts/pic_core_r2"
    run(
        [
            py,
            "-I",
            "-c",
            """import sys, pathlib
sys.path.insert(0,str(pathlib.Path('tools/pic_core_r2').resolve()))
import audit as a
p=pathlib.Path('results/demo')
a.sources(p/'instruments')
a.external(p/'external')
a.ring(a.read(p/'synthetic/ring.json'))
s=a.study(pathlib.Path('results/study/measured'))
f=a.read(pathlib.Path('artifacts/pic_core_r2/fresh/verification.json'))
a.close(s['effective_ng'],f['B']['ng'],'refit')
for method in ('A0','B0'):
    a.close(s['mape_pct'][method],f['C']['mape_pct'][method],'pilot')
print(s)""",
        ]
    )
    r = get(live / "review/verification.json")
    check(installed_in(py.parents[1], r["installed"]["location"]), "install prefix")
    check(
        not r["backend_executed"] and r["exit_code"] == 0 and r["mode"] == "records",
        "offline verification",
    )
    run(["shasum", "-a", "256", "-c", "SHA256SUMS.txt"])
    wheel = next((art / "wheels").glob("*.whl"))
    data = art / "fresh/data"
    report = dict(
        build=build,
        platform=platform.platform(),
        python=r["python"],
        utc=time.strftime("%FT%TZ", time.gmtime()),
        policy=policy.read_text(),
        working_directory=str(root),
        commands=commands,
        readme_commands=block,
        env=r["installed"],
        archive=archive.name,
        archive_sha256=sha(archive),
        wheel=wheel.name,
        wheel_sha256=sha(wheel),
        dependencies_sha256=sha(dep),
        downloads=get(art / "downloads.json"),
        sources=get(root / "packages/pic_models/src/pic_models/data/files.json"),
        receipts={
            name: get(art / name / "verification.json")
            for name in ["fresh", "records", "r1/fresh", "r1/records"]
        },
        archive_records_sha256=sha(live / "review/verification.json"),
        archive_gates=r["gates"],
        A=r["A"],
        B=r["B"],
        C=r["C"],
        offline_demo=get(live / "demo/execution.json"),
        offline_study=get(live / "study/execution.json"),
        pointwise_replay="PASS",
        primary_budget=r["production_cost"],
        total_R2=get(art / "budget.json")["all_runs_including_rehearsal_and_release"],
        prior_rehearsal="6147ab3: numeric replay completed, failed prefix check before receipt; see STATUS.md",
        model_requests=0,
        paid_api=0,
        cloud_simulations=0,
        old_sealed_reads=0,
        wall_seconds=time.perf_counter() - start,
    )
    check(sha(wheel) == build["wheel_sha256"], "wheel")
    check(get(data / "measured/score.json")["accepted"] == r["C"]["holdout"], "groups")
    file = archive.with_suffix(".receipt.json")
    with file.open("x") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("ACCEPTED", file, sha(file), report["wall_seconds"])


if __name__ == "__main__":
    main()
