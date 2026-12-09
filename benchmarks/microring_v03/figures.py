"""Render the two preregistered descriptive figures from released source tables."""
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .settings import OUT


def read(name):
    with (OUT/"sealed"/name).open() as f:
        return list(csv.DictReader(f))


def render():
    out=OUT/"figures"
    out.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({"font.size":8,"font.family":"DejaVu Sans","pdf.fonttype":42,"svg.fonttype":"none",
                         "axes.spines.right":False,"axes.spines.top":False})
    palette=("#21618c","#b64b21","#548567","#705289")
    files=[]
    def export(fig,name):
        for ext in ("pdf","png","svg"):
            path=out/f"{name}.{ext}"
            fig.savefig(path,dpi=220)
            files.append(path.name)
        plt.close(fig)
    fig,ax=plt.subplots(figsize=(4.55,2.65))
    fig.subplots_adjust(left=.16,bottom=.2,right=.68,top=.95)
    data=read("matrix.csv")
    for i,(name,label) in enumerate((("eig","Sequential EIG"),("opening","Opening plan"),
                                     ("fixed","Fixed, min error"),("cheap","Fixed, min cost"))):
        values=[r for r in data if r["method"]==name]
        ax.plot([float(r["cost"]) for r in values],[float(r["rmse"]) for r in values],
                marker=("o","s","D","^")[i],ms=3.5,lw=1.2,ls=("-","--",":","-.")[i],
                color=palette[i],label=label)
    ax.set(xlabel="Mean measurement cost (units)",ylabel="Holdout field RMSE")
    ax.legend(frameon=False,loc="upper left",bbox_to_anchor=(1.01,1),fontsize=7)
    export(fig,"error-cost")
    fig,ax=plt.subplots(figsize=(4.55,2.65))
    fig.subplots_adjust(left=.16,bottom=.2,right=.68,top=.95)
    data=read("risk-coverage.csv")
    for i,(group,rule,label) in enumerate((("all","new","All, calibrated"),("all","legacy","All, legacy"),
                                           ("S2-high","new","Tail, calibrated"),("S2-high","legacy","Tail, legacy"))):
        values=[r for r in data if r["subset"]==group and r["rule"]==rule and r["risk"]]
        ax.plot([float(r["coverage"]) for r in values],[float(r["risk"]) for r in values],
                color=palette[i],ls=("-","--",":","-.")[i],lw=1.5,label=label)
    ax.set(xlabel="Unique-attribution coverage",ylabel="Unsupported or wrong / unique",ylim=(-.045,1.045),xlim=(0,1))
    ax.legend(frameon=False,loc="upper left",bbox_to_anchor=(1.01,1),fontsize=7)
    export(fig,"risk-coverage")
    return {"files":files}
