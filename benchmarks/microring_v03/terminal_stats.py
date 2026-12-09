"""Conditional contrasts of the two terminal rules on the same acquired evidence."""
from collections import defaultdict
import numpy as np
from .settings import weight


def terminal_effects(rows):
    tables=[]
    for subset in ("all","S2-high"):
        cells=defaultdict(lambda:defaultdict(list))
        for r in rows:
            if r["method"]!="eig" or r["budget"]!=4 or (subset=="S2-high" and r["cell"][:2]!=("S2","high")):
                continue
            new=r["verdict"]!="undetermined"
            old=r["old_verdict"]!="undetermined"
            y=r["true_under"]
            capable=r["opening_capable"]
            unable=not r["observed_capable"]
            correct=lambda v:v==("under" if y else "over")
            cells[r["cell"]][r["group"]].append([
                unable*(int(new)-int(old)),unable,
                capable*(int(correct(r["verdict"]))-int(correct(r["old_verdict"]))),capable,
                capable*(int(new)-int(old)),capable,
                (r["p_under"]-y)**2-(r["old_p"]-y)**2,1])
        rng=np.random.default_rng(33219)
        values=np.zeros((4001,8))
        for c,groups in sorted(cells.items()):
            matrix=np.array([np.mean(v,axis=0) for _,v in sorted(groups.items())])
            draws=rng.integers(0,len(matrix),(4000,len(matrix)))
            values[0]+=weight(c)*matrix.mean(axis=0)
            values[1:]+=weight(c)*matrix[draws].mean(axis=1)
        for i,name in enumerate(("unsupported_given_actual_incapable","correct_given_capable","coverage_given_capable","brier")):
            num,den=values[:,2*i:2*i+2].T
            if den[0]==0:
                tables.append(dict(subset=subset,metric=name,delta=None,lo95=None,hi95=None))
                continue
            ratio=(num[1:]/np.where(den[1:]>0,den[1:],np.nan))
            lo,hi=np.nanquantile(ratio,[.025,.975])
            tables.append(dict(subset=subset,metric=name,delta=num[0]/den[0],lo95=lo,hi95=hi))
    return tables
