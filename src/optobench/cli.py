"""OptoBench judge commands and third-party submission interface."""

import argparse
import json
import math
import re
import secrets
import shutil
from pathlib import Path

from . import __version__
from .microring.config import CONFIG, CONDITIONS
from .microring.data import validate_corpus
from .microring.protocol import Session, replay
from .microring.reference import verify_physics
from .microring.run import SPLITS, replay_archive
from .microring.scoring import score
from .microring.storage import bind, corpus, digest, read_jsonl, save_freeze, state_dir, write_jsonl
from .microring.transport import encode, run_participant


def interact(args, root, private):
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        raise ValueError("timeout must be positive and finite")
    command = args.program.copy()
    if command and command[0] == "--":
        command.pop(0)
    if not command or (executable := shutil.which(command[0])) is None:
        raise ValueError("provide an executable after --")
    command[0] = str(Path(executable).resolve()) if not Path(executable).is_absolute() else executable
    cases, manifest = corpus(args.split, root, private)
    case = secrets.choice([item for item in cases if item.condition == args.condition])
    session = Session(case, args.budget)
    run_participant(command, session, timeout=args.timeout)
    bind(private, session, args.split, manifest)
    write_jsonl(args.out, session.events)
    return {"submission": str(args.out), "case_id": session.session_id, "status": "submitted"}


def score_submission(args, root, private):
    events = read_jsonl(args.submission)
    try:
        case_id = events[0]["message"]["case_id"]
    except (IndexError, KeyError, TypeError) as error:
        raise ValueError("no session ID in submission") from error
    if not isinstance(case_id, str) or re.fullmatch(r"[0-9a-f]{32}", case_id) is None:
        raise ValueError("invalid session ID")
    if args.development_case is None:
        binding = json.loads((private / "sessions" / f"{case_id}.json").read_text(encoding="utf-8"))
        cases, manifest = corpus(binding["split"], root, private)
        if manifest["dataset_sha256"] != binding["dataset_sha256"]:
            raise ValueError("case binding was issued for another corpus")
        if digest(encode(events).encode()) != binding["transcript_sha256"]:
            raise ValueError("submission differs from the recorded transcript")
        chosen_id, budget = binding["case_id"], binding["budget"]
    else:
        # Explicitly restricted to the public development partition.
        cases, _ = corpus("development", root, private)
        chosen_id, budget = args.development_case, events[0]["message"].get("budget")
    case = next((item for item in cases if item.case_id == chosen_id), None)
    if case is None:
        raise ValueError("registered case is absent from the corpus")
    result = {"case_id": case_id, **score(replay(case, budget, case_id, events))}
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(prog="optobench", description=__doc__)
    parser.add_argument("--version", action="version", version=f"OptoBench {__version__}")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="checkout with the freeze files")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("freeze", help="write the version's immutable source manifest")
    generate = commands.add_parser("generate", help="generate and verify a judge-side corpus")
    generate.add_argument("--split", required=True, choices=("development", "sealed"))

    interactive = commands.add_parser("interact", help="collect a JSONL submission from a program")
    interactive.add_argument("--split", choices=("development", "sealed"), default="development")
    interactive.add_argument("--condition", choices=CONDITIONS, required=True)
    interactive.add_argument("--budget", choices=CONFIG["budgets"], type=int, required=True)
    interactive.add_argument("--out", type=Path, required=True)
    interactive.add_argument("--timeout", type=float, default=20.0)
    interactive.add_argument("program", nargs=argparse.REMAINDER)

    grading = commands.add_parser("score", help="replay and independently score a submission")
    grading.add_argument("--submission", type=Path, required=True)
    grading.add_argument("--out", type=Path)
    grading.add_argument("--development-case", help="explicit public development replay binding")

    archive = commands.add_parser("replay-run", help="verify all decisions and scores in a judge archive")
    archive.add_argument("--suite", choices=SPLITS, required=True)
    archive.add_argument("--archive", type=Path, help="private archive, defaults to the suite's latest")
    args = parser.parse_args(argv)
    root, private = args.root.resolve(), state_dir()
    try:
        if args.command == "freeze":
            result = {"freeze_sha256": save_freeze(root)}
        elif args.command == "generate":
            verify_physics()
            cases, result = corpus(args.split, root, private, create=True)
            validate_corpus(cases, CONFIG["pairs_per_condition"][args.split])
        elif args.command == "interact":
            result = interact(args, root, private)
        elif args.command == "score":
            result = score_submission(args, root, private)
        else:
            result = {"replayed_sessions": replay_archive(root, args.suite, private, args.archive)}
    except (OSError, ValueError, StopIteration) as error:
        parser.exit(2, f"optobench: {error}\n")
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0
