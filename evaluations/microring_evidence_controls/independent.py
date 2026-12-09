"""Recalculate the two registered comparisons from public decisions, without a fitter or aggregation imports."""
import csv
import math
from collections import Counter,defaultdict
import numpy as np


def table(p):
    with p.open(encoding="utf8",newline="") as stream:return list(csv.DictReader(stream))


def audit(root):
    public=table(root/"groups.csv")
    trials=defaultdict(dict)
    for r in public:
        if r["panel"]=="main":trials[r["group"]][r["arm"]]=r
        if r["valid"]=="True":
            correct=r["verdict"]==("under" if r["true_under"]=="True" else "over")
            assert correct==(r["correct_branch"]=="True")
            assert math.isclose(float(r["brier"]),(float(r["p"])-(r["true_under"]=="True"))**2,abs_tol=1e-12)
            assert (r["joint"]=="True")==bool(r["eligible"]=="True" and correct and float(r["rmse"])<=float(r["cutoff"]))
        else:assert r["joint"]=="False"
    ids=sorted(trials);arms=list(trials[ids[0]])
    cells=defaultdict(list)
    for i,k in enumerate(ids):
        g=trials[k]
        assert len({r["evidence_sha256"] for r in g.values()})==1 and len({r["cost"] for r in g.values()})==1
        for q,r in (("Qold","Min"),("Qold","Rold"),("Qextra","Rextra"),("Qsingle","Rsingle"),("Qecho","Recho")):
            assert g[q]["packet_sha256"]==g[r]["packet_sha256"]
        cells[g["A"]["cell"]].append(i)
    rng=np.random.default_rng(711036)
    w=np.zeros((4001,len(ids)))
    for c,ix in sorted(cells.items()):
        size=len(ix)
        one=1/(48 if c.startswith("S3/") else 12)/size
        w[0,ix]=one
        w[1:,ix]=one*rng.multinomial(size,[1/size]*size,size=4000)
    def at_coverage(arm):
        scores=[trials[k][arm] for k in ids]
        def certainty(i):
            return max(float(scores[i]["p"]),1-float(scores[i]["p"])) if scores[i]["valid"]=="True" else -1.
        order=sorted(range(len(ids)),key=lambda i:(-certainty(i),ids[i]))
        bad=np.array([r["valid"]!="True" or r["sufficient"]!="True" or (float(r["p"])>=.5)!=(r["true_under"]=="True") for r in scores])
        used=np.zeros(len(w));error=np.zeros(len(w))
        for i in order:
            m=np.maximum(0.,np.minimum(w[:,i],.5-used))
            used+=m; error+=m*bad[i]
        return error/.5
    def recall(arm):
        den=np.array([trials[k][arm]["budget_split"]=="True" for k in ids],float)
        yes=np.array([trials[k][arm]["model"]=="mismatch" for k in ids])
        return (w@(yes*den))/(w@den)
    computed={"Qold-Rold":at_coverage("Qold")-at_coverage("Rold"),
              "Qextra-Qold":recall("Qextra")-recall("Qold"),"Qextra-Qecho":recall("Qextra")-recall("Qecho")}
    reports=table(root/"comparisons.csv")
    out={}
    for k,x in computed.items():
        m="fixed_risk_difference" if k=="Qold-Rold" else "recall_difference"
        r=next(r for r in reports if r["panel"]=="main" and r["comparison"]==k and r["metric"]==m)
        vals=[float(x[0]),*map(float,np.quantile(x[1:],[.0125,.9875]))]
        assert np.allclose(vals,[float(r[n]) for n in ("weighted","lo","hi")],rtol=0,atol=1.e-12)
        out[k]=vals
    return {"rows_checked":len(public),"main_physical_groups":len(ids),"primary_and_echo":out,"strata":len(cells)}
