"""Assemble two disjoint ZIPs from a clean R3 tree. Historical packages remain untouched."""

from pathlib import Path
import hashlib, subprocess, sys, zipfile, json


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pack(dest):
    if not __debug__:
        raise RuntimeError("请不要用 -O 跳过校验")
    assert not git("status", "--porcelain")
    revision = git("rev-parse", "HEAD")
    top = "OptoBench-PIC-Core-R3"
    base = top + "-" + revision[:9]
    dep = (
        Path("..") / "OptoBench-PIC-Core-R1-rev1-wheels-macos-arm64-cp313-89fd9ac29.zip"
    )
    assert (
        sha(dep.read_bytes())
        == "65045d3213c5f26023810b5294405957e038268a01415b3fa08fbd3e4d93f9d0"
    )
    assert (dest / dep.name).resolve() == dep.resolve()
    primary = dest / (base + ".zip")
    large = dest / (base + "-evidence.zip")
    paths = git(
        "-c",
        "core.quotePath=false",
        "ls-files",
        "--",
        "packages/pic_models",
        "artifacts/pic_core_r3",
        "tools/pic_core_r3",
        "docs/pic_core_r3",
        "docs/pic_core_r1/licenses",
        "LICENSE",
    ).splitlines()
    assert all(".optobench-private" not in k and "__pycache__" not in k for k in paths)
    sums = []
    counts = [0, 0]

    def put(z, k, b):
        obj = zipfile.ZipInfo(top + "/" + k, date_time=(2026, 12, 20, 0, 0, 0))
        obj.external_attr = 0o100644 << 16
        z.writestr(
            obj,
            b,
            compress_type=zipfile.ZIP_STORED
            if k.endswith((".gz", ".whl"))
            else zipfile.ZIP_DEFLATED,
            compresslevel=6,
        )
        if k != "SHA256SUMS.txt":
            sums.append(sha(b) + "  " + k + "\n")

    with zipfile.ZipFile(primary, "x") as core, zipfile.ZipFile(large, "x") as evidence:
        for k in paths:
            bulky = k.startswith(
                tuple(
                    "artifacts/pic_core_r3/" + name + "/"
                    for name in [
                        "formal",
                        "pilot",
                        "arrays",
                        "development",
                        "data",
                        "history",
                    ]
                )
            )
            path = Path(k)
            assert not path.is_symlink()
            put(evidence if bulky else core, k, path.read_bytes())
            counts[int(bulky)] += 1
        put(
            core,
            "release.json",
            (
                json.dumps(
                    dict(
                        commit=revision,
                        base="ffbdceecdf9e36de5e5d854710ff379baaa457ea",
                        protocol="e195dc14957170317d5f26d857d37dc503af02a5",
                        version="3.0.0",
                        tracked=counts,
                        dependency=dep.name,
                    ),
                    indent=2,
                )
                + "\n"
            ).encode(),
        )
        put(core, "README.md", Path("docs/pic_core_r3/README.md").read_bytes())
        put(
            core,
            "index.html",
            b'<meta charset="utf-8"><meta http-equiv="refresh" content="0;url=artifacts/pic_core_r3/index.html"><a href="artifacts/pic_core_r3/index.html">OptoBench PIC Core R3</a>',
        )
        put(core, "SHA256SUMS.txt", "".join(sorted(sums)).encode())
    with (dest / (base + ".sha256")).open("x") as out:
        for p in (primary, large, dep):
            s = sha(p.read_bytes()) + "  " + p.name
            print(s)
            print(s, file=out)
    print("counts", counts)


if __name__ == "__main__":
    pack(Path(".."))
