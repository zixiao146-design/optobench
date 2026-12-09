"""Independent audit of released primary endpoints. Reads public CSV, never prediction code."""
import argparse
import csv
import json
import math
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np


def load_table(path):
    with path.open(encoding="utf8",newline="") as stream:
        return list(csv.DictReader(stream))


def audit(directory):
    scores=load_table(directory/"groups.csv")
    pairs=load_table(directory/"paired.csv")
    metrics=load_table(directory/"metrics.csv")
    by_group=defaultdict(dict)
    for row in scores:
        arm=row["arm"]
        if arm not in ("A","B","C","D"):
            continue
        group=row["group"]
        assert arm not in by_group[group]
        by_group[group][arm]=row
        if row["valid"]=="True":
            y=int(row["true_under"]=="True")
            correct=row["verdict"]==("under" if y else "over")
            assert math.isclose(float(row["brier"]),(float(row["p"])-y)**2,abs_tol=1e-14)
            prediction=float(row["rmse"])<=float(row["cutoff"])
            assert (row["prediction"]=="True")==prediction
            joint=(row["eligible"]=="True" and correct and prediction)
            assert (row["correct_dual"]=="True")==(row["sufficient"]=="False" and row["verdict"]=="undetermined")
        else:
            joint=False
        assert (row["joint"]=="True")==joint
    strata=defaultdict(list)
    for group,arms in sorted(by_group.items()):
        assert set(arms)==set("ABCD")
        assert all(len({r[key] for r in arms.values()})==1 for key in
                   ("eligible","sufficient","true_under","budget","opening_sha256","evidence_sha256","cost","actions","order"))
        strata[arms["A"]["cell"]].append(arms)
    for cell,trials in strata.items():
        assert abs(sum(t["B"]["order"].startswith("under") for t in trials)*2-len(trials))<=1
        assert len(set(Counter(t["B"]["budget"] for t in trials).values()))==1
    def weight(cell):
        return 1/(48 if cell.startswith("S3/") else 12)
    assert math.isclose(sum(weight(c) for c in strata),1.)
    checks={}
    for left,right in (("C","B"),("C","D"),("D","B"),("A","B"),("A","C")):
        row=next(r for r in pairs if r["left"]==left and r["right"]==right)
        rng=np.random.default_rng(574318)
        num=np.zeros(4001)
        den=np.zeros(4001)
        natural=np.zeros(4,int)
        for c,grps in sorted(strata.items()):
            capable=np.array([t["A"]["eligible"]=="True" for t in grps],int)
            yes=np.array([t[left]["joint"]=="True" for t in grps],int)
            other=np.array([t[right]["joint"]=="True" for t in grps],int)
            n=len(grps)
            counts=np.vstack((np.ones(n),rng.multinomial(n,[1/n]*n,size=4000)))
            den+=weight(c)/n*(counts@capable)
            num+=weight(c)/n*(counts@(capable*(yes-other)))
            for i,(u,v) in enumerate(((1,1),(1,0),(0,1),(0,0))):
                natural[i]+=sum(capable*(yes==u)*(other==v))
        values=num/den
        l,h=map(float,np.quantile(values[1:],[.025,.975]))
        assert tuple(map(int,natural))==tuple(int(row[c]) for c in ("both","left_only","right_only","neither"))
        for a,b in zip((values[0],l,h),("estimate","ci_low","ci_high"),strict=True):
            assert math.isclose(a,float(row[b]),abs_tol=2.e-12)
        checks[left+"-"+right]={"natural_four_cells":natural.tolist(),"weighted_difference":float(values[0]),"ci":[l,h]}
    for arm in "ABCD":
        data=[arms[arm] for arms in by_group.values()]
        for name,op in (("joint",lambda r:(r["joint"]=="True",r["eligible"]=="True")),
                        ("correct_dual",lambda r:(r["correct_dual"]=="True",r["sufficient"]=="False")),
                        ("unsupported_unique",lambda r:(r["unsupported_unique"]=="True",r["sufficient"]=="False")),
                        ("protocol_error",lambda r:(r["valid"]=="False",True))):
            kk,nn=map(sum,zip(*(op(r) for r in data),strict=True))
            reported=next(r for r in metrics if r["arm"]==arm and r["metric"]==name)
            assert (kk,nn)==(int(reported["numerator"]),int(reported["denominator"]))
    return {"groups":len(by_group),"cells":len(strata),"primary_arm_rows":len(by_group)*4,
            "paired_checks":checks,"arm_denominators_checked":16}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path,nargs="?",default=Path(__file__).resolve().parents[1]/"results/blind")
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    result=json.dumps(audit(args.directory),ensure_ascii=False,indent=2)+"\n"
    if args.out:
        args.out.write_text(result,encoding="utf8")
    print(result,end="")
