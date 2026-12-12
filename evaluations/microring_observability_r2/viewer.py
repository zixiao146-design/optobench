"""Build a portable R2 viewer or a complete, locally paged measured archive."""

import argparse
import base64
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
from itertools import islice
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
import zlib


HERE = Path(__file__).resolve().parent
CACHE = HERE.parents[1] / ".optobench-real-chips" / "r2"


def compact(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def pack(window):
    """Keep full precision native values, dereferencing per-plan index arrays in the browser."""
    if len(window["x"]) != len(window["p"]) or len(window["full_x"]) != len(
        window["full_p"]
    ):
        raise ValueError(f"Unpaired native readings in {window['id']}")
    if not window["redistribute"]:
        raise ValueError(f"Missing display permission for {window['id']}")
    seen = {}
    for plan in window["plans"]:
        key = f"{plan['method']}/{plan['budget']}"
        if key in seen:
            raise ValueError(f"Duplicate plan {key} for {window['id']}")
        if plan["method"] != "M7":
            idx = plan["indices"]
            if (
                not idx
                or idx[0] < 0
                or idx[-1] >= len(window["x"])
                or any(a >= b for a, b in zip(idx, idx[1:]))
            ):
                raise ValueError(f"Invalid native indices for {window['id']}, {key}")
        seen[key] = plan["two_valleys"]
    if "M7/all" not in seen:
        raise ValueError(f"No complete profile for {window['id']}")
    meta = {key: window[key] for key in ("id", "source", "cohort")}
    meta["shapes"] = seen
    if window["x"] == window["full_x"] and window["p"] == window["full_p"]:
        del window["full_x"], window["full_p"]
    else:
        # The selector pool is an ordered subset of the recorded trace. Encode the omitted
        # scout locations instead of duplicating thousands of frequency/power pairs.
        omit = []
        j = 0
        for i, x in enumerate(window["full_x"]):
            if (
                j < len(window["x"])
                and window["x"][j] == x
                and window["p"][j] == window["full_p"][i]
            ):
                j += 1
            else:
                omit.append(i)
        if j != len(window["x"]):
            raise ValueError("Selector points must be native measurements")
        window["scout"] = omit
        del window["x"], window["p"]
    # Each window has an independent stream so page load never inflates the entire corpus.
    body = zlib.compress(compact(window).encode(), level=6, wbits=31)
    return meta, base64.b64encode(body).decode("ascii")


def write_view(target, metadata, streams, pages):
    from benchmarks.microring_v02.measurements import HOLDOUT_BLOCKS

    if not metadata or len({w["id"] for w in metadata}) != len(metadata):
        raise ValueError("Need nonempty, uniquely named windows")
    template = HERE.joinpath("viewer.html.in").read_text(encoding="utf-8")
    template = template.replace(
        "__R2_JS__", HERE.joinpath("viewer.js").read_text(encoding="utf-8")
    )
    if pages:
        template = template.replace(
            'href="../', 'href="../../evaluations/microring_observability_r2/'
        )
    index = compact(dict(windows=metadata, masks=HOLDOUT_BLOCKS, pages=pages)).replace(
        "<", "\\u003c"
    )
    head, tail = template.replace("__R2_INDEX__", index).split("__R2_DATA__")
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        "w", dir=target.parent, encoding="utf-8", delete=False
    ) as output:
        output.write(head)
        for i, body in enumerate(streams):
            output.write(
                f'<script type="application/octet-stream" id="w{i}">{body}</script>\n'
            )
        output.write(tail)
    Path(output.name).replace(target)
    print(
        compact(
            dict(
                windows=len(metadata),
                sources=Counter(m["source"] for m in metadata),
                shard_count=len(pages),
                plans=sum(len(m["shapes"]) for m in metadata),
                bytes=target.stat().st_size
                + sum((target.parent / f).stat().st_size for f in pages),
            )
        )
    )


def build(archive, target):
    metadata, streams = [], []
    with gzip.open(archive, "rt", encoding="utf-8") as inputs:
        for line in inputs:
            meta, stream = pack(json.loads(line))
            metadata.append(meta)
            streams.append(stream)
    write_view(target, metadata, streams, [])


def full_packet(win):
    from .real import extract

    *_, packet = extract(win, include_all=True)
    return pack(packet)


def all_windows(target, workers):
    """Serve a complete review over file:// without inflating all source arrays at once."""
    from .realdata import windows

    folder = target.with_suffix(".data")
    folder.mkdir(parents=True, exist_ok=True)
    meta, pages = [], []
    stream = iter(windows({}))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        while group := list(islice(stream, 24)):
            entries = {}
            for row, body in pool.map(full_packet, group):
                entries[row["id"]] = body
                row["page"] = len(pages)
                meta.append(row)
            script = (
                "document.currentScript.records=" + compact(entries) + ";\n"
            ).encode()
            path = folder / (hashlib.sha256(script).hexdigest() + ".js")
            if not path.exists() or path.read_bytes() != script:
                with NamedTemporaryFile(dir=folder, delete=False) as out:
                    out.write(script)
                Path(out.name).replace(path)
            pages.append(path.relative_to(target.parent).as_posix())
            if len(pages) % 20 == 0:
                print(f"{len(meta)} measured windows", flush=True)
    write_view(target, meta, [], pages)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=CACHE / "real-view.json.gz")
    parser.add_argument("--out", type=Path)
    parser.add_argument(
        "--all-windows",
        action="store_true",
        help="read local measurement caches, including reserve scans",
    )
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.all_windows:
        all_windows(args.out or CACHE / "all-windows.html", args.workers)
    else:
        build(args.archive, args.out or HERE / "results" / "index.html")
