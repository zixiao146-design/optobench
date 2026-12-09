"""Run from the repository root with python -m evaluations.microring_qwen."""
import argparse
import csv
import json
import tempfile
import time
from pathlib import Path
from .common import HERE,OUT,STATE,file_digest,read_json,write_json


def risk_figure(out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker as ticker
    rows=list(csv.DictReader((out/"risk-coverage.csv").open()))
    colors={"A":"#20282d","B":"#ac5429","C":"#007779","D":"#635baa"}
    labels={"A":"A  Numerical","B":"B  Original Qwen","C":"C  Evidence table","D":"D  Format control"}
    with plt.rc_context({"svg.hashsalt":"optobench-qwen-risk-v1","font.size":10,"font.family":"DejaVu Sans"}):
        fig,ax=plt.subplots(figsize=(6.9,3.9),layout="constrained")
        for arm in colors:
            series=[v for v in rows if v["arm"]==arm]
            ax.plot([100*float(v["coverage"]) for v in series],[100*float(v["weighted_risk"]) for v in series],
                    label=labels[arm],color=colors[arm],lw=2,linestyle={"B":"--","D":":"}.get(arm,"-"))
        ax.axvline(50,color="#8d9798",lw=.8)
        ax.set(xlabel="Coverage of independent groups (%)",ylabel="Error among covered groups (%)",xlim=(3,101),ylim=(-2,102))
        ax.yaxis.set_major_locator(ticker.MultipleLocator(20))
        ax.spines[["right","top"]].set_visible(False)
        ax.grid(axis="y",alpha=.2)
        ax.legend(frameon=False,loc="upper left",ncol=2)
        fig.savefig(out/"risk-coverage.svg",metadata={"Date":None})
        plt.close(fig)


def report_tables(rows,dest):
    from .statistics import summarize
    from .artifacts import published
    result=summarize(rows,dest)
    published(rows,dest)
    risk_figure(dest)
    return result


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage",choices=("example","history","pilot","promptcheck","design","freeze","blind","verify","replay","live"))
    ap.add_argument("--trace",choices=("success","failure","selection"),default="success")
    ap.add_argument("--receipt",type=Path)
    args=ap.parse_args()
    stage=args.stage
    started=time.monotonic()
    from .experiment import execute,run_group,identity
    from .artifacts import files_at
    from .lock import freeze,official
    if stage=="example":
        from .history import demo
        result={k:{"opening":v["events"][0]["initial"],"evidence":[e for e in v["events"] if e["type"]=="observation"],
                   "score":v["score"]} for k,v in demo().items()}
    elif stage=="history":
        from .history import review
        result=review()
    elif stage in ("pilot","promptcheck","live"):
        if stage=="live" and any((STATE/"live").glob("*/group.json")):
            raise SystemExit("live requires a fresh OPTO_MODEL_STATE; preserved requests are never overwritten")
        rows=execute(stage)
        result={"stage":stage,"groups":len({r["group"] for r in rows}),"sessions":len(rows),
                "calls":sum(r["calls"] for r in rows),"valid":sum(r["valid"] for r in rows),"identity":identity()}
        if stage=="live":
            result.update(seconds=rows[0]["seconds"],error=rows[0]["error"],evidence_sha256=rows[0]["evidence_sha256"])
            if not rows[0]["valid"]:
                if args.receipt:
                    write_json(args.receipt,result)
                raise SystemExit("fresh model request failed: "+str(rows[0]["error"]))
    elif stage=="design":
        from .design import choose
        result=choose()
    elif stage=="freeze":
        binding=freeze()
        result={k:v for k,v in binding.items() if k!="files"}
    elif stage=="blind":
        result=report_tables(execute("blind"),OUT/"blind")
    elif stage=="verify":
        with tempfile.TemporaryDirectory(prefix="optobench-qwen-score-") as temp:
            dest=Path(temp)
            result=report_tables(execute("blind",verify=True),dest)
            actual=files_at(dest)
            expected=files_at(HERE/"results/blind")
            different=sorted(k for k in set(expected)|set(actual) if actual.get(k)!=expected.get(k))
            if different:
                raise ValueError("clean rescore differs: "+str(different))
            result.update(identical_files=actual,raw_file_count=read_json(dest/"archive.json")["files"],
                          raw_commitment=read_json(dest/"archive.json")["sha256"],elapsed_seconds=round(time.monotonic()-started,3))
    else:
        name=args.trace
        item=read_json(HERE/"results/blind/traces/index.json")[name]
        if item["published"]:
            seed,rec=next((seed,rec) for seed,rec in official() if rec["group"]==item["group"])
            rows=run_group("blind",seed,rec,True)
            target=read_json(HERE/f"results/blind/traces/{name}.json")
            bundle=read_json(STATE/"blind"/rec["group"]/"group.json")
            for arm,data in target["sessions"].items():
                assert data["public_events"]==bundle[arm]["events"]
                assert data["judge_score"]==next(r for r in rows if r["arm"]==arm)
            result={"group":rec["group"],"reason":item["criterion"],"replayed":list(target["sessions"])}
        else:
            result=item
    if args.receipt:
        write_json(args.receipt,result)
    print(json.dumps(result,ensure_ascii=False,sort_keys=True,allow_nan=False))


if __name__=="__main__":
    main()
