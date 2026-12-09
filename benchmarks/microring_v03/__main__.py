"""OptoBench v0.3 independent offline entry point."""
import argparse
import os
from pathlib import Path
import sys
import tempfile
import time

for key in ("OPENBLAS_NUM_THREADS","VECLIB_MAXIMUM_THREADS","OMP_NUM_THREADS"):
    os.environ.setdefault(key,"1")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    subs=p.add_subparsers(dest="cmd",required=True)
    for name in ("history","pilot","smoke","development","freeze","sealed","measured","external","verify",
                 "resume-test","plots","_shards"):
        sub=subs.add_parser(name)
        sub.add_argument("--workers",type=int,default=6)
    sub=subs.add_parser("interact")
    sub.add_argument("--fixture",choices=("paid","stop","sealed"),default="sealed")
    sub.add_argument("--budget",type=int,choices=range(5),default=2)
    sub.add_argument("--out",required=True,type=Path)
    sub.add_argument("participant",nargs=argparse.REMAINDER)
    sub=subs.add_parser("score")
    sub.add_argument("--submission",type=Path,required=True)
    sub.add_argument("--fixture",choices=("paid","stop"))
    args=p.parse_args()
    scratch=None
    if args.cmd=="verify" and "OPTOBENCH_V03_RESULTS" not in os.environ:
        scratch=tempfile.TemporaryDirectory(prefix="optobench-v03-rescore-")
        os.environ["OPTOBENCH_V03_RESULTS"]=scratch.name
    from benchmarks.microring_v02.common import encode,file_digest
    from . import analysis,design,history,lock,matrix,measured,model_trial,submission
    from .settings import HERE,OUT
    t=time.monotonic()
    cmd=args.cmd
    if cmd=="history":
        result=history.review()
    elif cmd=="pilot":
        result={"sim":design.pilot(),"historical_wings":measured.measured_pilot()}
    elif cmd in ("smoke","development","sealed"):
        if cmd=="development":
            design.development(args.workers)
        result=matrix.run(cmd,args.workers)
        result.update(analysis.publish(matrix.records(cmd,args.workers,trace=cmd=="sealed"),cmd))
    elif cmd=="freeze":
        result=lock.freeze()
        result={k:result[k] for k in ("source_commit","mapping","binding_sha256")}
    elif cmd=="_shards":
        result=matrix.run("smoke",args.workers)
    elif cmd=="measured":
        result=measured.measured()
    elif cmd=="external":
        result=model_trial.run()
    elif cmd=="interact":
        prog=args.participant[1:] if args.participant[:1]==["--"] else args.participant
        if not prog:
            p.error("provide participant executable after --")
        result=submission.collect(prog,args.budget,args.out,args.fixture)
    elif cmd=="score":
        result=submission.read_score(args.submission,args.fixture)
    elif cmd=="resume-test":
        from .resume import trial
        result=trial()
    elif cmd=="plots":
        from .figures import render
        result=render()
    elif cmd=="verify":
        if OUT==HERE/"results":
            raise ValueError("independent output directory required")
        sim=analysis.publish(matrix.records("sealed",args.workers,verify=True,trace=True),"sealed")
        real=measured.measured(verify=True)
        ext=model_trial.run(verify=True)
        counts={}
        for folder in ("sealed","measured","external"):
            ref=HERE/"results"/folder
            names=sorted(f.name for f in ref.iterdir() if f.is_file())
            if not names or names!=sorted(p.name for p in (OUT/folder).iterdir()):
                raise ValueError(f"published inventory differs in {folder}")
            for name in names:
                if file_digest(ref/name)!=file_digest(OUT/folder/name):
                    raise ValueError(f"independent output differs: {folder}/{name}")
            counts[folder]=len(names)
        result={"independently_verified_files":counts,"simulation":sim,"measured":real,"external":ext}
    print(encode({"command":cmd,"seconds":round(time.monotonic()-t,3),"result":result}),flush=True)
    if scratch:
        scratch.cleanup()


if __name__=="__main__":
    main()
