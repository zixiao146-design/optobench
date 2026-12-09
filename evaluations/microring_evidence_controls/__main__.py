"""Run the controls study from the repository root."""
import argparse
import json
import tempfile
from pathlib import Path
from .common import STATE,OUT,HERE,read_json,write_json
from .artifacts import files,publish,public_example
from .trial import run
from .analysis import summary


def release(rows,where):
    result=summary(rows,where)
    publish(rows,where)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=("history","history-example","smoke","pilot","modelcal","development","design","freeze","blind","verify","score","example","live"))
    p.add_argument("--name",default="split-gain")
    p.add_argument("--receipt",type=Path)
    arg=p.parse_args();s=arg.stage
    if s=="history":
        from .history import run as historical
        v=historical()
    elif s=="history-example":
        from evaluations.microring_qwen.checks.public_trace import check
        from evaluations.microring_qwen.common import HERE as earlier
        check(read_json(earlier/"results/blind/traces/failure.json"))
        saved=read_json(HERE/"results/history/audit.json")
        v={k:saved[k] for k in ("trace","rows","A_doublet_probability","purchased_v03_model_distance","budget_model_distance")}
    elif s=="smoke":
        from .tests.test_controls import smoke
        v=smoke()
    elif s in ("pilot","modelcal","live"):
        if s=="live" and any((STATE/s).glob("*/group.json")):
            raise SystemExit("live needs a new OPTO_CONTROLS_STATE")
        rows=run(s)
        v={"groups":len({r["group"] for r in rows}),"sessions":len(rows),"valid":sum(r["valid"] for r in rows),
           "model_calls":sum(r["arm"].startswith("Q") for r in rows),"model_seconds":sum(r["model_seconds"] for r in rows)}
        if s=="live":
            v["error"]=rows[0]["error"]
            if arg.receipt:write_json(arg.receipt,v)
            if not rows[0]["valid"]:raise SystemExit(v["error"])
    elif s=="development":
        from .design import design_data
        v={"numeric_groups":[len(rows) for rows in design_data()]}
    elif s=="design":
        from .design import make
        v=make()
    elif s=="freeze":
        from .freeze import freeze
        v={k:v for k,v in freeze().items() if k!="files"}
    elif s=="blind":
        v=release(run("blind"),OUT/"blind")
    elif s=="score":
        from .independent import audit
        v=audit(HERE/"results/blind")
    elif s=="verify":
        from .independent import audit
        with tempfile.TemporaryDirectory(prefix="optobench-controls-") as work:
            target=Path(work)
            v=release(run("blind",True),target)
            hashes=files(target);expected=files(HERE/"results/blind")
            bad=[k for k in set(hashes)|set(expected) if hashes.get(k)!=expected.get(k)]
            if bad:raise ValueError("independent raw replay differs: "+str(bad))
            v.update(files=hashes,independent=audit(target),raw_files=read_json(target/"archive.json")["files"])
    else:v=public_example(arg.name)
    if arg.receipt:write_json(arg.receipt,v)
    print(json.dumps(v,sort_keys=True,ensure_ascii=False,allow_nan=False))


if __name__=="__main__":main()
