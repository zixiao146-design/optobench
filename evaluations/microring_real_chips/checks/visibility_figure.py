"""One physical window: the continuously recorded DUT trace and the archived reader coordinates."""
import argparse
from pathlib import Path
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from benchmarks.microring_v02.measurements import HOLDOUT_BLOCKS
from ..acquire import STATE
from ..records import ulanov
from ..observations import axis_slice
from ..scores import read

def render(out):
    out.mkdir(parents=True,exist_ok=True)
    bound=STATE/"blind";s=next(ulanov())
    targets=[r for r in read(bound/"map.json") if r["split_gold"]=="engineered"]
    # Higher-frequency of both designed targets; a physical ordering, independent of every response.
    r=max(targets,key=lambda o:o["center_mhz"]);uid=r["id"]
    target=read(bound/"judge"/(uid+".json"))
    initial=read(bound/"inputs"/(uid+".json"))["start"]["initial"]
    half=r["halfwidth_mhz"];x,p=axis_slice(s["x"],s["y"],r["center_mhz"],half)
    mpl.rcParams.update({"font.family":"sans-serif","font.sans-serif":["Arial","Helvetica","DejaVu Sans"],"font.size":9,"axes.linewidth":.65,"pdf.fonttype":42,
                         "svg.fonttype":"none","svg.hashsalt":"OptoBench-microring-external","axes.spines.right":False,"axes.spines.top":False,"savefig.facecolor":"white"})
    fig,ax=plt.subplots(figsize=(7.20,3.15))
    fig.subplots_adjust(left=.12,right=.985,top=.82,bottom=.2)
    for i,(lo,hi) in enumerate(HOLDOUT_BLOCKS):
        ax.axvspan(lo*half/.32/1000,hi*half/.32/1000,color="#f2d6a1",alpha=.58,lw=0,label="Sealed blocks" if i==0 else None)
    ax.plot(x/1000,p/target["normalization"],color="#486277",lw=.60,label="Recorded power")
    ax.scatter(np.array(initial["x"])*half/.32/1000,initial["values"],s=13,marker="o",
               facecolors="white",edgecolors="#973f22",linewidths=.9,label="Opening points (49)",zorder=3)
    ax.set(xlim=(-12,12),ylim=(0,1.18),xlabel="Frequency offset from window centre (GHz)",ylabel="Normalized through power")
    ax.set_xticks([-12,-8,-4,0,4,8,12]);ax.set_yticks([0,.25,.5,.75,1]);ax.tick_params(length=3,width=.65)
    handles,labels=ax.get_legend_handles_labels()
    ax.legend([handles[i] for i in (1,2,0)],[labels[i] for i in (1,2,0)],loc="lower center",
              bbox_to_anchor=(.5,1.03),frameon=False,ncol=3,handlelength=1.7,columnspacing=1.5)
    fig.savefig(out/"split-aperture.pdf",metadata={"CreationDate":None,"ModDate":None})
    svg=out/"split-aperture.svg"
    fig.savefig(svg,metadata={"Date":None})
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines())+"\n")
    fig.savefig(out/"split-aperture.png",dpi=300)
    plt.close(fig)
    return uid,len(x)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);args=p.parse_args()
    print(render(args.out))
