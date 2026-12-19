"""Offline publication and exact replay. No model communication."""

import sys
import argparse
from pathlib import Path
import tempfile
from optobench.v1.common import require
from ..study import HERE
from .build import publish
from .traces import verify_traces
from .archive import locate
from .public import public


def offline(event, args):
    if event.startswith(("socket.", "urllib.")) or event == "subprocess.Popen":
        raise RuntimeError("离线复评遇到外部请求")


def main():
    p = argparse.ArgumentParser()
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--publish", action="store_true")
    mode.add_argument("--public", action="store_true")
    p.add_argument("--private-report", type=Path)
    a = p.parse_args()
    sys.addaudithook(offline)
    ref = HERE / "results"
    try:
        if a.publish:
            publish(ref, a.private_report)
            return
        if not a.public:
            locate()
        public()
        if a.public:
            return
        with tempfile.TemporaryDirectory(prefix="optobench11-replay-") as tmp:
            out = Path(tmp) / "out"
            publish(out, a.private_report)
            require({p.name for p in out.iterdir()} == {p.name for p in ref.iterdir()}, "files")
            for f in out.iterdir():
                require(f.read_bytes() == (ref / f.name).read_bytes(), f.name)
            verify_traces()
            print(
                f"私有复评通过。附表已核对。逐题摘要相同，{len(list(out.iterdir()))} 份正式产物逐字节一致。"
            )
    except (ValueError, OSError, IndexError, KeyError, TypeError, RuntimeError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
