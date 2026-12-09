"""Plot native, weighted decisions from the completed study's public scoring table."""
import argparse
import csv
from pathlib import Path
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from ..common import HERE, file_digest, write_json

READERS=[
    ("Qold","Qwen · original"), ("Rold","Rule · original"),
    ("Qextra","Qwen · expanded"), ("Rextra","Rule · expanded"),
    ("Qecho","Qwen · data echo"), ("Qsingle","Qwen · single only"), ("Rsingle","Rule · single only"),
    ("Min","Minimum residual")
]
PANELS=[("keep_both","Keep both branches"),("budget_split_recall","Detect splitting"),("single_fpr","False split alarm")]


def render(source, output, audit_dir=None):
    with source.open(encoding="utf8",newline="") as stream:
        rows={(r["arm"],r["metric"]):r for r in csv.DictReader(stream) if r["panel"]=="main"}
    mpl.rcParams.update({"font.family":"sans-serif","font.sans-serif":["Arial","Helvetica","DejaVu Sans"],
                         "axes.spines.right":False,"axes.spines.top":False,
                         "axes.linewidth":.7,"font.size":8,"pdf.fonttype":42,"svg.fonttype":"none"})
    fig,axes=plt.subplots(1,3,figsize=(7.2,3.6),sharey=True)
    fig.subplots_adjust(left=.208,right=.982,bottom=.16,top=.805,wspace=.23)
    for j,((metric,title),ax) in enumerate(zip(PANELS,axes)):
        n=int(rows["Qold",metric]["n"])
        ax.set_title(title+"\n"+f"n = {n} devices",loc="left",fontsize=9.2,pad=10,linespacing=1.4)
        for i,(arm,label) in enumerate(READERS):
            item=rows[arm,metric]
            value,lo,hi=[100*float(item[key]) for key in ("weighted","lo","hi")]
            color="#245D81" if arm.startswith("Q") else "#454C50"
            marker="o" if arm.startswith("Q") else "s"
            ax.hlines(i,lo,hi,color=color,linewidth=1.4,zorder=2)
            ax.plot(value,i,marker=marker,color=color,ms=4.8,zorder=3)
        ax.set_xlim(-3,103)
        ax.set_xticks([0,25,50,75,100])
        ax.set_ylim(len(READERS)-.42,-.56)
        ax.set_xlabel("Weighted rate (%)",labelpad=6)
        ax.grid(axis="x",color="#DFE3E4",linewidth=.5,zorder=0)
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y",length=0,pad=8)
        if j==0:
            ax.set_yticks(range(len(READERS)),labels=[s for _,s in READERS])
    fig.canvas.draw()
    if audit_dir is not None:
        from audit_panel_alignment import require_matplotlib_panel_alignment
        audit_dir.mkdir(parents=True,exist_ok=True)
        require_matplotlib_panel_alignment(fig,json_out=str(audit_dir/"alignment.json"),
                    overlay_svg=str(audit_dir/"alignment.svg"),tolerance_pt=1.5,gutter_tolerance_pt=1.5,strict=True)
    output.mkdir(parents=True,exist_ok=True)
    fig.savefig(output/"diagnostic-decisions.pdf",metadata={"CreationDate":None,"ModDate":None})
    fig.savefig(output/"diagnostic-decisions.png",dpi=320)
    plt.close(fig)
    write_json(output/"source.json",{"source":"results/blind/performance.csv","sha256":file_digest(source),
            "panel":"main","readers":[x for x,_ in READERS],"metrics":[x for x,_ in PANELS],
            "whiskers":"95% stratified paired bootstrap, independent physical groups","weight":"frozen v0.3 cell weights"})


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=HERE/"results/blind/performance.csv")
    parser.add_argument("--out",type=Path,default=HERE/"results/figure")
    parser.add_argument("--audit-dir",type=Path)
    args=parser.parse_args()
    render(args.source,args.out,args.audit_dir)
