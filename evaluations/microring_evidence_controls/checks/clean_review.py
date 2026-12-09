"""Run the independent review from a clean checkout, a read-only archive and an isolated live directory."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from ..common import HERE, ROOT, STATE, file_digest, read_json, write_json
from ..artifacts import files


def run(directory):
    directory.mkdir(parents=True, exist_ok=True)
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()
    if git("status","--porcelain"):
        raise RuntimeError("review checkout has uncommitted files")
    frozen=read_json(HERE/"freeze.json")
    private=[STATE/"assignment.json",*(STATE/"blind").rglob("*")]
    if not private[0].is_file() or any(p.stat().st_mode & 0o222 for p in [STATE,STATE/"blind",*private]):
        raise RuntimeError("the review requires a read-only copy of the complete archive")
    env={**os.environ,"OPENBLAS_NUM_THREADS":"1","VECLIB_MAXIMUM_THREADS":"1","PYTHONNOUSERSITE":"1"}
    base="evaluations.microring_evidence_controls"
    records=[]
    def invoke(name,args,fresh=None):
        command=[sys.executable,"-m",*map(str,args)]
        started=time.monotonic()
        with (directory/(name+".log")).open("w") as stream:
            item=subprocess.run(command,cwd=ROOT,env={**env,**(fresh or {})},stdout=stream,stderr=subprocess.STDOUT)
        records.append({"step":name,"command":["python",*command[1:]],"exit":item.returncode,
                        "seconds":round(time.monotonic()-started,3)})
        print(name,item.returncode,records[-1]["seconds"],flush=True)
        if item.returncode:
            raise RuntimeError((directory/(name+".log")).read_text()[-3000:])
    invoke("environment",["pip","check"])
    for label,where in (("v01","tests"),("v02","benchmarks/microring_v02/tests"),
                        ("v03","benchmarks/microring_v03/tests"),("original-study","evaluations/microring_qwen/tests")):
        invoke(label,["unittest","discover","-s",where,"-q"])
    invoke("controls",["unittest",base+".tests.test_controls","-q"])
    invoke("smoke",[base,"smoke"])
    invoke("legacy-published",["evaluations.microring_qwen.checks.published_scores"])
    invoke("historical-example",[base,"history-example"])
    invoke("raw-rescore",[base,"verify","--receipt",directory/"rescore.json"])
    invoke("independent-public",[base,"score","--receipt",directory/"public.json"])
    invoke("wire-boundary",[base+".checks.wire","--receipt",directory/"wire.json"])
    invoke("agreements",[base+".checks.discordances","--out",directory/"tables"])
    if files(directory/"tables")!=files(HERE/"results/diagnostics"):
        raise ValueError("descriptive matched-device files differ")
    invoke("chinese-tables",[base+".checks.tables","--out",directory/"tables.md"])
    if file_digest(directory/"tables.md")!=file_digest(HERE/"tables.md"):
        raise ValueError("Chinese numeric tables differ")
    if read_json(HERE/"results/figure/source.json")["sha256"]!=file_digest(HERE/"results/blind/performance.csv"):
        raise ValueError("plotted source commitment differs")
    for name in read_json(HERE/"results/blind/examples/index.json"):
        invoke("example-"+name,[base,"example","--name",name])
    live_state=directory/"fresh-state"
    if (directory/"live.json").exists():
        raise ValueError("fresh-state receipt already exists; use that receipt to audit previous calls")
    invoke("fresh-inference",[base,"live","--receipt",directory/"live.json"],{"OPTO_CONTROLS_STATE":str(live_state)})
    assert read_json(directory/"live.json")["valid"]==1
    if git("status","--porcelain"):
        raise RuntimeError("review modified checkout")
    return {"results_commit":git("rev-parse","HEAD"),"clean_before_and_after":True,"read_only_inputs":True,
            "binding_sha256":file_digest(STATE/"assignment.json"),"freeze_source_commit":frozen["source_commit"],
            "frozen_model":frozen["ollama"],"raw_and_published":read_json(directory/"rescore.json"),
            "public_calculation":read_json(directory/"public.json"),"wire":read_json(directory/"wire.json"),
            "fresh_development_inference":read_json(directory/"live.json"),"fresh_record_sha256":files(live_state),
            "steps":records,"python_version":sys.version}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work",required=True,type=Path)
    parser.add_argument("--receipt",required=True,type=Path)
    args=parser.parse_args()
    write_json(args.receipt,run(args.work.resolve()))
