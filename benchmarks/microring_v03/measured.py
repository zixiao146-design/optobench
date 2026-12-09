"""Historical measured replay. Only values from deposited instrument arrays are sold."""
from collections import Counter
from contextlib import ExitStack
from dataclasses import replace
from itertools import chain,islice
import zipfile
import numpy as np
from benchmarks.microring_v02 import measurements as old
from benchmarks.microring_v02.common import encode,json_digest,write_json
from benchmarks.microring_v02.grade import grade
from benchmarks.microring_v02.methods import Estimator
from benchmarks.microring_v02.report import csv_publish
from benchmarks.microring_v02.runner import iter_gzip,write_gzip
from .protocol import Session,replay
from .settings import OUT,RUNS

PATHS={"opening":(),"power":("power_detail",),"near":("phase_near",),"wing":("phase_wing",),
       "anchor":("reference",),"near_anchor":("phase_near","reference"),
       "anchor_near":("reference","phase_near"),"anchor_wing":("reference","phase_wing")}


def inputs(all_scans):
    with ExitStack() as ctx:
        a=ctx.enter_context(zipfile.ZipFile(old.source_file("A","Figure.zip")))
        b=ctx.enter_context(zipfile.ZipFile(old.source_file("B","FigureCode.zip")))
        first=old.examples(a,b)
        yield from first
        if all_scans:
            yield from old.wide_a(a,first)
            yield from old.wide_b(b,[r for r in first if r["source"]=="B"])


def measured_case(record):
    case,meta=old.measured_case(record)
    x=record["power_x"]*.32/record["half"]
    guard=meta["guard_mhz"]*.32/record["half"]
    available,_=old.roles(x,guard)
    ix=available[abs(x[available])>=.255]
    assert np.median(record["power"][ix])==meta["normalization"]
    case.start["normalization_monitor"]={"x":x[ix].tolist(),"raw_power":record["power"][ix].tolist(),
                                         "reducer":"median","unit":"original intensity"}
    case.start["instrument"].update(aperture="local_spectrum",reference_link="DUT_wings",
                                    reacquisition="cached_recorded_samples")
    return case,meta


def measured_pilot():
    result=[]
    for record in inputs(False):
        case,meta=measured_case(record)
        r=case.observed["reference"]
        x=np.array(r["x"])/.32
        coef=np.linalg.lstsq(np.column_stack((np.ones(len(x)),x)),np.unwrap(r["values"]),rcond=None)[0]
        result.append(dict(record=record["id"],wing_offset_rad=float(coef[0]),wing_slope_rad_per_span=float(coef[1]),
                           guard_mhz=meta["guard_mhz"],raw_reference_port=False))
    write_json(OUT/"design/measured-pilot.json",result)
    return result


def estimator(case):
    fits=Estimator(case.start).fits
    return Estimator(case.start,[*fits[:2],*[replace(f,log_weight=-1e6) for f in fits[2:]]])


def sessions(case):
    fit=estimator(case)
    for name,path in PATHS.items():
        if any(a not in case.start["actions"] for a in path):
            continue
        b=sum(case.start["actions"][a]["cost"] for a in path)
        uid=json_digest(["historical-replay",case.device,name])[:32]
        s=Session(case,b,uid)
        for a in path:
            s.exchange(fit.forecast_message(a,fit.posterior(s.history)))
        s.exchange({"type":"stop"})
        s.exchange(fit.final(s.history,s.spent,single_only=True))
        yield dict(name=name,budget=b,uid=uid,events=s.events[1:],score=grade(s))


def measured(verify=False):
    from .lock import audit
    audit(True)
    root=RUNS/"measured"
    if not verify:
        root.mkdir(exist_ok=True,parents=True,mode=0o700)
    rows=[]
    windows=[]
    seen=0
    it=inputs(True)
    while batch:=list(islice(it,32)):
        part=root/f"part-{seen:04d}.jsonl.gz"
        seen+=1
        saved=list(iter_gzip(part)) if part.is_file() else None
        if verify and saved is None:
            raise ValueError(f"missing measured shard {part}")
        if saved is not None and len(saved)!=len(batch):
            raise ValueError("measured coverage changed")
        archive=[]
        for k,record in enumerate(batch):
            identity=record["id"]
            meta=dict(record=identity,source=record["source"])
            try:
                if "excluded" in record:
                    raise ValueError(record["excluded"])
                case,details=measured_case(record)
            except ValueError as exc:
                item={**meta,"excluded":str(exc)}
                windows.append(item)
                if saved is not None and saved[k]!=item:
                    raise ValueError("exclusion changed")
                archive.append(item)
                continue
            windows.append({**meta,**details,"author_branch":"under" if identity=="A-res60" else record["branch"]})
            fingerprint=json_digest(case.start)
            if saved is None:
                item={**meta,"fingerprint":fingerprint,"runs":list(sessions(case))}
                archive.append(item)
            else:
                item=saved[k]
            if (item["record"],item["fingerprint"])!=(identity,fingerprint):
                raise ValueError("measured binding changed")
            expected=[n for n,path in PATHS.items() if all(a in case.start["actions"] for a in path)]
            if [r["name"] for r in item["runs"]]!=expected:
                raise ValueError("measured method denominator differs")
            for row in item["runs"]:
                start=Session(case,row["budget"],row["uid"]).start
                s=replay(case,[start,*row["events"]])
                mark=grade(s)
                if mark!=row["score"]:
                    raise ValueError("measured score differs")
                rows.append({**meta,"path":row["name"],"cost":mark["cost"],"verdict":mark["verdict"],
                             "phase_rmse":mark["phase_circular_rmse"],"power_rmse":mark["power_rmse"]})
        if saved is None:
            write_gzip(part,archive,private=True)
    if len(list(root.glob("part-*.jsonl.gz")))!=seen:
        raise ValueError("unexpected measured shards")
    out=OUT/"measured"
    csv_publish(out/"scores.csv",rows)
    csv_publish(out/"records.csv",windows)
    summary={"candidate_windows":len(windows),"included":sum("excluded" not in r for r in windows),
             "phase_windows":sum(bool(r.get("holdout_phase_n")) for r in windows),"sessions":len(rows),
             "absolute_complex_windows":0,"sources":2,"verified_independent_chips":0,
             "independent_reference_ports":0,"shards":seen,"row_digest":json_digest(rows)}
    write_json(out/"manifest.json",summary)
    return summary
