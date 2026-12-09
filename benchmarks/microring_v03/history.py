"""Reanalyse the released v0.2 case records, with optional original judge transcripts."""
from collections import Counter, defaultdict
from benchmarks.microring_v02.common import PUBLIC as OLD, STATE as OLD_STATE, json_digest, write_json
from benchmarks.microring_v02.report import matched, csv_publish
from benchmarks.microring_v02.runner import iter_gzip
from .settings import OUT


def review():
    rows = list(iter_gzip(OLD / "sealed/cases.jsonl.gz"))
    where = OUT / "history"
    counts = {}
    for method in ("fixed", "eig", "menu"):
        capable = [r for r in rows if r["budget"] == 2 and r["method"] == method and r["opening_capable"]]
        counts[method] = [sum(r["joint_success"] for r in capable), len(capable)]
    assert counts == {"fixed": [623,656], "eig": [621,656], "menu": [50,656]}
    pairs = matched(rows)
    csv_publish(where/"recomputed-paired.csv", pairs)
    cells = defaultdict(list)
    for r in rows:
        if r["budget"] in (2,4) and r["method"] in ("menu","fixed","eig","joint","fixed_single"):
            cells[r["mechanism"],r["difficulty"],r["budget"],r["method"],",".join(r["actions"])].append(r)
    csv_publish(where/"paths.csv", [
        dict(zip(("mechanism","level","budget","method","actions"),key),
             cases=len(vals), cost=vals[0]["cost"], active_stop=sum(r["cost"]<r["budget"] for r in vals),
             dual=sum(r["abstained"] for r in vals), split_calls=sum(r["failure_model_call"] for r in vals),
             joint=sum(r["joint_success"] for r in vals), rmse=sum(r["field_rmse"] for r in vals)/len(vals))
        for key,vals in sorted(cells.items())])
    evidence = {}
    for part in sorted((OLD_STATE/"runs").glob("sealed-*/part-*.gz")):
        for r in iter_gzip(part):
            if "score" not in r or r["score"]["budget"] != 4:
                continue
            s = r["score"]
            key = (s["mechanism"],s["difficulty"])
            if key not in (("S1","low"),("S3","high"),("S4","mid")) or r["method"] not in ("fixed","eig","fixed_single","menu"):
                continue
            if (key,r["method"]) in evidence or s["strict"] or (key[0]=="S4" and not s["detectable_split"]):
                continue
            events=r["events"]
            evidence[key,r["method"]] = {"cell":key,"method":r["method"],"events":events,
                                          "score":s,"fit":"single only" if r["method"]=="fixed_single" else "four candidates"}
    write_json(where/"examples.json", list(evidence.values()))
    result = {"budget2":counts,"records":len(rows),"groups":len({r["group"] for r in rows}),
              "paired_recomputed":len(pairs),"raw_trace_examples":len(evidence),
              "s2_high_b4":{m:sum(r["unsupported_unique"] for r in rows if (r["mechanism"],r["difficulty"],r["budget"],r["method"])==("S2","high",4,m)) for m in ("eig","fixed")}}
    write_json(where/"audit.json",result)
    return result
