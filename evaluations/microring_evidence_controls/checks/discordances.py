"""Descriptive paired decisions and named devices from public, post-scoring rows only."""
import argparse
import csv
from pathlib import Path
import numpy as np
from ..common import HERE, csv_publish
from ..analysis import Panel, interval

COMPARISONS=(("Qold","Min"),("Qold","Rold"),("Qsingle","Rsingle"),("Qextra","Rextra"),
             ("Qextra","Qold"),("Qextra","Qecho"),("Rextra","Rold"))
FLAGS=("eligible","sufficient","visible_split","budget_split","injected","valid","joint","correct_dual","dual","unique")


def read(path):
    with path.open(encoding="utf8",newline="") as stream:
        out=list(csv.DictReader(stream))
    for r in out:
        for key in FLAGS:
            r[key]=r[key]=="True"
    return out


def build(source, dest):
    data=read(source/"groups.csv")
    agreement=[];devices=[];visibility=[];factor_effects=[]
    for label in ("main","stress"):
        panel=Panel(data,label)
        for left,right in COMPARISONS:
            for field,condition,predicate in (
                ("native_branch",lambda x,y:True,lambda x,y:x["verdict"]==y["verdict"]),
                ("choose_one_or_both",lambda x,y:True,lambda x,y:x["unique"]==y["unique"]),
                ("physical_direction",lambda x,y:x["unique"] and y["unique"],lambda x,y:x["verdict"]==y["verdict"]),
                ("model_applicability",lambda x,y:True,lambda x,y:x["model"]==y["model"]),
                ("all_native_decisions",lambda x,y:True,lambda x,y:x["verdict"]==y["verdict"] and x["model"]==y["model"])):
                den=np.array([condition(g[left],g[right]) for g in panel.groups],float)
                eq=np.array([g[left]["valid"] and g[right]["valid"] and predicate(g[left],g[right]) for g in panel.groups],float)
                agreement.append({"panel":label,"left":left,"right":right,"decision":field,**panel.rate(den*eq,den)})
            for g in panel.groups:
                a,b=g[left],g[right]
                for metric,den,win_a,win_b in (
                    ("joint",a["eligible"],a["joint"],b["joint"]),
                    ("preserve_both",not a["sufficient"],a["correct_dual"],b["correct_dual"]),
                    ("detect_split",a["budget_split"],a["model"]=="mismatch",b["model"]=="mismatch")):
                    if den and win_a!=win_b:
                        devices.append(dict(panel=label,group=a["group"],cell=a["cell"],stress=a["stress"],
                                metric=metric,left=left,right=right,only_pass=left if win_a else right,
                                actually_sufficient=a["sufficient"],visible_split=a["visible_split"],
                                actions=a["actions"],cost=a["cost"],left_branch=a["verdict"],right_branch=b["verdict"],
                                left_model=a["model"],right_model=b["model"]))
        for arm in ("A","Qold","Qextra","Rold","Rextra"):
            den=panel.arr(arm, lambda r:r["budget_split"])
            for visible in (True,False):
                for alarm in (True,False):
                    case=panel.arr(arm,lambda r:r["visible_split"]==visible and (r["model"]=="mismatch")==alarm)
                    visibility.append(dict(panel=label,arm=arm,actually_visible=visible,reported_mismatch=alarm,
                                           **panel.rate(den*case,den)))
        for metric,eligible,success in (
            ("keep_both",lambda r:not r["sufficient"],lambda r:r["correct_dual"]),
            ("budget_split_recall",lambda r:r["budget_split"],lambda r:r["model"]=="mismatch"),
            ("actually_visible_recall",lambda r:r["visible_split"] and r["budget_split"],lambda r:r["model"]=="mismatch"),
            ("single_fpr",lambda r:not r["injected"],lambda r:r["model"]=="mismatch")):
            den=panel.arr("A",eligible)
            proportions={a:panel.ratio(den*panel.arr(a,success),den) for a in ("Qextra","Rextra","Qold","Rold","Qecho","Qsingle","Rsingle")}
            natural={a:int(np.sum(den*panel.arr(a,success))) for a in proportions}
            for a,b in (("Qextra","Qold"),("Rextra","Rold"),("Qextra","Qecho"),("Qecho","Qold"),("Qold","Rold"),
                        ("Qextra","Rextra"),("Qextra","Qsingle"),("Rextra","Rsingle")):
                n=int(den.sum())
                factor_effects.append(dict(panel=label,metric=metric,contrast=a+"-"+b,left_k=natural[a],right_k=natural[b],n=n,
                                           natural=(natural[a]-natural[b])/n if n else None,**interval(proportions[a]-proportions[b])))
            effect=(proportions["Qextra"]-proportions["Qold"])-(proportions["Rextra"]-proportions["Rold"])
            diff=(natural["Qextra"]-natural["Qold"])-(natural["Rextra"]-natural["Rold"])
            factor_effects.append(dict(panel=label,metric=metric,contrast="(Qextra-Qold)-(Rextra-Rold)",n=int(den.sum()),
                                       natural=diff/den.sum() if den.sum() else None,**interval(effect)))
    csv_publish(dest/"decision-agreement.csv",agreement)
    csv_publish(dest/"discordant-devices.csv",devices)
    csv_publish(dest/"split-visibility.csv",visibility)
    csv_publish(dest/"table-reader-effects.csv",factor_effects)
    stress_cells=[]
    labels=sorted({r["stress"] for r in data if r["panel"]=="stress"})
    for condition in labels:
        subset=Panel([r for r in data if r["stress"]==condition],"stress")
        for arm in ("A","Min","Qold","Rold","Qsingle","Rsingle","Qextra","Rextra","Qecho"):
            for metric in ("joint","keep_both","budget_split_recall","visible_split_recall","single_fpr"):
                stress_cells.append(dict(condition=condition,arm=arm,metric=metric,**subset.metric(arm,metric)[0]))
    csv_publish(dest/"stress-by-condition.csv",stress_cells)
    print(f"{len(agreement)} paired agreement estimates, {len(devices)} discordant device-comparisons")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scores",type=Path,default=HERE/"results/blind")
    parser.add_argument("--out",type=Path,default=HERE/"results/diagnostics")
    args=parser.parse_args()
    build(args.scores,args.out)
