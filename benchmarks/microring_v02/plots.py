"""Rebuild four quantitative figures from pinned measurements and exported scores."""

import csv
import os
from pathlib import Path
import sys
import zipfile

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

from .common import PUBLIC
from .measurements import HOLDOUT_BLOCKS, examples, measured_case, source_file
from .methods import Estimator, design, fit
from .physics import wrap
from .report import csv_publish

mpl.rcParams.update({
    "font.family":"sans-serif","font.sans-serif":["Arial","DejaVu Sans"],
    "pdf.fonttype":42,"svg.fonttype":"none","font.size":8,
    "axes.spines.top":False,"axes.spines.right":False,
    "axes.linewidth":.7,"legend.frameon":False,
})
FIGURES=PUBLIC/"figures"
BLUE="#1c4e8a"
ORANGE="#bd5925"
GRAY="#6a7078"
TEAL="#21796b"
COLORS={"eig":BLUE,"menu":ORANGE,"joint":TEAL,"fixed":"#5d5591",
        "random":"#969093","initial":"#42464a","all":"#111315"}


def rows(path):
    with path.open(encoding="utf-8",newline="") as stream:
        return list(csv.DictReader(stream))


def finish(fig,name):
    FIGURES.mkdir(exist_ok=True,parents=True)
    hooks=os.environ.get("OPTOBENCH_V02_FIGURE_AUDIT")
    fig.canvas.draw()
    if hooks:
        sys.path.insert(0,hooks)
        from audit_panel_alignment import require_matplotlib_panel_alignment
        require_matplotlib_panel_alignment(
            fig,json_out=str(FIGURES/(name+".alignment.json")),tolerance_pt=1.5,strict=True)
    fig.savefig(FIGURES/f"{name}.svg",dpi=600)
    svg=FIGURES/f"{name}.svg"
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text(encoding="utf-8").splitlines())
                   +"\n",encoding="utf-8")
    fig.savefig(FIGURES/f"{name}.pdf",dpi=600)
    fig.savefig(FIGURES/f"{name}.png",dpi=600)
    plt.close(fig)


def break_wrap(values):
    angle=wrap(values)
    jump=np.flatnonzero(abs(np.diff(angle))>np.pi)+1
    angle[jump]=np.nan
    return angle


def figures_replay():
    with zipfile.ZipFile(source_file("A","Figure.zip")) as a, zipfile.ZipFile(source_file("B","FigureCode.zip")) as b:
        records=examples(a,b)
    fig,axes=plt.subplots(4,2,figsize=(7.1,8.5),layout="constrained")
    for row,record in zip(axes,records,strict=True):
        case,quality=measured_case(record)
        solver=Estimator(case.start)
        cal={k:v for k,v in case.observed.items() if k=="reference"}
        _,offset,_=solver.posterior(cal)
        a,p=row
        k=record["half"]/.32
        xx=np.linspace(-.319,.319,800)
        for ax in row:
            for l,h in HOLDOUT_BLOCKS:
                ax.axvspan(k*l,k*h,color="#edf2f6",linewidth=0)
            ax.set_xlim([-record["half"],record["half"]])
        a.scatter(record["power_x"],record["power"]/quality["normalization"],s=.35,color="#555b61",
                  alpha=.32,rasterized=True)
        p.scatter(record["phase_x"],wrap(record["phase"]),s=.35,color="#555b61",alpha=.36,rasterized=True)
        for fit,col,style in ((solver.fits[0],BLUE,"-"),(solver.fits[1],ORANGE,"--")):
            a.plot(xx*k,fit.predict_power(xx),color=col,ls=style,lw=1.25)
            values=np.angle(fit.response(xx)[0])+design(xx,.32)@offset
            p.plot(xx*k,break_wrap(values),color=col,ls=style,lw=1.)
        if record["shape"]=="mode split":
            chosen=max(solver.fits[2:],key=lambda item:item.log_weight)
            a.plot(xx*k,chosen.predict_power(xx),color=TEAL,lw=1.45)
            vals=np.angle(chosen.response(xx)[0])+design(xx,.32)@offset
            p.plot(xx*k,break_wrap(vals),color=TEAL,lw=1.1)
        a.plot(record["author_power"][0],record["author_power"][1]/quality["normalization"],
               color=GRAY,lw=.65,linestyle=":")
        p.plot(record["author_phase"][0],break_wrap(record["author_phase"][1]),color=GRAY,lw=.65,linestyle=":")
        p.set_yticks([-np.pi,0,np.pi],["−π","0","π"])
        p.set_ylim(-3.23,3.23)
        a.set_ylabel("Normalized power")
        p.set_ylabel("Circular phase (rad)")
        a.set_title(f'{record["id"]}: {record["shape"]}',loc="left",fontsize=8)
        p.set_title(f'{quality["holdout_phase_n"]} held phase points',loc="left",fontsize=8,color=GRAY)
    for ax in axes[-1]:
        ax.set_xlabel("Relative frequency (MHz)")
    fig.suptitle("Measured microring replay · shaded blocks withheld",fontsize=11)
    handles=[Line2D([0],[0],color=color,ls=style,label=name) for color,style,name in
             [(BLUE,"-","Single under"),(ORANGE,"--","Single over"),(TEAL,"-","Split fit"),(GRAY,":","Author fit")]]
    fig.legend(handles=handles,loc="outside lower center",fontsize=7,ncol=4)
    finish(fig,"01-measured-replay")


def figures_budget(summary):
    fig,axes=plt.subplots(1,2,figsize=(7.0,2.8),layout="constrained")
    focus=("eig","menu","joint","fixed","initial","random")
    data=[r for r in summary if r["mechanism"]=="all"]
    for name in focus:
        vals=sorted((r for r in data if r["method"]==name),key=lambda r:int(r["budget"]))
        budget=[int(r["budget"]) for r in vals]
        for ax,key in zip(axes,("field_rmse","cost"),strict=True):
            ax.plot(budget,[float(r[key]) for r in vals],color=COLORS[name],
                    marker="o" if name in ("eig","menu") else None,
                    linewidth=1.6 if name=="eig" else 1.,linestyle="--" if name in ("menu","random") else "-",
                    label=name.upper() if name=="eig" else name)
    allrow=next(r for r in data if r["method"]=="all")
    axes[0].scatter([6],[float(allrow["field_rmse"])],color=COLORS["all"],marker="D",s=14,label="All, cost 6")
    axes[1].scatter([6],[float(allrow["cost"])],color=COLORS["all"],marker="D",s=14)
    axes[0].set_ylabel("Held-out complex field RMSE")
    axes[1].set_ylabel("Mean measurement cost")
    for ax in axes:
        ax.set_xlabel("Opening budget (units)")
        ax.set_xticks([0,1,2,4,6])
    axes[0].legend(loc="upper right",fontsize=6,ncol=2)
    fig.suptitle("Simulation · matched methods at identical budgets",fontsize=10)
    finish(fig,"02-budget-performance")


def figures_difficulty(summary):
    fig,axes=plt.subplots(2,2,figsize=(7.,4.4),layout="constrained",sharex=True)
    panels=(("S1","Joint success","joint_success"),
            ("S2","Unsupported unique judgement","incapable_unique"),
            ("S3","Diagnosis and prediction failures","joint_success"),
            ("S4","Missed detectable split","split_recall"))
    for ax,(scenario,label,metric) in zip(axes.flat,panels,strict=True):
        for method,color in [("joint",TEAL),("eig",BLUE),("menu",ORANGE)]:
            values=[]
            for level in ("low","mid","high"):
                row=next(r for r in summary if (r["mechanism"],r["difficulty"],r["budget"],r["method"])
                         ==(scenario,level,"4",method))
                value=float(row[metric]) if row[metric] else np.nan
                values.append(1-value if scenario in ("S3","S4") else value)
            ax.plot(range(3),values,label=method,marker="o",ms=3,lw=1.15,color=color)
        ax.set_title(f"{scenario}  {label}",loc="left",fontsize=8)
        ax.set_xticks(range(3),["Low","Medium","High"])
        ax.set_ylim(-.035,1.035)
        ax.set_yticks([0,.5,1])
        ax.set_ylabel("Fraction")
        if scenario=="S2":
            ax.text(.05,.84,"Low/medium: no eligible denominator",transform=ax.transAxes,fontsize=6.7,color=GRAY)
    axes[0,0].legend(fontsize=6,ncol=3,loc="lower left")
    fig.suptitle("Stress mechanisms at budget 4",fontsize=10)
    finish(fig,"03-difficulty-and-failures")


def figures_coverage(coverage,branch):
    fig,axes=plt.subplots(1,2,figsize=(7.,3.1),layout="constrained")
    names=("A","B")
    power=[sum(r["source"]==n and r["included"]=="True" for r in coverage) for n in names]
    phase=[sum(r["source"]==n and r["included"]=="True" and int(r["holdout_phase_n"] or 0)>0
               for r in coverage) for n in names]
    for offset,measure,col,label in [(-.18,power,GRAY,"Power eligible"),(.18,phase,TEAL,"Phase eligible")]:
        index=np.arange(2)+offset
        axes[0].bar(index,measure,width=.34,color=col,label=label)
        for x,y in zip(index,measure):
            axes[0].text(x,y+max(power)*.028,str(y),ha="center",fontsize=7)
    axes[0].set_ylim(0,max(power)*1.18)
    axes[0].set_xticks(range(2),["Luo (A)","Shi (B)"])
    axes[0].set_ylabel("Recorded resonance windows")
    axes[0].set_title("Coverage by source",loc="left",fontsize=8.5)
    axes[0].legend(fontsize=6,loc="upper left")
    ordered=("A-res20","A-res70","A-res60","B-fig4d")
    for i,key in enumerate(ordered):
        for labels,col in (("opening",GRAY),("anchor_phase",TEAL)):
            item=next((r for r in branch if r["record"]==key and r["variant"]==labels),None)
            if item and item["phase_circular_rmse"]:
                axes[1].scatter(i+(-.11 if labels=="opening" else .11),
                                float(item["phase_circular_rmse"]),color=col,s=19,
                                label=("Opening" if labels=="opening" else "Anchor + phase") if i==0 else None)
    axes[1].set_xticks(range(4),["A20","A70","A60","B4d"])
    axes[1].set_ylabel("Held phase circular RMSE (rad)")
    axes[1].set_title("Published examples",loc="left",fontsize=8.5)
    axes[1].legend(fontsize=6,loc="upper left")
    fig.suptitle("Measured evidence · absolute complex reference unavailable",fontsize=10)
    finish(fig,"04-measured-coverage")



def evidence_tables():
    """Export continuous scales without treating nearby spectral bins as replicates."""
    measured=PUBLIC/"measured"
    selected=[row for row in rows(measured/"scores.csv")
              if row["method"] in ("joint","menu","fixed","fixed_single") and row["budget"]=="4"]
    result=[]
    for method in ("joint","menu","fixed","fixed_single"):
        uses=[r for r in selected if r["method"]==method]
        for metric in ("power_rmse","phase_circular_rmse","cost"):
            means=[]
            combined=[]
            for source in ("A","B"):
                vals=[float(r[metric]) for r in uses if r["source"]==source and r[metric]]
                if vals:
                    combined.extend(vals)
                    means.append(np.mean(vals))
                    result.append({"method":method,"metric":metric,"weighting":source,
                                   "sources":1,"records":len(vals),"estimate":float(np.mean(vals))})
            if means:
                for label,vector in [("equal_source",means),("equal_record",combined)]:
                    result.append({"method":method,"metric":metric,"weighting":label,
                                   "sources":len(means),"records":len(combined),"estimate":float(np.mean(vector))})
    csv_publish(measured/"source-weighting.csv",result)

    with zipfile.ZipFile(source_file("A","Figure.zip")) as a, zipfile.ZipFile(source_file("B","FigureCode.zip")) as b:
        published=examples(a,b)
    stable=[]
    for record in published:
        case,_=measured_case(record)
        start=case.start
        all_x=np.asarray(start["initial"]["x"])
        all_t=np.asarray(start["initial"]["values"])
        groups=[fit(start)]
        for lo,hi in [(-.33,-.11),(-.11,.11),(.11,.33)]:
            mask=(all_x<lo)|(all_x>=hi)
            restricted={**start,"initial":{**start["initial"],"x":all_x[mask].tolist(),
                                           "values":all_t[mask].tolist()}}
            groups.append(fit(restricted))
        for model,part,k_params in [("single",slice(0,2),5),("doublet",slice(2,4),6)]:
            models=[max(g[part],key=lambda candidate:candidate.log_weight) for g in groups]
            point=models[0]
            widths=[g.params[0] for g in models]
            splits=[g.split for g in models]
            stable.append({"record":record["id"],"model":model,"free_parameters":k_params,
                           "width":point.params[0],"width_min":min(widths),"width_max":max(widths),
                           "split":point.split,"split_min":min(splits),"split_max":max(splits),
                           "range_type":"leave one predeclared opening band out"})
    csv_publish(measured/"model-sensitivity.csv",stable)

def main(only_examples=False):
    figures_replay()
    if only_examples:
        return
    summary=rows(PUBLIC/"sealed"/"summary.csv")
    coverage=rows(PUBLIC/"measured"/"records.csv")
    branch=rows(PUBLIC/"measured"/"shared-branch.csv")
    figures_budget(summary)
    figures_difficulty(summary)
    figures_coverage(coverage,branch)
    evidence_tables()
