"""Root entry point for the OptoBench v0.2 benchmark."""

import argparse
import os
import sys
from pathlib import Path

# Set before importing numeric libraries or spawning a case worker.
for variable in ("OPENBLAS_NUM_THREADS","VECLIB_MAXIMUM_THREADS","OMP_NUM_THREADS"):
    os.environ.setdefault(variable,"1")

from .common import CONFIG, encode, frozen_spec
from . import measurements, report, runner, submit
from .physics import regression


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest="command",required=True)
    for key in ("run","verify"):
        work=subs.add_parser(key)
        work.add_argument("--suite",choices=("smoke","development","sealed"),required=True)
        work.add_argument("--limit",type=int)
        work.add_argument("--workers",type=int,default=4)
        work.add_argument("--max-shards",type=int)
        work.add_argument("--local-report",action="store_true")
    fetch=subs.add_parser("download")
    fetch.add_argument("--source",choices=("A","B","both"),default="both")
    fetch.add_argument("--raw-b",action="store_true")
    data=subs.add_parser("measured")
    data.add_argument("--source",choices=("A","B","both"),default="both")
    data.add_argument("--raw-b",action="store_true")
    data.add_argument("--development",action="store_true")
    open_session=subs.add_parser("interact")
    open_session.add_argument("--budget",type=int,choices=CONFIG["budgets"],default=2)
    open_session.add_argument("--out",type=Path,required=True)
    open_session.add_argument("--timeout",type=float,default=45.)
    open_session.add_argument("participant",nargs=argparse.REMAINDER)
    mark=subs.add_parser("score")
    mark.add_argument("--submission",type=Path,required=True)
    mark.add_argument("--published-demo",action="store_true")
    subs.add_parser("freeze")
    plot=subs.add_parser("plots")
    plot.add_argument("--examples-only",action="store_true")
    model=subs.add_parser("external-model")
    model.add_argument("--pilot",action="store_true")
    args=parser.parse_args(argv)
    try:
        if args.command=="freeze":
            runner.freeze_plan()
        elif args.command=="download":
            print(encode(measurements.download(args.source,args.raw_b)))
        elif args.command=="measured":
            if not args.development:
                frozen_spec()
            print(encode(measurements.replay_measurements(
                args.source,public=not args.development,raw_b=args.raw_b)[0]))
        elif args.command in ("run","verify"):
            root,info,specs=runner.run_jobs(args.suite,args.limit,args.workers,args.max_shards,args.command=="verify")
            if args.command=="run" and all(job[0].is_file() for job in specs):
                public=args.suite!="smoke" and not args.limit and not args.local_report
                path,gates=report.simulation(root,info,specs,public)
                print(encode({"output":str(path),"expert_gates":gates}))
                if args.suite=="sealed":
                    return 0 if all(gate["pass"] for gate in gates.values()) else 1
        elif args.command=="interact":
            parts=args.participant
            if parts and parts[0]=="--":
                parts=parts[1:]
            if not parts:
                parser.error("interact requires an executable after --")
            print(encode(submit.collect(parts,args.budget,args.out,args.timeout)))
        elif args.command=="score":
            print(encode(submit.score_submission(args.submission,args.published_demo)))
        elif args.command=="plots":
            from .plots import main as render
            render(args.examples_only)
        elif args.command=="external-model":
            from .external import main as evaluate_model
            evaluate_model(args.pilot)
    except (OSError,ValueError,RuntimeError) as error:
        print(f"microring v0.2: {error}",file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
