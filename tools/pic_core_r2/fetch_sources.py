"""Verify the local public input set. Network retrieval is explicit and size capped."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zlib

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "packages/pic_models/src/pic_models/data"


def fetch(file, record):
    url = record["url"]
    if not url.startswith(
        (
            "https://raw.githubusercontent.com/",
            "https://media.githubusercontent.com/",
            "https://zenodo.org/",
        )
    ):
        raise ValueError(url)
    n = record.get("compressed_size", record["bytes"])
    args = [
        "curl",
        "--proto",
        "=https",
        "-fsS",
        "--max-time",
        "45",
        "--max-filesize",
        str(n),
    ]
    if "offset" in record:
        a = record["offset"]
        args += ["--range", f"{a}-{a + n - 1}"]
    pkt = subprocess.check_output([*args, url])
    if len(pkt) != n:
        raise ValueError("unexpected body length")
    if record.get("deflate"):
        pkt = zlib.decompress(pkt, -15)
        if zlib.crc32(pkt) != record["crc32"]:
            raise ValueError("member CRC")
    if (
        len(pkt) != record["bytes"]
        or hashlib.sha256(pkt).hexdigest() != record["sha256"]
    ):
        raise ValueError("sha256 " + str(file))
    file.parent.mkdir(parents=True, exist_ok=True)
    with file.open("xb") as f:
        f.write(pkt)
    return n


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--download-to",
        type=Path,
        help="new directory for explicitly re-fetching redistributed inputs",
    )
    args = p.parse_args()
    dst = args.download_to or DATA
    if args.download_to:
        dst.mkdir(parents=True)
    files = {
        k: v
        for k, v in json.loads((DATA / "files.json").read_text())["files"].items()
        if v["redistributed"]
    }
    if sum(x["bytes"] for x in files.values()) > 8 * 1024**2:
        raise ValueError("payload limit")
    count = 0
    for name, r in files.items():
        file = dst / name
        if not file.resolve().is_relative_to(dst.resolve()):
            raise ValueError(name)
        if args.download_to:
            count += fetch(file, r)
        if hashlib.sha256(file.read_bytes()).hexdigest() != r["sha256"]:
            raise ValueError(name)
    print("verified", len(files), "inputs; new transfer", count, "bytes")


if __name__ == "__main__":
    main()
