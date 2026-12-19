"""Seal only completed first-response records. Keep the live quota database separate."""

import os
from pathlib import Path
import shutil
import tempfile
from optobench.v1.common import hash_bytes, read, write, digest, require
from optobench.v11.ledger import Journal, home
from optobench.v1.runner import exclusive

MANIFEST = "archive.json"
PARTS = ("bank", "official", "confirm", "pilots", "demo", "dev", "checks")


def hashes(root):
    result = {}
    for p in sorted(root.rglob("*")):
        require(not p.is_symlink(), "archive link")
        if p.is_file() and p != root / MANIFEST:
            result[str(p.relative_to(root))] = hash_bytes(p.read_bytes())
    return result


def locate():
    root = home()
    if not (root / MANIFEST).is_file():
        root = root / "archive"
    need = [
        MANIFEST,
        "requests.sqlite3",
        "bank/seed",
        "bank/test.jsonl",
        "bank/private.json",
        "official/origin.json",
        "demo/B1/complete.json",
        "checks/cli/complete.json",
    ]
    missing = [p for p in need if not (root / p).is_file()]
    require(
        not missing,
        "缺少只读私有档案 "
        + "、".join(missing)
        + "。请在持有私有档案的裁判机设置 OPTOBENCH_V11_HOME。公开核验请运行 python scripts/verify_v11.py",
    )
    return root


def verify(root):
    manifest = read(root / MANIFEST)
    actual = hashes(root)
    if actual != manifest["files"]:
        first = next(
            p
            for p in sorted(set(actual) | set(manifest["files"]))
            if actual.get(p) != manifest["files"].get(p)
        )
        raise ValueError(f"归档缺项或摘要改变 {first}")
    return digest(manifest)


def seal():
    dest = home() / "archive"
    if dest.exists():
        return verify(dest)
    plan = read("benchmarks/v11/freeze.json")
    for stage in plan["stages"]:
        require(
            (home() / "official" / stage["name"] / stage["track"] / "complete.json").is_file(),
            "incomplete phase",
        )
    require((home() / "checks/cli/complete.json").is_file(), "postflight required")
    with exclusive(home()):
        with tempfile.TemporaryDirectory(dir=home()) as t:
            tmp = Path(t) / "archive"
            tmp.mkdir()
            for sub in PARTS:
                shutil.copytree(home() / sub, tmp / sub, ignore=shutil.ignore_patterns(".lock"))
            j = Journal(readonly=True)
            shutil.copyfile(j.path, tmp / j.path.name)
            manifest = dict(
                files=hashes(tmp),
                counts=j.counts(),
                phase={k: digest(j.rows(k)) for k in j.counts()},
            )
            j.close()
            write(tmp / MANIFEST, manifest, once=True)
            require(verify(tmp) == digest(manifest), "snapshot mismatch")
            os.replace(tmp, dest)
    for item in dest.rglob("*"):
        item.chmod(0o500 if item.is_dir() else 0o400)
    dest.chmod(0o500)
    return verify(dest)


if __name__ == "__main__":
    print("本地只读快照", seal())
