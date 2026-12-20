"""Public OB-PIC-3.1 commands. All are offline. No LLM production entry point."""

from pathlib import Path
import argparse, time
from . import A, OLD
from ..r3.io import read, need, digest, save


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in [
        "identity",
        "legacy",
        "records",
        "all",
        "sample",
        "resume",
        "cascade",
        "verify",
        "cascades",
        "retrospective",
        "inspect",
    ]:
        p = sub.add_parser(name)
        if name in ["legacy", "all", "records"]:
            p.add_argument(
                "--numeric-only",
                action="store_true",
                help="Offline numeric verifier. No backend or platform package check.",
            )
        if name == "cascade":
            p.add_argument("--input", required=True, type=Path)
        if name == "verify":
            p.add_argument("--directory", required=True, type=Path)
        elif name == "inspect":
            p.add_argument("key")
        else:
            p.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    cmd = args.cmd
    if cmd == "inspect":
        import re, json

        need(re.fullmatch("[a-f0-9]{24}", args.key), "ID")
        print(json.dumps(read(A / "formal/shards" / (args.key + ".gz")), indent=2))
        return
    if cmd == "verify":
        from .cascade import replay

        print(replay(args.directory))
        return
    out = args.out
    if cmd == "cascade":
        from .cascade import pipeline

        pipeline(read(args.input), out)
        return
    if cmd in ("sample", "resume"):
        from .experiment import check, sample
        from .engine import execute
        from .verify import review
        from ..r3.records import match

        need(
            (out / "schedule.json").is_file() if cmd == "resume" else not out.exists(),
            "FOLDER",
        )
        states = check()
        rows = execute(out, "formal", states, sample(), digest(read(A / "freeze.json")))
        for m in rows:
            rel = Path("shards") / (m["key"] + ".gz")
            match(
                read(out / rel)["score"], read(A / "formal" / rel)["score"], "ORIGINAL"
            )
        info = review(out, sample_only=True)
        save(out / "receipt.json", info)
        return
    out.mkdir(parents=True, exist_ok=False)
    if cmd == "retrospective":
        from .retrospective import perform

        perform("holdout", out)
        return
    from . import acceptance

    if cmd == "identity":
        acceptance.identity(out)
    if cmd == "cascades":
        print(acceptance.circuits(out, True))
    if cmd in ("all", "legacy"):
        acceptance.legacy.legacy(OLD, out / "legacy" if cmd == "all" else out)
    if cmd in ("all", "records"):
        acceptance.records(out / "revision" if cmd == "all" else out)


if __name__ == "__main__":
    main()
