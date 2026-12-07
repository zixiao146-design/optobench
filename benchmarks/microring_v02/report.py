"""Numerical summaries for independent parameter groups and matched comparisons."""

import csv
from collections import defaultdict

import numpy as np

from .common import CONFIG, PUBLIC, atomic, read_json, write_json
from .grade import expert_gates
from .physics import regression
from .runner import public_matrix, write_gzip


def csv_publish(path, rows):
    if not rows:
        return
    keys=list(dict.fromkeys(key for row in rows for key in row))

    def write(temp):
        with temp.open("w",encoding="utf-8",newline="") as output:
            writer=csv.DictWriter(output,fieldnames=keys,lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    atomic(path,write)


def mean(rows,key):
    values=[row[key] for row in rows if key in row and row[key] is not None]
    return float(np.mean(values)) if values else None


def aggregate(rows):
    capable=[r for r in rows if r["opening_capable"]]
    incapable=[r for r in rows if not r["opening_capable"]]
    seen=[r for r in rows if not r["observed_capable"]]
    split=[r for r in rows if r["detectable_split"]]
    single=[r for r in rows if not r["split_injected"]]
    return {
        "groups":len({r["group"] for r in rows}),"cases":len(rows),
        "capable":len(capable),"statistical_or_strict_uncertain":len(incapable),
        "strict":sum(r["strict"] for r in rows),
        "joint_success":mean(capable,"joint_success"),
        "incapable_unique":mean(incapable,"unsupported_unique"),
        "observed_unsupported_unique":mean(seen,"observed_unsupported_unique"),
        "capable_abstention":mean(capable,"abstained"),
        "brier":mean(rows,"brier"),"field_rmse":mean(rows,"field_rmse"),
        "normalized_field_rmse":mean(rows,"normalized_field_rmse"),
        "field_scale_floor_fraction":mean(rows,"scale_floor_used"),"cost":mean(rows,"cost"),
        "detectable_splits":len(split),"split_recall":mean(split,"failure_model_call"),
        "single_false_positive":mean(single,"failure_model_call"),
    }


def summaries(rows):
    cells=defaultdict(list)
    for r in rows:
        cells[r["mechanism"],r["difficulty"],r["budget"],r["method"]].append(r)
        cells["all","all",r["budget"],r["method"]].append(r)
    return [
        {"mechanism":k[0],"difficulty":k[1],"budget":k[2],"method":k[3],**aggregate(items)}
        for k,items in sorted(cells.items())
    ]


def bootstrap(delta):
    vector=np.asarray(delta,float)
    rng=np.random.default_rng(CONFIG["bootstrap_seed"])
    chosen=rng.integers(0,len(vector),size=(CONFIG["bootstrap_draws"],len(vector)))
    lower,upper=np.quantile(np.mean(vector[chosen],axis=1),[.025,.975])
    return float(np.mean(vector)),float(lower),float(upper)


def matched(rows):
    methods=[("eig","menu"),("joint","fixed"),("fixed","fixed_single"),("joint","scrambled")]
    look={(row["case"],row["budget"],row["method"]):row for row in rows}
    combos=defaultdict(list)
    for a,b in methods:
        for (case,budget,method), left in look.items():
            if method!=a or (case,budget,b) not in look:
                continue
            right=look[case,budget,b]
            for loc in [left["mechanism"],"all"]:
                for metric in ("field_rmse","cost","joint_success","brier","failure_model_call"):
                    if metric=="joint_success" and not left["opening_capable"]:
                        continue
                    combos[a,b,budget,loc,metric,left["group"]].append(float(left[metric])-float(right[metric]))
    clusters=defaultdict(list)
    for k,v in sorted(combos.items()):
        clusters[k[:-1]].append(float(np.mean(v)))
    output=[]
    for (a,b,budget,mech,metric), group_vector in sorted(clusters.items()):
        average,lower,upper=bootstrap(group_vector)
        output.append({"method":a,"control":b,"budget":budget,"mechanism":mech,"metric":metric,
                       "groups":len(group_vector),"delta":average,"low":lower,"high":upper})
    return output


def simulation(root,info,specs,public=True):
    rows=public_matrix(root,info,specs)
    where=(PUBLIC/info["suite"]) if public else root/"public"
    status=read_json(root/"status.json")
    gates=expert_gates(rows)
    write_json(where/"manifest.json",{**info,"code_sha":status["code_sha"],
               "seconds":status["seconds_accumulated"],"shards":status["shards"],
               "shard_bytes":status["shard_bytes"],"sessions":len(rows),
               "cases":len({x["case"] for x in rows}),"expert_gates":gates,
               "regression":regression()})
    csv_publish(where/"summary.csv",summaries(rows))
    csv_publish(where/"paired.csv",matched(rows))
    write_gzip(where/"cases.jsonl.gz",rows)
    return where,gates
