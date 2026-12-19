"""Independent optobench.v11 CLI."""

from pathlib import Path
import argparse
from ..v1.common import write, jsonl, require, digest
from . import runner, report, adapter
from .core import VARIANTS
from .ledger import Journal, home


def main():
    parser = argparse.ArgumentParser(prog="python -m optobench.v11")
    commands = parser.add_subparsers(dest="mode", required=True)
    commands.add_parser("list")
    for mode in ("run", "export", "submit", "interact"):
        p = commands.add_parser(mode)
        p.add_argument("--suite", choices=["demo", "dev", "test"], default="demo")
        p.add_argument("--out", type=Path, required=True)
        p.add_argument("--device", choices=["ring", "mzi"])
        p.add_argument("--task", choices=["predict", "diagnose", "design"])
        p.add_argument("--shard", default="0/1")
        p.add_argument("--limit", type=int)
        if mode == "run":
            p.add_argument("--participant", default="B1")
            p.add_argument("--track", choices=["tools", "direct"], default="tools")
        if mode == "interact":
            p.add_argument("--client", type=Path, required=True)
        if mode == "submit":
            p.add_argument("--answers", type=Path, required=True)
    for mode in ("score", "report", "verify"):
        commands.add_parser(mode).add_argument("--run", required=True, type=Path)
    a = parser.parse_args()
    try:
        if a.mode == "list":
            for (d, t), types in VARIANTS.items():
                print(d, t, *types)
            return
        if a.mode in ("score", "report", "verify"):
            folder = a.run
        else:
            f = {k: getattr(a, k) for k in ("device", "task", "shard", "limit")}
            track = getattr(a, "track", "tools" if a.mode == "interact" else "direct")
            if a.mode == "export":
                write(a.out, jsonl(runner.select(a.suite, "direct", f)[0]), once=True)
                return
            folder = a.out
            name = getattr(a, "participant", "client" if a.mode == "interact" else "submission")
            if name in ("B0", "B1", "client", "submission"):
                require(name in ("B0", "B1") or a.mode != "run", "use interact/submit")
                cfg = dict(kind=name)
                if a.mode == "interact":
                    cfg["script"] = digest(a.client.read_text())
                runner.run(
                    folder,
                    a.suite,
                    track,
                    name,
                    cfg,
                    f,
                    answers=getattr(a, "answers", None),
                    executable=getattr(a, "client", None),
                )
            else:
                require(a.suite != "test", "official models run via benchmarks.v11.study")
                cfg = dict(kind="ollama", **adapter.inventory(adapter.MODELS.get(name, name)))
                with runner.exclusive(home()):
                    db = Journal()
                    try:
                        runner.run(folder, a.suite, track, name, cfg, f, db=db)
                    finally:
                        db.close()
        report.local(folder, runner.replay(folder), a.mode)
    except (ValueError, OSError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
