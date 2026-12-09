"""Commit new independent parameter groups, including the deterministic diagnostic enrichment."""
import os
import random
import secrets
import subprocess
from benchmarks.microring_v03 import settings as v03
from benchmarks.microring_v03.lock import bound
from evaluations.microring_qwen import allocation as prior_alloc
from evaluations.microring_qwen.design import DESIGN_SEED as PRIOR_DESIGN
from evaluations.microring_qwen.lock import official as prior_official
from .allocation import assign,balance,public_split,record,STRESS
from .trial import prepare
from .common import BASE,HERE,STATE,ROOT,read_json,write_json,file_digest,json_digest

LOCK=HERE/"freeze.json"
LEGACY=["benchmarks/microring_v02","benchmarks/microring_v03","src/optobench/microring","evaluations/microring_qwen"]


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()


def sources():
    paths=[*HERE.glob("*.py"),*(HERE/"tests").glob("*.py"),HERE/"preregistration.md",
           HERE/"results/design/plan.json",HERE/"results/design/allocation.csv",HERE/"results/design/operating-points.csv"]
    return {p.relative_to(ROOT).as_posix():file_digest(p) for p in sorted(paths)}


def key(seed,cell,index):
    return v03.gid(seed,tuple(cell),index)[:15]


def past_keys():
    keys=set()
    def add(seed,c,i):
        k=key(seed,c,i)
        if k in keys:
            raise ValueError("historical seed collision")
        keys.add(k)
    for split,seed in {**v03.SEEDS,"sealed":bound("sealed"),"external":bound("external")}.items():
        for c,i in v03.allocation(split):
            add(seed,c,i)
    for i in (0,1):
        add(330851,("S1","low","spectrum"),i)
    for split in ("pilot","promptcheck","live"):
        for s,r in prior_alloc.allocation_small(split):
            add(s,r["cell"],r["index"])
    for c in v03.strata():
        for i in range(400,448):
            add(PRIOR_DESIGN,c,i)
    for s,r in prior_official():
        add(s,r["cell"],r["index"])
    for split in ("development","calibration","pilot","modelcal","live"):
        for s,r in public_split(split):
            add(s,r["cell"],r["index"])
    return keys


def stress_rows(seed,used):
    choices={"split_strong_local":[("S4","low","spectrum")],"split_weaker_local":[("S4","mid","spectrum")],
             "split_plausible_unseen":[("S4","high","spectrum"),("S4","mid","spectrum")],
             "boundary":[("S4","high","spectrum")],"strict_no_phase":[("S1",l,"spectrum") for l in v03.LEVELS],
             "independent_reference":[("S3",l,"independent") for l in v03.LEVELS],"critical_weak":[("S2","high","spectrum")],
             "shared_joint_affordable":[("S3",l,"shared") for l in ("low","mid")]}
    result=[];screened=[]
    for j,label in enumerate(STRESS):
        n=0
        separate=int(json_digest([seed,label])[:24],16)
        for i in range(1600):
            cell=choices[label][(i//2)%len(choices[label])]
            rec=record(separate,cell,150+i,2+(i+j)%3,"stress")
            physical=key(separate,cell,rec["index"])
            if physical in used:
                raise ValueError("stress overlap")
            used.add(physical);screened.append(physical)
            # Only the private allocator consumes these oracle flags; model outputs are never requested.
            case,_,s,_,_,g,_=prepare(separate,rec)
            accept={"split_strong_local":g["budget_split"] and g["visible_split"],
                    "split_weaker_local":g["budget_split"] and g["visible_split"],
                    "split_plausible_unseen":g["budget_split"] and not g["visible_split"],
                    "boundary":g["injected"] and not g["budget_split"],
                    "strict_no_phase":g["strict"] and not g["sufficient"],
                    "independent_reference":not g["sufficient"],
                    "critical_weak":not g["sufficient"],
                    "shared_joint_affordable":s.budget>=3 and g["sufficient"] and "reference" in s.history}[label]
            if accept:
                rec.update(stress=label,source=separate)
                result.append(rec);n+=1
                if n==6:
                    break
        if n!=6:
            raise ValueError("insufficient stress candidates for "+label)
    return balance(seed,result),screened


def legacy_trees():
    if git("diff","--name-only",BASE,"--",*LEGACY):
        raise ValueError("previous benchmark or formal study was modified")
    return {k:git("rev-parse",BASE+":"+k) for k in LEGACY}


def freeze():
    if LOCK.exists():
        return audit()
    files=sources()
    if git("merge-base",BASE,"HEAD")!=BASE or git("status","--porcelain","--",*files):
        raise ValueError("commit the preregistration, plan and code before binding")
    trees=legacy_trees()
    old=past_keys()
    old_n=len(old)
    old_hash=json_digest(sorted(old))
    loc=STATE/"seed.json"
    STATE.mkdir(exist_ok=True,parents=True,mode=0o700)
    if not loc.exists():
        with loc.open("x") as f:
            os.fchmod(f.fileno(),0o600);f.write(str(secrets.randbits(128))+"\n")
    seed=read_json(loc)
    counts=read_json(HERE/"results/design/plan.json")["counts"]
    main=assign(seed,counts,620,"main")
    for r in main:
        k=key(seed,r["cell"],r["index"])
        if k in old:
            raise ValueError("formal group collision")
        old.add(k)
    for j,c in enumerate(v03.strata()):
        candidates=[r for r in main if tuple(r["cell"])==c and r["budget"]==2+j%3]
        min(candidates,key=lambda r:json_digest([seed,"swap",r["group"]]))["stability"]=True
    stress,screened=stress_rows(seed,old)
    records=main+stress
    random.Random(json_digest([seed,"final schedule"])).shuffle(records)
    binding=STATE/"assignment.json"
    write_json(binding,{"main_seed":seed,"records":records},private=True)
    from evaluations.microring_qwen.experiment import identity,MODEL
    from benchmarks.microring_v03.model_trial import OPTIONS
    spec={"source_commit":git("rev-parse","HEAD"),"base":BASE,"files":files,"legacy_git_trees":trees,
          "ollama":{**identity(),"options":OPTIONS,"think":False,"timeout_s":MODEL["timeout_s"]},
          "v03_freeze":file_digest(ROOT/"benchmarks/microring_v03/freeze.json"),
          "prior_freeze":file_digest(ROOT/"evaluations/microring_qwen/freeze.json"),
          "prior_results_tree":git("rev-parse",BASE+":evaluations/microring_qwen/results"),
          "v03_results_tree":git("rev-parse",BASE+":benchmarks/microring_v03/results"),
          "excluded_keys":old_n,"exclusion_sha256":old_hash,"screened_stress_candidates":len(screened),
          "screening_commitment":json_digest(screened),"records":len(records),"binding_sha256":file_digest(binding)}
    write_json(LOCK,spec)
    return spec


def audit():
    spec=read_json(LOCK)
    if spec["files"]!=sources() or spec["legacy_git_trees"]!=legacy_trees():
        raise ValueError("freeze differs")
    return spec


def official():
    spec=audit()
    if git("show","HEAD:"+LOCK.relative_to(ROOT).as_posix())!=LOCK.read_text().strip():
        raise ValueError("commit the freeze before opening")
    loc=STATE/"assignment.json"
    if file_digest(loc)!=spec["binding_sha256"]:
        raise ValueError("private group binding differs")
    b=read_json(loc)
    return [(r.get("source",b["main_seed"]),r) for r in b["records"]]
