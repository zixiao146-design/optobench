"""Render Chinese tables directly from the published frozen estimates."""
import argparse
import csv
from pathlib import Path
from ..common import HERE, ARMS


def rows(source,name):
    with (source/(name+".csv")).open(newline="",encoding="utf8") as stream:
        return list(csv.DictReader(stream))


def pct(v):
    return "—" if v in ("",None) else f"{100*float(v):.1f}"


def rate(r):
    if not r.get("n") or r["n"]=="0":
        return "0/0"
    return f'{r["k"]}/{r["n"]} ({pct(r["natural"])}%) · {pct(r["weighted"])} [{pct(r["lo"])}, {pct(r["hi"])}]'


def mean(r):
    return f'{float(r["natural"]):.4f} · {float(r["weighted"]):.4f} [{float(r["lo"]):.4f}, {float(r["hi"]):.4f}]'


def build(source):
    performance=rows(source,"performance")
    lookup={(r["panel"],r["arm"],r["metric"]):r for r in performance}
    risks={(r["panel"],r["arm"]):r for r in rows(source,"risk-coverage") if r["coverage"]=="0.5"}
    table=["# 逐臂结果与分母","",
           "比例单元格先给自然计数 k/n（原始百分比），再给冻结加权百分比和 95% 分层配对自助区间。均值先给自然均值，再给加权均值和区间。每个器件只计一次。主比较经多重检验调整的区间另见中文报告。",
           "","[所有比例的自然二项精确界限](results/blind/performance.csv) · [主比较与误报约束](results/blind/comparisons.csv) · [三维交叉计数](results/blind/evidence-branch-applicability.csv)"]
    def emit(title,headers,body):
        table.extend(["","### "+title,"","| "+" | ".join(headers)+" |","|"+"---|"*len(headers)])
        table.extend("| "+" | ".join(item)+" |" for item in body)
    for panel,title in (("main","主样本"),("stress","预选诊断压力样本")):
        table.extend(["","## "+title])
        def metric(arm,k):
            return lookup[panel,arm,k]
        emit("方向与双解",("读者","可解题联合通过","实际证据充分时正确唯一","实际不足时无依据唯一","实际不足时正确双解"),
             ([a,*[rate(metric(a,k)) for k in ("joint","correct_coverage","unsupported_unique","keep_both")]] for a in ARMS))
        emit("单模适用性",("读者","真单模误报","真单模待定","预算内可检分裂召回","其中本轨迹可见的召回"),
             ([a,*[rate(metric(a,k)) for k in ("single_fpr","single_pending","budget_split_recall","visible_split_recall")]] for a in ARMS))
        body=[]
        for a in ARMS:
            bal=metric(a,"class_balanced_recall")
            body.append([a,bal["components"],f'{pct(bal["natural"])}% · {pct(bal["weighted"])} [{pct(bal["lo"])}, {pct(bal["hi"])}]',
                         rate(metric(a,"correct_branch_but_missed_split")),rate(metric(a,"model_pending"))])
        emit("两类平均召回与方向正确后漏报",("读者","真单模与可检分裂正确数/各自分母","两类平均召回","可检分裂中方向正确却漏报","全组适用性待定"),body)
        emit("固定覆盖与连续误差",("读者","固定覆盖 50% 的风险","Brier","留出复场 RMSE","测量成本"),
             ([a,rate(risks[panel,a]),*[mean(metric(a,k)) for k in ("brier","field_rmse","cost")]] for a in ARMS))
    table.extend(["","固定覆盖在各臂分别按概率排序，原生唯一/双解决定保持原样。复场误差基于随提交方向选择的实际场数组。"
                  "缺少分类资格的注入边界单列于模型混淆表；非法和待定均保留在适用分母。",
                  "","[完整混淆表](results/blind/model-confusion.csv) · [配对四格及区间](results/blind/matched-classes.csv) · [顺序互换和同序复问](results/blind/stability.csv) · [逐器件独过清单](results/diagnostics/discordant-devices.csv)"])
    return "\n".join(table)+"\n"


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scores",type=Path,default=HERE/"results/blind")
    p.add_argument("--out",type=Path,default=HERE/"tables.md")
    a=p.parse_args()
    a.out.write_text(build(a.scores),encoding="utf8")
