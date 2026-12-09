"""Bind new groups before evaluating any formal device or sending a formal request."""
import os
import secrets
import subprocess
from benchmarks.microring_v02.common import ROOT
from benchmarks.microring_v03 import settings as v03
from benchmarks.microring_v03.lock import audit as old_audit,bound
from .allocation import plan,allocation_small
from .design import DESIGN_SEED
from .common import BASE,HERE,STATE,read_json,write_json,file_digest,json_digest,encode

LOCK=HERE/"freeze.json"


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()


def sources():
    paths=[*HERE.glob("*.py"),*(HERE/"tests").glob("*.py"),HERE/"prompts.json",HERE/"preregistration.md",
           HERE/"results/design/plan.json",HERE/"results/design/allocation.csv"]
    return {p.relative_to(ROOT).as_posix():file_digest(p) for p in sorted(paths)}


def roles(seed):
    counts=read_json(HERE/"results/design/plan.json")["counts"]
    rows=plan(seed,counts,offset=700)
    for c in v03.strata():
        cell=[r for r in rows if tuple(r["cell"])==c]
        # One per layer per secondary test. Budget spread is fixed by cell.
        j=list(v03.strata()).index(c)
        for test in ("stability","selection"):
            candidates=[r for r in cell if r["budget"]==(2,3,4)[j%3]]
            pick=min(candidates,key=lambda r:json_digest([seed,test,r["group"]]))
            pick[test]=True
    return rows


def unique(seed,records):
    known=set()
    def add(s,c,i):
        key=int(v03.gid(s,tuple(c),i)[:15],16)
        if key in known:
            raise ValueError("overlapping generator key")
        known.add(key)
    for split,s in {**v03.SEEDS,"sealed":bound("sealed"),"external":bound("external")}.items():
        for c,i in v03.allocation(split):
            add(s,c,i)
    for i in (0,1):
        add(330851,("S1","low","spectrum"),i)
    for split in ("pilot","promptcheck","live"):
        for s,r in allocation_small(split):
            add(s,r["cell"],r["index"])
    for c in v03.strata():
        for i in range(400,448):
            add(DESIGN_SEED,c,i)
    before=len(known)
    for r in records:
        add(seed,r["cell"],r["index"])
    return before,len(records)


def freeze():
    if LOCK.exists():
        audit()
        return read_json(LOCK)
    old_audit(True)
    if git("merge-base",BASE,"HEAD")!=BASE or git("status","--porcelain","--",*sources()):
        raise ValueError("commit preregistration, design, code and prompts first")
    loc=STATE/"assignment.json"
    if not loc.exists():
        STATE.mkdir(parents=True,exist_ok=True,mode=0o700)
        with loc.open("x") as f:
            os.fchmod(f.fileno(),0o600)
            f.write(encode({"seed":secrets.randbits(128)})+"\n")
    seed=read_json(loc)["seed"]
    records=roles(seed)
    before,n=unique(seed,records)
    spec={"source_commit":git("rev-parse","HEAD"),"v03_base":BASE,"files":sources(),
          "v03_freeze_sha256":file_digest(v03.HERE/"freeze.json"),
          "binding_sha256":file_digest(loc),"allocation_sha256":json_digest(records),"groups":n,
          "excluded_generator_keys_checked":before}
    write_json(LOCK,spec)
    return spec


def audit():
    spec=read_json(LOCK)
    old_audit(True)
    if spec["files"]!=sources() or file_digest(v03.HERE/"freeze.json")!=spec["v03_freeze_sha256"]:
        raise ValueError("frozen inputs have changed")
    return spec


def official():
    spec=audit()
    if git("show","HEAD:"+LOCK.relative_to(ROOT).as_posix())!=LOCK.read_text().strip():
        raise ValueError("freeze must be committed before opening")
    loc=STATE/"assignment.json"
    if file_digest(loc)!=spec["binding_sha256"]:
        raise ValueError("wrong private binding")
    seed=read_json(loc)["seed"]
    records=roles(seed)
    if json_digest(records)!=spec["allocation_sha256"]:
        raise ValueError("group, budget, order or secondary subset differs")
    return [(seed,r) for r in records]
