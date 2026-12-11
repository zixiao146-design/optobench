"""Judge-only provenance, four independent eligibility labels and the sealed trajectory map."""
import json
import hashlib
import hmac
import secrets
from pathlib import Path
from collections import Counter
import numpy as np
from .acquire import HERE,STATE,atomic
from .records import READERS
from .observations import locate,axis_slice,observation,morphology,winding

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def stable_id(text):
    secret=(STATE/"binding-key.bin").read_bytes()
    return hmac.new(secret,text.encode(),hashlib.sha256).hexdigest()[:20]

def create_key():
    path=STATE/"binding-key.bin"
    if not path.exists():
        with path.open("xb") as f:f.write(secrets.token_bytes(32))
        path.chmod(0o400)

def report_row(rec,center,index,count):
    keys=("src","dev","member","chip","lab","kind","raw_unit","resolution","coordinates","author","repeat_member","extra_channel")
    row={k:rec[k] for k in keys if k in rec}
    row.update(center_mhz=center,halfwidth_mhz=rec["half"],locator_index=index,locator_components=count)
    row["device_id"]=stable_id(row["src"]+row["dev"])
    row["chip_id"]=stable_id(row["chip"])
    return row

def phase_for(rec,c,h):
    phase=rec.get("phase")
    if rec.get("phase_windows"):
        found=[v for v in rec["phase_windows"] if v[0][0]<=c<=v[0][-1]]
        phase=found[0] if len(found)==1 else None
    if phase is None:return None
    xx,pp=axis_slice(*phase,c,h)
    return (xx,pp) if len(xx)>=32 else None

def build(dest,keys=None):
    from .observations import ordered
    public=dest/"inputs";judge=dest/"judge"
    rows=[];inputs={};stage={}
    for key in keys or READERS:
        for rec in READERS[key]():
            x,p=rec["x"],rec["y"];h=rec["half"]
            if rec["centers"] is None:centers,stride=locate(x,p,h)
            else:centers=[(float(v),1) for v in rec["centers"]];stride=0
            n=len(centers)
            # Secondary stress devices have many dependent modes. Even frequency ranks are frozen before inference.
            secondary=rec["kind"] in ("multimode-BIC","nominal-axis-repeat","transverse-mode-control")
            descriptive=set(np.linspace(0,n-1,min(12,n)).round().astype(int)) if n else set()
            aux=set(np.linspace(0,n-1,min(8,n)).round().astype(int)) if n else set()
            for i,(c,count) in enumerate(centers):
                row=report_row(rec,c,i,count)
                uid=stable_id(f"{key}|{rec['member']}|{i}")
                row.update(id=uid,scout_stride=stride,branch_gold=None,sufficiency=None,split_gold=None,
                           split_visible=None,independent_negative=False,physical_cost=None,window_role="fixed_power",
                           gold_basis="未取得独立方向证据",sufficiency_basis="实际单模性与同观测反事实未获独立验证",
                           split_basis="单次直通形态或来源未确证目标模式",selection="all")
                phase=phase_for(rec,c,h)
                dx,yy=axis_slice(x,p,c,h,stride)
                if rec["kind"]=="systematic" and rec.get("known_mhz") and min(abs(c-v) for v in rec["known_mhz"])<1500:
                    row["selection"]="duplicate of published local window";rows.append(row);continue
                if c-h<x[0]-2.*np.median(np.diff(x[:512])) or c+h>x[-1]+2.*np.median(np.diff(x[-512:])):
                    row["selection"]="incomplete acquisition edge";rows.append(row);continue
                try:obs,target=observation(dx,yy,h)
                except ValueError as err:
                    row["selection"]=str(err);rows.append(row);continue
                base=obs["start"]["initial"]
                row["morphology"]=morphology(base["x"],base["values"])
                sub=rec.get("repeat")
                if sub:
                    rx,ry=axis_slice(*sub,c,h)
                    if len(rx)>31:
                        re=.32*rx/h;edge=ry[abs(re)>.255]
                        if len(edge)>3 and np.median(edge)>0:
                            # Repeat belongs exclusively to the judge, not to the fitter.
                            row["repeat_morphology"]=morphology(re,ry/np.median(edge))
                if rec.get("direction_port") and phase:
                    lab,detail=winding(*phase,dx,yy,h)
                    row["phase_winding"]=detail
                    if lab and not rec.get("author")=="critical couple":
                        row.update(branch_gold=lab,gold_basis="独立直通探测器以外的 DUT 干涉通道，完整绕行且避开低场")
                if rec["kind"]=="published_duplicate":
                    row["split_basis"]="局部出版例；与整扫同一采集"
                if rec.get("target_outer") and n==5 and i in (0,4):
                    row.update(split_gold="engineered",split_basis="设计针对两个外侧纵模，其他调制幅度实测分裂量提供物理对照")
                    row["split_visible"]=row["morphology"]["two_valleys"]
                if secondary and i not in descriptive:
                    row["selection"]="secondary systematic reserve";rows.append(row);continue
                def save(uid,obs,target,meta):
                    obs["start"]["case_id"]=uid
                    atomic(public/(uid+".json"),obs);atomic(judge/(uid+".json"),target)
                    inputs[uid]=digest(obs);stage[uid]=digest(target);rows.append(meta)
                save(uid,obs,target,row)
                if phase and (i in aux or rec["kind"]=="published_duplicate"):
                    aid=stable_id(uid+"|phase")
                    ar={**row,"id":aid,"window_role":"visible_relative_phase","parent":uid,
                        "branch_gold":None,"sufficiency":None,"gold_basis":"同一 DUT 相位已提供给参评者"}
                    try:ao,at=observation(dx,yy,h,phase,True)
                    except ValueError as err:ar["selection"]=str(err);rows.append(ar);continue
                    save(aid,ao,at,ar)
    mapping=sorted(rows,key=lambda r:r["id"])
    atomic(dest/"map.json",mapping)
    manifest=dict(schema=1,inputs=dict(sorted(inputs.items())),targets=dict(sorted(stage.items())),
                  mapping=digest(mapping),windows=len(rows),sessions=len(inputs),sources=list(keys or READERS))
    atomic(dest/"binding.json",manifest)
    return manifest
