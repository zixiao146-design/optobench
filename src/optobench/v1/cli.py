"""OptoBench v1 CLI with the original v0.1 subcommands still available."""

import argparse
from pathlib import Path
import sys

from .. import __version__
from .common import CELLS, VARIANTS, FAMILIES, TASKS, TRACKS, COUNTS, dumps, jsonl, require, write
from .runner import participant, run, score, select
from .report import examples, publish, save_scores, verify


def parser():
    p = argparse.ArgumentParser(prog="optobench", description="OptoBench 集成光子学评测")
    p.add_argument("--version", action="version", version="OptoBench " + __version__)
    commands = p.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="列出六格任务与题型")
    for name in ("run", "export", "submit"):
        c = commands.add_parser(name)
        c.add_argument("--suite", choices=COUNTS, default="demo")
        c.add_argument("--device", choices=FAMILIES)
        c.add_argument("--task", choices=TASKS)
        c.add_argument("--limit", type=int)
        c.add_argument("--shard", default="0/1", help="从 0 起，形如 1/4")
        c.add_argument("--out", type=Path, required=True)
        if name == "run":
            c.add_argument("--track", choices=TRACKS, default="direct")
            c.add_argument("--participant", "--model", default="numerical")
        if name == "submit":
            c.add_argument("--answers", type=Path, required=True)
    for name in ("score", "verify", "report"):
        c = commands.add_parser(name)
        c.add_argument("--run", type=Path, required=True)
        c.add_argument("--out", type=Path, help="评分和报告目录，默认 RUN/results")
    return p


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and (
        argv[0] in ("--root", "freeze", "generate", "interact", "replay-run")
        or (argv[0] == "score" and "--submission" in argv)
    ):
        from ..cli import main as legacy

        return legacy(argv)
    p = parser()
    args = p.parse_args(argv)
    cmd = args.command
    try:
        if cmd == "list":
            for cell in CELLS:
                print(*cell, *VARIANTS[cell], sep="\t")
            print("每格", COUNTS, "| direct / tools")
            return 0
        if cmd in ("run", "export", "submit"):
            filters = {k: getattr(args, k) for k in ("device", "task", "shard", "limit")}
            if cmd == "export":
                packets, _ = select(args.suite, "direct", **filters)
                write(args.out, jsonl(packets), once=True)
                print("已导出", len(packets))
                return 0
            name = getattr(args, "participant", "submission")
            require(name != "submission" or cmd == "submit", "use submit")
            run(
                args.out,
                participant(name),
                args.suite,
                getattr(args, "track", "direct"),
                filters=filters,
                submissions=getattr(args, "answers", None),
            )
            folder = args.out
            out = folder / "results"
        else:
            folder = args.run
            out = args.out or folder / "results"
        if cmd == "verify":
            print("复核通过", verify(folder, out))
            return 0
        receipt = save_scores(folder, out)
        if cmd != "score":
            rows = score(folder)
            publish(out, rows, examples(folder), "器件能力报告")
            print("通过", sum(r["success"] for r in rows), "/", len(rows), out / "index.html")
        print(dumps(receipt))
        return 0
    except (ValueError, KeyError, OSError, ArithmeticError) as exc:
        p.error(str(exc))
