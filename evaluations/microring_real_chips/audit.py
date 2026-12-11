"""Read-only reconstruction. Derive the key denominators again directly from the anonymous CSV."""
import csv
import json
import tempfile
from pathlib import Path
from collections import defaultdict
from .acquire import HERE,STATE,DEFAULT,archive,hashes,atomic
from .binding import build,digest
from .members import selected

def independent_review(out):
    from .__main__ import fixed,one,checks,publish,PUBLISHED,BOUND,RUNS,sha,read
    if out.exists() and any(out.iterdir()):raise FileExistsError("use an empty review directory")
    out.mkdir(parents=True,exist_ok=True)
    lock=fixed();cfg=read(HERE/"freeze.json")
    for k,expected in cfg["raw"].items():
        if hashes(archive(k))!=expected:raise ValueError(f"archive mismatch {k}")
    if digest(selected(True))!=cfg["selected_members"]:raise ValueError("selective extraction changed")
    if sha(STATE/"binding-key.bin")!=cfg["hmac_key_commitment"]:raise ValueError("mapping key")
    for k,expected in {**cfg["code"],**cfg["inputs"]}.items():
        if sha(HERE/k)!=expected:raise ValueError(f"frozen implementation changed {k}")
    historic=read(HERE.parents[1]/"docs/microring-exam/freeze.json")
    for f,h in historic["sha256"].items():
        if sha(HERE.parents[1]/f)!=h:raise ValueError("historic reference changed "+f)
    rebuilt=build(out/"regenerated",lock["sources"])
    if rebuilt!=lock or checks(out/"regenerated")!=checks(BOUND):raise ValueError("rebuilt raw data, labels or inputs differ")
    wires={}
    for i,uid in enumerate(sorted(lock["inputs"])):
        one(uid,i,True)
        for p in (RUNS/uid).glob("*.json"):wires[f"{uid}/{p.name}"]=sha(p)
    if digest(wires)!=read(PUBLISHED/"ledger.json")["digest"]:raise ValueError("immutable wire ledger differs")
    recomputed=out/"tables";publish(recomputed)
    got=checks(recomputed)
    for f,h in got.items():
        if sha(PUBLISHED/f)!=h:raise ValueError("public output differs: "+f)
    groups=defaultdict(dict)
    with (recomputed/"sessions.csv").open() as f:
        for v in csv.DictReader(f):groups[v["id"]][v["arm"]]=v
    if any(set(v)!={"Qold","Rold","Qextra","Rextra","Min"} for v in groups.values()):raise ValueError("unpaired")
    summaries=read(recomputed/"summary.json")
    main=[v for v in groups.values() if v["Qold"]["tier"]=="systematic" and v["Qold"]["role"]=="fixed_power"]
    e1=sum(v["Qold"]["evidence_sufficient"]=="False" or v["Qold"]["evidence_sufficient"]=="True" and bool(v["Qold"]["branch_gold"]) for v in main)
    e2=[v for v in main if v["Rextra"]["split_gold"]=="natural" and v["Rextra"]["split_visible"]=="True"]
    if e1!=summaries["E1"]["windows"] or len(e2)!=summaries["E2"]["windows"]:raise ValueError("independent denominator")
    receipt={"sessions":len(groups),"legal":sum(v["valid"]=="True" for rr in groups.values() for v in rr.values()),
             "raw_archives":len(DEFAULT),"selective_members":len(read(HERE/"members.json")),"wire_files":len(wires),
             "wire_manifest":digest(wires),"verified_output_hashes":got,"reconstructed_files":len(checks(BOUND)),
             "E1":e1,"E2":len(e2),"historical_files":len(historic["sha256"])}
    atomic(out/"receipt.json",receipt);return receipt
