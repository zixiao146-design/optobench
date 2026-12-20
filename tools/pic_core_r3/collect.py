"""Optional, fixed public inputs only. No spectrum read by the metadata step."""

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import csv, gzip, hashlib, json, os, re, subprocess, sys, time, urllib.parse, zipfile
from threading import Lock

A = Path("artifacts/pic_core_r3")
CAT = A / "catalog"
raw = Path(os.environ["T"]) / "raw"
raw.mkdir(exist_ok=True, parents=True)
rev = "090cd97ceaf7805570ad756166686133b5eefe04"
ime = "b96e26205358fef3215b9ea7316120d2fc388595"
base = f"https://raw.githubusercontent.com/SiEPIC/openEBL-2024-10/{rev}/"


def trees(name):
    return {
        p: h.split()[-1]
        for h, p in (
            line.rstrip().split("\t")
            for line in gzip.open(CAT / (name + ".list.gz"), "rt")
        )
    }


tree = trees("ebl")
lock = Lock()


def fetch(name, url, limit=8_000_000, span=None, blob=None):
    p = raw / name
    if not p.exists():
        t = p.with_suffix(p.suffix + ".part")
        args = [
            "curl",
            "--proto",
            "=https",
            "-fsSL",
            "--max-time",
            "75",
            "--connect-timeout",
            "10",
            "--max-filesize",
            str(limit),
            "-w",
            "%{response_code} %{size_download} %{time_total}",
            "-o",
            str(t),
        ]
        if span:
            args += ["--range", span]
        r = subprocess.run([*args, url], capture_output=True, text=True)
        status, n, sec = r.stdout.split()
        row = dict(
            input=name,
            url=url,
            exit=r.returncode,
            status=status,
            download=int(n),
            seconds=float(sec),
            range=span,
            error=r.stderr.strip(),
        )
        if r.returncode == 0 and (not span or status == "206"):
            t.rename(p)
            row["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
        with lock, (A / "costs.jsonl").open("a") as f:
            print(json.dumps(row), file=f)
        print(name, status, n, flush=True)
    if p.exists() and blob:
        assert (
            hashlib.sha1(b"blob %d\0" % p.stat().st_size + p.read_bytes()).hexdigest()
            == blob
        )
    return p


def get(path):
    return fetch(
        path.split("/")[-1]
        if not path.endswith(".mat")
        else path.split("/")[-2] + ".mat",
        base + urllib.parse.quote(path),
        blob=tree[path],
    )


def archive(path):
    name = path.split("/")[-1]
    pt = fetch(
        name + ".pointer",
        f"https://raw.githubusercontent.com/lukasc-ubc/SiP-variability/{ime}/" + path,
        blob=trees("ime")[path],
    )
    if not pt.exists():
        return
    size = int(pt.read_text().split()[-1])
    url = (
        f"https://media.githubusercontent.com/media/lukasc-ubc/SiP-variability/{ime}/"
        + path
    )
    tail = fetch(name + ".tail", url, 4000000, f"{size - 4000000}-{size - 1}")
    if not tail.exists():
        return
    z = raw / (name + ".sparse")
    with z.open("wb") as f:
        f.seek(size - tail.stat().st_size)
        f.write(tail.read_bytes())
    with zipfile.ZipFile(z) as files, (CAT / (name + ".csv")).open("w") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(["member", "offset", "compressed", "bytes", "crc", "timestamp"])
        for info in files.infolist():
            w.writerow(
                [
                    info.filename,
                    info.header_offset,
                    info.compress_size,
                    info.file_size,
                    info.CRC,
                    info.date_time,
                ]
            )


def group_ime(lst):
    name = lst[0]["archive"]
    z = raw / (name + ".sparse")
    block = min(int(x["offset"]) for x in lst)
    end = max(int(x["offset"]) + int(x["compressed"]) + 512 for x in lst)
    assert end - block < 16000000
    part = fetch(
        name + "." + str(block), lst[0]["url"], end - block + 1, f"{block}-{end}"
    )
    if not part.exists():
        return
    with z.open("r+b") as f:
        f.seek(block)
        f.write(part.read_bytes())
    with zipfile.ZipFile(z) as files:
        for r in lst:
            (raw / (r["id"] + ".mat")).write_bytes(files.read(r["member"]))


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as pool:
        if sys.argv[1] == "metadata":
            entries = [
                p
                for p in tree
                if re.search(
                    "adan-wang|EnricoRenzi|ArminTabesh523|rmicanek|FatemehKalantari|PhilippeArsenault|mathieug|VATamma",
                    p,
                    re.I,
                )
                and p.endswith(".gds")
            ]
            list(
                pool.map(
                    get,
                    entries + ["merge/EBeam_merge.py", ".github/workflows/merge.yml"],
                )
            )
            pool.submit(
                fetch,
                "merged.json",
                "https://api.github.com/repos/SiEPIC/openEBL-2024-10/actions/artifacts/2178301598",
            )
            pool.submit(
                fetch,
                "merged.html",
                "https://github.com/SiEPIC/openEBL-2024-10/actions/runs/11804448351/artifacts/2178301598",
            )
            for s in ("05", "02"):
                for f in ["README.md", "LICENSE"]:
                    pool.submit(
                        fetch,
                        s + f,
                        "https://raw.githubusercontent.com/SiEPIC/openEBL-2024-"
                        + s
                        + "/main/"
                        + f,
                    )
            pool.submit(
                fetch,
                "05.external",
                "https://qdot-nexus.phas.ubc.ca:25683/s/ra2NSETHeb5qq87",
            )
            list(
                pool.map(
                    archive,
                    [
                        p
                        for p in trees("ime")
                        if p.endswith(".zip")
                        and re.search("A1S3Chip13|chip10|IME_A4", p)
                    ],
                )
            )
        else:
            roles = json.loads((CAT / "roles.json").read_text())
            selected = [r for r in roles if r["role"] == sys.argv[1]]
            list(pool.map(get, [r["path"] for r in selected if "path" in r]))
            groups = {}
            for r in selected:
                if "archive" in r:
                    groups.setdefault(r["member"].rsplit("/", 1)[0], []).append(r)
            for batch in groups.values():
                group_ime(batch)
