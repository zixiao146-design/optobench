"""Assemble two disjoint ZIPs from a clean R3 revision tree. Historical packages remain untouched."""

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
    top = "OptoBench-PIC-Core-R3-rev1"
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
        "tools/pic_core_r3/test_r3.py",
        "artifacts/pic_core_r3_rev1",
        "tools/pic_core_r3_rev1",
        "docs/pic_core_r3_rev1",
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
            bulky |= k.startswith(
                tuple(
                    "artifacts/pic_core_r3_rev1/" + x + "/"
                    for x in (
                        "formal",
                        "dev",
                        "interruption",
                        "development_real",
                        "retrospective_baselines/traces",
                        "cascade/history",
                        "cascade/new",
                    )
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
                        base="97afa3bd4cd561124773a2774ef4872a363a83bd",
                        protocol="7560c13d7142cc7aeb3933fd3c55ce3a5e47c6c4",
                        version="3.1.0",
                        science="OB-PIC-3.1",
                        tracked=counts,
                        dependency=dep.name,
                    ),
                    indent=2,
                )
                + "\n"
            ).encode(),
        )
        readme = Path("docs/pic_core_r3_rev1/README.md").read_text()
        readme = readme.replace("](../../artifacts/", "](artifacts/")
        for page in ["report.md", "changes.md", "STATUS.md"]:
            readme = readme.replace(
                "](" + page + ")", "](docs/pic_core_r3_rev1/" + page + ")"
            )
        put(core, "README.md", readme.encode())
        put(
            core,
            "index.html",
            b'<meta charset="utf-8"><meta http-equiv="refresh" content="0;url=artifacts/pic_core_r3_rev1/index.html"><a href="artifacts/pic_core_r3_rev1/index.html">OptoBench PIC Core R3-rev1</a>',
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
