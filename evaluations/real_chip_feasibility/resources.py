"""Verify inspected source members. With --fetch, retrieve only listed members."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import urllib.request
import zlib

MANIFEST = Path(__file__).with_name("resources.json")
DEFAULT_CACHE = Path(".optobench-real-chips/feasibility")


def read_range(archive, start, length):
    end = start + length - 1
    errors = []
    for url in (archive["url"], archive["api"]):
        request = urllib.request.Request(
            url + f"?opto_range={start}-{end}",
            headers={
                "Range": f"bytes={start}-{end}",
                "Accept-Encoding": "identity",
                "User-Agent": "OptoBench physical data review",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=90) as stream:
                if (
                    stream.status != 206
                    or stream.headers.get("Content-Range")
                    != f"bytes {start}-{end}/{archive['bytes']}"
                ):
                    raise ValueError("server did not honour the exact byte range")
                data = stream.read(length + 1)
                if len(data) != length:
                    raise ValueError("truncated range")
                return data
        except (ValueError, OSError) as exc:
            errors.append(str(exc))
    raise OSError(f"{archive['doi']} bytes {start}-{end}: {errors}")


def get_member(archive, item):
    if archive is None:
        with urllib.request.urlopen(item["url"], timeout=90) as stream:
            return stream.read(item["bytes"] + 1)
    header = read_range(archive, item["offset"], 30)
    if header[:4] != b"PK\x03\x04":
        raise ValueError("incorrect ZIP local header")
    name_len, extra_len = struct.unpack_from("<HH", header, 26)
    offset = item["offset"] + 30 + name_len + extra_len
    compressed = read_range(archive, offset, item["compressed_bytes"])
    if item["method"] == 8:
        data = zlib.decompress(compressed, -15)
    elif item["method"] == 0:
        data = compressed
    else:
        raise ValueError(f"unsupported ZIP compression {item['method']}")
    if zlib.crc32(data) != item["crc32"]:
        raise ValueError(f"CRC mismatch for {item['member']}")
    return data


def verify(cache, fetch=False):
    manifest = json.loads(MANIFEST.read_bytes())
    items = [
        (archive, item)
        for archive in manifest["archives"]
        for item in archive["members"]
    ]
    items.extend((None, item) for item in manifest["direct"])
    for archive, item in items:
        path = cache / "raw" / item["local"]
        if fetch and not path.exists():
            data = get_member(archive, item)
            if (
                len(data) != item["bytes"]
                or hashlib.sha256(data).hexdigest() != item["sha256"]
            ):
                raise ValueError(f"download mismatch: {item['local']}")
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
                tmp.write(data)
            Path(tmp.name).replace(path)
        with path.open("rb") as stream:
            if (
                path.stat().st_size != item["bytes"]
                or hashlib.file_digest(stream, "sha256").hexdigest() != item["sha256"]
            ):
                raise ValueError(f"cached source mismatch: {path}")
    return {"files": len(items), "source_bytes": sum(i["bytes"] for _, i in items)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    parser.add_argument("--fetch", action="store_true", help="download missing files")
    args = parser.parse_args()
    print(json.dumps(verify(args.cache, args.fetch)))
