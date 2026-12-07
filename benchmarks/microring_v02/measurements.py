"""Read-only Zenodo source intake, objective spectral blocks and measured replay."""

import io
from dataclasses import replace
import json
from pathlib import Path
import shutil
import subprocess
import zipfile
import zlib

import h5py
import numpy as np
from scipy.io import loadmat

from .common import HERE, PUBLIC, STATE, atomic, file_digest, json_digest, read_json, write_json
from .grade import grade
from .methods import Estimator, FULL, fit
from .protocol import perform, replay
from .report import csv_publish, mean
from .simulate import Case, public_start, spectrum

SOURCES=read_json(HERE/"sources.json")
A_SAMPLES={"res20":("under","under-coupled"),"res70":("over","over-coupled"),
           "res60":(None,"mode split")}
B_MEMBER="UploadZenodo/Fig4/Resonance2.mat"
HOLDOUT_BLOCKS=((-0.139,-.065),(.046,.120),(.153,.219))
FIG_POWER_N=30
MAX_PHASE_ATOM=7


def source_file(source,filename,download=False):
    rec=SOURCES[source]
    spec=rec["files"][filename]
    p=STATE/"raw"/rec["record"]/filename
    if not p.exists() and download:
        p.parent.mkdir(parents=True,exist_ok=True)
        if shutil.disk_usage(p.parent).free < 2*spec["bytes"]:
            raise OSError(f"insufficient disk space for {filename}")
        temp=p.with_name(p.name+".part")
        subprocess.run(["curl","-fsSL","--retry","3","--connect-timeout","20",
                        "-C","-","-o",str(temp),spec["source"]],check=True)
        verify_file(temp,spec)
        temp.chmod(0o444)
        temp.replace(p)
    if not p.exists():
        raise FileNotFoundError(f"缺测文件 {source}/{filename}；运行 download --source {source}")
    verify_file(p,spec)
    return p


def verify_file(path,spec):
    if path.stat().st_size!=spec["bytes"] or file_digest(path,"md5")!=spec["md5"]:
        raise ValueError(f"提供方校验不匹配：{path.name}")
    if "sha256" in spec and file_digest(path)!=spec["sha256"]:
        raise ValueError(f"冻结 SHA-256 不匹配：{path.name}")


def download(source,raw_b=False):
    out={}
    for key in ("A","B") if source=="both" else (source,):
        files=list(SOURCES[key]["files"])
        for name in files:
            if name.startswith("Rawdata") and not raw_b:
                continue
            local=source_file(key,name,True)
            out[f"{key}/{name}"]={"bytes":local.stat().st_size,"sha256":file_digest(local),
                                  "md5":SOURCES[key]["files"][name]["md5"]}
    return out


def mat(archive,member):
    return loadmat(io.BytesIO(archive.read(member)),simplify_cells=True)


def canonical(x,y,half):
    x=np.asarray(x,float)
    y=np.asarray(y,float)
    good=np.isfinite(x)&np.isfinite(y)&(abs(x)<=half)
    xf,yf=x[good],y[good]
    direction="ascending" if np.all(np.diff(xf)>0) else "descending" if np.all(np.diff(xf)<0) else "mixed"
    order=np.argsort(xf,kind="stable")
    unique,i=np.unique(xf[order],return_index=True)
    return unique,yf[order[i]],direction


def evenly(indices,count):
    if len(indices)<=count:
        return indices
    return indices[np.linspace(0,len(indices)-1,count).round().astype(int)]


def roles(xx,guard):
    block=[np.flatnonzero((xx>=lo)&(xx<=hi)) for lo,hi in HOLDOUT_BLOCKS]
    opening=np.flatnonzero(np.logical_and.reduce([
        (xx<lo-guard)|(xx>hi+guard) for lo,hi in HOLDOUT_BLOCKS]))
    return opening,block


def measured_case(record):
    x=record["power_x"]*.32/record["half"]
    p=record["power"]
    if len(x)<32:
        raise ValueError("不足 32 个有效功率点")
    guard=max(.018,2.1*float(np.median(np.diff(x))))
    start,blocked=roles(x,guard)
    if len(start)<20 or any(len(b)<3 for b in blocked):
        raise ValueError("区块隔离后功率开局或留出采样不足")
    edge=start[abs(x[start])>=.255]
    normalization=float(np.median(p[edge]))
    if len(edge)<4 or not np.isfinite(normalization) or normalization<=0:
        raise ValueError("翼部归一化参考点不足")
    norm=p/normalization
    coarse=evenly(start,49)
    detail=evenly(np.setdiff1d(start,coarse),71)
    power_hold=np.concatenate([evenly(b,10) for b in blocked])
    actions={}
    readings={}

    def add(name,channel,axis,ys,cost):
        if len(axis)<2:
            return
        actions[name]={"x":axis.tolist(),"channel":channel,"cost":cost}
        readings[name]=spectrum(axis,ys,channel)

    add("power_detail","power",x[detail],norm[detail],1)
    phase_ok="phase" in record
    inst={
        "power_sigma":.015,"phase_sigma":.12,"power_floor":0.,"phase_floor":.045,
        "phase_coherent":phase_ok,"ref_std":[.75,.55],"ref_mean":[0.,0.],
        "coord_scale":.32,"ref_sigma":.14,"target_phase":"observed",
        "noise_calibrated":False,"real_fit_scale_only":True,
    }
    phase_pairs={}
    phase_coverage=0.
    if phase_ok:
        z=record["phase_x"]*.32/record["half"]
        q=record["phase"]
        permitted,buried=roles(z,guard)
        # Conservative validity rule pre-specified from public coarse power.
        low_center=np.min(norm[coarse[abs(x[coarse])<=.043]],initial=1.)<inst["phase_floor"]
        trusted=lambda i: i if not low_center else i[abs(z[i])>=.025]
        near=trusted(permitted[abs(z[permitted])<.043])
        wing=trusted(permitted[(z[permitted]>-.257)&(z[permitted]<-.168)])
        left=permitted[z[permitted]<-.263]
        right=permitted[z[permitted]>.263]
        anchors=np.r_[evenly(left,4),evenly(right,4)]
        for name,index,cost in (
            ("phase_near",evenly(near,MAX_PHASE_ATOM),2),
            ("phase_wing",evenly(wing,MAX_PHASE_ATOM),2),
            ("reference",anchors,1)):
            add(name,"reference" if name=="reference" else "phase",z[index],q[index],cost)
        raw=np.concatenate([evenly(b,10) for b in buried])
        sel=trusted(raw)
        if len(raw):
            phase_coverage=len(sel)/len(raw)
        phase_pairs={float(z[i]):float(q[i]) for i in sel}
    power_pairs={float(x[i]):float(norm[i]) for i in power_hold}
    holdout=sorted(set(power_pairs)|set(phase_pairs))
    truth={
        "source":record["source"],"label_origin":"author interpretation or no independent label",
        "power":[power_pairs.get(i) for i in holdout],"phase":[phase_pairs.get(i) for i in holdout],
        "coverage":phase_coverage,
    }
    init=spectrum(x[coarse],norm[coarse],"power")
    start=public_start("measured",init,actions,holdout,inst)
    return Case(record["group"],record["id"],start,readings,truth), {
        "initial_power_n":len(coarse),"holdout_power_n":len(power_pairs),
        "holdout_phase_n":len(phase_pairs),"phase_coverage":phase_coverage,
        "normalization":normalization,"guard_mhz":guard*record["half"]/.32,
        "measured_actions":",".join(actions),
    }


def examples(a,b):
    output=[]
    if a is not None:
        for name,(branch,shape) in A_SAMPLES.items():
            d=mat(a,f"Fig3/{name}.mat")
            res=d["res"]
            p0=res["freq"]
            tx,ty,td=canonical((d["freq"]-p0+d["freq_offset"])/1e6,d["trans"],300.)
            px,py,pd=canonical((d["pfreq"]-p0+d["pi_tmp"])/1e6,d["phase"],300.)
            fx,fy,_=canonical((d["freqfit"]-p0+d["freq_offset"])/1e6,d["fitt"],300.)
            fp,fq,_=canonical((d["freqfit"]-p0)/1e6,d["fitphase"],300.)
            output.append({"id":f"A-{name}","source":"A","group":"A-figure-device",
                           "branch":branch,"shape":shape,"center_hz":float(p0),"half":300.,
                           "power_x":tx,"power":ty,"power_direction":td,"power_raw_count":len(d["freq"]),
                           "phase_x":px,"phase":py,"phase_direction":pd,"phase_raw_count":len(d["pfreq"]),
                           "author_power":[fx,fy],"author_phase":[fp,fq]})
    if b is not None:
        d=mat(b,B_MEMBER)
        p0=d["res"]["freq"]
        tx,ty,td=canonical((d["freq"]-p0)/1e6,d["trans"],500.)
        px,py,pd=canonical(d["pfreq"],d["pphase"],500.)
        fx,fy,_=canonical((d["freqfit"]-p0)/1e6,d["fitt"],500.)
        fp,fq,_=canonical((d["freqfit"]-p0)/1e6,d["fitphase"],500.)
        output.append({"id":"B-fig4d","source":"B","group":"B-figure-device",
                       "branch":"under","shape":"under-coupled","center_hz":float(p0),"half":500.,
                       "power_x":tx,"power":ty,"power_direction":td,"power_raw_count":len(d["freq"]),
                       "phase_x":px,"phase":py,"phase_direction":pd,"phase_raw_count":len(d["pfreq"]),
                       "author_power":[fx,fy],"author_phase":[fp,fq]})
    return output


def wide_a(archive, published):
    wide=mat(archive,"Fig3/Transmission_wide.mat")
    selected=[r["center_hz"] for r in published if r["source"]=="A"]
    for seg in (1,2,3):
        label=f"trace{seg}"
        d=wide[label+"_filtered"]
        x,y=np.asarray(d["freq"],float),np.asarray(d["trans"],float)
        keep=np.argsort(x)
        x,y=x[keep],y[keep]
        for k,res in enumerate(wide[label+"_res"]):
            center=float(res["freq"])
            uid=f"A-wide-{seg}-{k+1:03d}"
            meta={"id":uid,"source":"A","group":"A-figure-device","center_hz":center,
                  "branch":None,"shape":"power only","half":300.}
            if min((abs(center-f) for f in selected),default=float("inf"))<35e6:
                yield {**meta,"excluded":"与图 3d 共振重合"}
                continue
            lo,hi=np.searchsorted(x,[center-300e6,center+300e6])
            a,b,direction=canonical((x[lo:hi]-center)/1e6,y[lo:hi],300.)
            yield {**meta,"power_x":a,"power":b,"power_direction":direction,
                   "power_raw_count":hi-lo,"phase_raw_count":0}



def wide_b(figure, children):
    raw="Rawdata_of_780nm_microresonator.zip"
    markers=mat(figure,"UploadZenodo/Fig4/Dispersion.mat")["trace_disp"]["freq"]
    center_fig=children[0]["center_hz"]
    archive_path=source_file("B",raw)
    with zipfile.ZipFile(archive_path) as archive:
        for kind,suffix in [("frequency",""),("relative_phase","phase")]:
            name=f"Microresonator780{suffix}_raw.mat"
            member=f"Rawdata_of_780nm_microresonator/{name}"
            local=archive_path.parent/name
            if not local.exists():
                def extract(temp):
                    with archive.open(member) as handle,temp.open("wb") as out:
                        shutil.copyfileobj(handle,out,1024*1024)
                atomic(local,extract)
                local.chmod(0o444)
            crc=0
            with local.open("rb") as f:
                while block:=f.read(1024*1024):
                    crc=zlib.crc32(block,crc)
            if crc!=archive.getinfo(member).CRC or local.stat().st_size!=archive.getinfo(member).file_size:
                raise ValueError(f"解包缓存校验失败：{name}")
            with h5py.File(local,"r") as f:
                frequency=f["freq"][:,0]
                descending=bool(np.all(frequency[1:]<=frequency[:-1]))
                if not descending and not np.all(frequency[1:]>=frequency[:-1]):
                    raise ValueError("B raw frequency coordinate is not monotone")
                orientation=frequency[::-1] if descending else frequency
                half=550.
                lows=np.searchsorted(orientation,markers-half*1e6)
                highs=np.searchsorted(orientation,markers+half*1e6)
                recorded=int(len(frequency))
                for k, (center,lo,hi) in enumerate(zip(markers,lows,highs,strict=True)):
                    del_label=kind=="relative_phase"
                    meta={"id":f"B-{kind}-{k+1:03d}","source":"B","group":"B-figure-device",
                          "center_hz":float(center),"branch":None,"half":half,
                          "shape":"same-scan relative phase" if del_label else "power only"}
                    if abs(center-center_fig)<1.2e9:
                        yield {**meta,"excluded":"与开发用 Fig. 4d 频段重叠"}
                        continue
                    # Sparse metadata probe positions are kept out of the score.
                    left,right=(recorded-hi,recorded-lo) if descending else (lo,hi)
                    probe=(0,1,100000,4943897,recorded//4,recorded//2,3*recorded//4,recorded-2,recorded-1)
                    if any(left<=index<right for index in probe):
                        yield {**meta,"excluded":"元数据审计探针所在区块"}
                        continue
                    if right-left<32:
                        yield {**meta,"excluded":"原始采集覆盖不足"}
                        continue
                    x=(frequency[left:right]-center)/1e6
                    tx,ty,direction=canonical(x,f["trans"][left:right,0],half)
                    info={"power_x":tx,"power":ty,"power_direction":direction,
                          "power_raw_count":right-left,"phase_raw_count":0}
                    if del_label:
                        px,phase,pd=canonical(x,f["phase"][left:right,0],half)
                        info.update(phase_x=px,phase=phase,phase_direction=pd,phase_raw_count=right-left)
                    yield {**meta,**info}


def branch_intervention(case, estimator, record, journal):
    models=[*estimator.fits[:2],*[replace(item,log_weight=-1e6) for item in estimator.fits[2:]]]
    single=Estimator(case.start,fits=models)
    variants=(("opening",[]),("phase",["phase_near"]),
              ("anchor_phase",["reference","phase_near"]),("anchor_wing",["reference","phase_wing"]))
    for label,path in variants:
        if any(action not in case.start["actions"] for action in path):
            continue
        budget=sum(case.start["actions"][a]["cost"] for a in path)
        s=perform(case,budget,"fixed_single",single,fixed_actions=path,journal=journal)
        row=grade(replay(case,s.events))
        yield {**row,"method":"shared_single","variant":label,"record":record["id"],
               "branch_label":record["branch"],"actions":",".join(row["actions"])},s.events

def replay_measurements(source="both", *, public=True, raw_b=False):
    a,b=None,None
    open_inputs=[]
    for key,name in (("A","Figure.zip"),("B","FigureCode.zip")):
        if source in (key,"both"):
            package=zipfile.ZipFile(source_file(key,name))
            open_inputs.append(package)
            if key=="A":
                a=package
            else:
                b=package
    out=PUBLIC/("measured" if source=="both" else f"measured-{source.lower()}")
    summaries,coverage,representatives,branch_results=[],[],[],[]
    journal_path=STATE/"private"/f"measured-{source}-forecast.jsonl"
    journal_path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    journal=journal_path.open("a",encoding="utf-8",buffering=1) if public else None
    if journal:
        journal_path.chmod(0o600)
    try:
        first=examples(a,b)
        import itertools
        dataset=itertools.chain(first,wide_a(a,first) if a is not None else (),
                                wide_b(b,[r for r in first if r["source"]=="B"]) if raw_b and b else ())
        for record in dataset:
            key=record["id"]
            meta={label:record[label] for label in ("id","source","group","center_hz","shape")}
            meta.update({"source_role":"public labelled example" if key in {"A-res20","A-res60","A-res70","B-fig4d"}
                         else "held B acquisition blocks" if record["source"]=="B" else "same-source power scan",
                         "power_raw_count":record.get("power_raw_count",0),
                         "phase_raw_count":record.get("phase_raw_count",0)})
            if "excluded" in record:
                coverage.append({**meta,"included":False,"reason":record["excluded"]})
                continue
            try:
                case,details=measured_case(record)
            except ValueError as error:
                coverage.append({**meta,"included":False,"reason":str(error)})
                continue
            coverage.append({**meta,"included":True,"reason":"符合区块采样条件",**details})
            estimator=Estimator(case.start)
            all_budget=sum(x["cost"] for x in case.start["actions"].values())
            is_example=key in {"A-res20","A-res60","A-res70","B-fig4d"}
            power_only="phase" not in record
            if is_example:
                for summary,events in branch_intervention(case,estimator,record,journal):
                    branch_results.append(summary)
                    representatives.append({"record":key,"method":summary["variant"],"budget":summary["budget"],
                                            "score":summary,"events":events})
            methods=("initial","fixed","eig","joint","menu","fixed_single")
            for budget in (0,1,2,4):
                fixed_actions=None
                run_methods=methods if not power_only else ("initial","fixed","eig","joint","menu")
                for method in run_methods:
                    session=perform(case,budget,method,estimator,
                                    fixed_actions=fixed_actions if method=="fixed_single" else None,
                                    journal=journal)
                    if method=="fixed":
                        fixed_actions=list(session.history)
                    row=grade(session)
                    # All released scores independently replay the same read-only blocks.
                    if grade(replay(case,session.events))!=row:
                        raise RuntimeError("measured replay mismatch")
                    row.update({"method":method,"record":key,"group":record["group"],"author_branch":record["branch"],
                                "evidence_role":meta["source_role"],
                                "actions":",".join(row["actions"])})
                    summaries.append(row)
                    if is_example and method in ("initial","joint","fixed_single") and budget in (0,4):
                        representatives.append({"record":key,"method":method,"budget":budget,
                                                "score":row,"events":session.events})
            session=perform(case,all_budget,FULL,estimator,journal=journal)
            row=grade(replay(case,session.events))
            summaries.append({**row,"actions":",".join(row["actions"]),"method":FULL,"record":key,
                              "group":record["group"],"author_branch":record["branch"],
                              "evidence_role":"extra-budget reference"})
        meta={"sources":[key for key in SOURCES if source in (key,"both")],"eligible":sum(r["included"] for r in coverage),
              "records":len(coverage),"with_phase":sum(bool(r.get("holdout_phase_n")) for r in coverage),
              "sessions":len(summaries),"release":"Published reproduction and same-source power only",
               "coacquired_absolute_complex":0,"source_role":"overlapping teams; independence not established",
              "raw_b_included":raw_b and b is not None,
              "raw_relative_pair_records":sum(r["included"] and r["id"].startswith("B-relative_phase") for r in coverage)}
        if public:
            csv_publish(out/"records.csv",coverage)
            csv_publish(out/"scores.csv",summaries)
            csv_publish(out/"shared-branch.csv",branch_results)
            write_json(out/"manifest.json",meta)
            write_json(out/"replay-examples.json",representatives)
        return meta,summaries,coverage
    finally:
        if journal:
            journal.close()
        for package in open_inputs:
            package.close()
