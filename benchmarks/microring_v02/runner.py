"""Cold-start matrix, atomic shards and independent replay."""

import concurrent.futures
import gzip
import hashlib
import json
import os
import secrets
import subprocess
import time

from .common import CONFIG, FROZEN, ROOT, STATE, atomic, encode, frozen_spec, json_digest, read_json, source_hashes, write_json
from .grade import expert_gates, grade
from .methods import FULL, METHODS, Estimator
from .protocol import perform, replay
from .simulate import LEVELS, MECHANISMS, cases_for_group, oracle


def git_head():
    result = subprocess.run(["git","rev-parse","HEAD"],cwd=ROOT,check=True,capture_output=True,text=True)
    return result.stdout.strip()


def layout(suite, limit):
    config = CONFIG["groups_per_cell"]
    per = config[suite]
    full = len(LEVELS)*len(MECHANISMS)*per
    if limit is not None and (limit <= 0 or limit > full):
        raise ValueError("group limit outside configured matrix")
    return per,limit or full


def plan(suite,limit=None):
    n,total = layout(suite,limit)
    source = source_hashes()
    if suite == "sealed":
        if limit:
            raise ValueError("formal simulation requires the complete allocation")
        freeze = frozen_spec()
        private = STATE/"private"
        private.mkdir(parents=True,exist_ok=True,mode=0o700)
        token = private/"sealed-seed.json"
        if not token.is_file():
            # Exclusive creation makes concurrent or interrupted launches share a seed.
            try:
                with token.open("x",encoding="utf-8") as handle:
                    os.fchmod(handle.fileno(),0o600)
                    handle.write(encode({"seed":secrets.randbits(62),"freeze":json_digest(freeze)})+"\n")
            except FileExistsError:
                pass
        stored = read_json(token)
        if stored["freeze"] != json_digest(freeze):
            raise RuntimeError("private seed belongs to a different freeze")
        seed = stored["seed"]
        mapping_commitment = json_digest([json_digest([seed,i])[:22] for i in range(total)])
    else:
        seed = CONFIG["development_seed"]
        mapping_commitment = json_digest([json_digest([seed,i])[:22] for i in range(total)])
    info = {"suite":suite,"per_cell":n,"groups":total,"budget":CONFIG["budgets"],
            "methods":[*METHODS,FULL],"config_sha256":json_digest(CONFIG),
            "source_sha256":json_digest(source),"mapping_sha256":mapping_commitment,
            "seed_commitment":json_digest([seed,suite])}
    if suite != "sealed":
        info["development_seed"] = seed
    return seed,info


def iter_gzip(path):
    with gzip.open(path,"rt",encoding="utf-8") as stream:
        for line in stream:
            yield json.loads(line)


def write_gzip(path, rows, private=False):
    def writer(temp):
        with temp.open("wb") as output, gzip.GzipFile(filename="",fileobj=output,mode="wb",compresslevel=3,mtime=0) as file:
            for row in rows:
                file.write((encode(row)+"\n").encode())
    atomic(path,writer,private=private)


def evaluate_case(case):
    reference = oracle(case)
    estimator = Estimator(case.start)
    all_budget = sum(a["cost"] for a in case.start["actions"].values())
    for budget in [*CONFIG["budgets"],all_budget]:
        fixed_actions = None
        for method in ((FULL,) if budget==all_budget else METHODS):
            session = perform(case,budget,method,estimator,trace_id=json_digest([case.device,budget,method])[:25],
                              fixed_actions=fixed_actions if method=="fixed_single" else None)
            mark = grade(session,reference)
            if method=="fixed":
                fixed_actions = mark["actions"]
            yield {"method":method,"score":mark,"events":session.events}


def build_shard(spec):
    path, seed, per, ordinals, run_id = spec

    def rows():
        yield {"index":list(ordinals),"run_id":run_id}
        for ordinal in ordinals:
            for case in cases_for_group(seed,ordinal,per):
                for record in evaluate_case(case):
                    outcome=record["score"]
                    yield {"key":[case.group,case.device,outcome["budget"],record["method"],0,run_id],
                           "ordinal":ordinal,**record}
    write_gzip(path,rows(),private=True)
    return path.name


def verify_shard(spec):
    path,seed,per,ordinals,run_id = spec
    iterable=iter_gzip(path)
    if next(iterable) != {"index":list(ordinals),"run_id":run_id}:
        raise RuntimeError(f"invalid shard header {path.name}")
    lookup={i:{c.device:(c,oracle(c)) for c in cases_for_group(seed,i,per)} for i in ordinals}
    expected={(i,device,budget,method) for i,cases in lookup.items() for device in cases
              for budget,method in [*((n,m) for n in CONFIG["budgets"] for m in METHODS),(6,FULL)]}
    seen=set()
    for row in iterable:
        pg,device,budget,method,rep,cfg=row["key"]
        number=row["ordinal"]
        key=(number,device,budget,method)
        if key not in expected or key in seen or rep!=0 or cfg!=run_id:
            raise RuntimeError("duplicate or out-of-allocation scoring key")
        seen.add(key)
        case,info=lookup[number][device]
        if pg!=case.group or grade(replay(case,row["events"]),info)!=row["score"]:
            raise RuntimeError("independent replay differs")
    if seen!=expected:
        raise RuntimeError("incomplete shard")
    return len(seen)


def run_jobs(suite,limit,workers,max_shards=None,verify=False):
    seed,info=plan(suite,limit)
    run_id=json_digest(info)
    root=STATE/"runs"/f"{suite}-{run_id[:16]}"
    root.mkdir(parents=True,exist_ok=True,mode=0o700)
    step=CONFIG["cases_per_shard"]
    parts=[range(i,min(i+step,info["groups"])) for i in range(0,info["groups"],step)]
    specs=[(root/f"part-{i:04d}.jsonl.gz",seed,info["per_cell"],ids,run_id) for i,ids in enumerate(parts)]
    path=root/"status.json"
    started=time.monotonic()
    old=read_json(path) if path.is_file() else {}
    status={"configuration":info,"code_sha":git_head(),"run_id":run_id,"shards":len(specs),
            "workers":workers,"previous_failure":old.get("failure"),
            "next":f"python -m benchmarks.microring_v02 run --suite {suite}"}
    current=[job[0].name for job in specs if job[0].is_file()]
    todo=[p for p in specs if p[0].name not in current]
    status["done"]=current
    status["failure"]=None
    status["seconds_accumulated"]=old.get("seconds_accumulated",0.)
    if verify and todo:
        raise RuntimeError("cannot verify missing shards")
    selected=specs if verify else todo[:max_shards]
    action=verify_shard if verify else build_shard
    count=0
    print(encode({"suite":suite,"planned_shards":len(specs),"existing_shards":len(current),
                  "workers":workers,"run_id":run_id[:16],"selected_shards":len(selected)}),flush=True)
    try:
        if not verify:
            write_json(path,status,private=True)
        if selected:
            if workers==1:
                outputs=map(action,selected)
                for output in outputs:
                    if verify:
                        count+=output
                    else:
                        status["done"].append(output)
                        write_json(path,status,private=True)
                        print(f"shard {output} {len(status['done'])}/{len(specs)}",flush=True)
            else:
                with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as pool:
                    futures=[pool.submit(action,p) for p in selected]
                    for task in concurrent.futures.as_completed(futures):
                        output=task.result()
                        if verify:
                            count+=output
                        else:
                            status["done"].append(output)
                            write_json(path,status,private=True)
                            print(f"shard {output} {len(status['done'])}/{len(specs)}",flush=True)
    except BaseException as error:
        if not verify:
            status["failure"]=f"{type(error).__name__}: {error}"
        raise
    finally:
        elapsed=round(time.monotonic()-started,3)
        status["last_seconds"]=elapsed
        if not verify:
            status["seconds_accumulated"]+=elapsed
            status["done"]=sorted(set(status["done"]))
            status["shard_bytes"]=sum(spec[0].stat().st_size for spec in specs if spec[0].is_file())
            write_json(path,status,private=True)
    if verify:
        print(encode({"verified_sessions":count,"seconds":elapsed,"run_id":run_id[:16]}),flush=True)
    return root,info,specs


def public_matrix(root,info,specs):
    rows=[]
    seen=set()
    for path,_,_,ordinals,run_id in specs:
        iterable=iter_gzip(path)
        if next(iterable) != {"index":list(ordinals),"run_id":run_id}:
            raise RuntimeError("shard belongs to another configuration")
        for row in iterable:
            key=row["key"]
            if key[-1]!=run_id or tuple(key) in seen:
                raise RuntimeError("duplicate or mismatched score record")
            seen.add(tuple(key))
            cluster=json_digest(["publication",info["mapping_sha256"],key[0]])[:16]
            item=json_digest(["publication",info["mapping_sha256"],key[1]])[:16]
            rows.append({"group":cluster,"case":item,"method":row["method"],**row["score"]})
    return sorted(rows,key=lambda row:(row["group"],row["case"],row["budget"],row["method"]))


def freeze_plan():
    spec={
        "protocol":CONFIG["protocol"],"config":CONFIG,"code_sha":git_head(),
        "source_sha256":source_hashes(),
        "independence":"Twelve cells, independent ordinal groups, exchanged devices never split; measured units acquisition and device if identified.",
        "roles":"Fixed continuous holdout blocks plus guard; public cases disclose neither simulation cell nor group.",
        "analysis":{
            "primary":"eig minus menu, common terminal fit, paired within independent parameter group, separately by budget",
            "primary_outcomes":["field_rmse","cost"],
            "interval":"2000 percentile paired cluster bootstrap draws, 95%",
            "secondary":["joint success","unsupported unique","abstention","Brier","split recall","no-split false positive"],
        },
        "sealed":"draw high-entropy local seed after freeze; public run manifest commits mapping and seed",
    }
    if FROZEN.exists():
        raise FileExistsError("a freeze already exists; do not update this version")
    write_json(FROZEN,spec)
    print(encode({"freeze_sha256":json_digest(spec),"path":str(FROZEN)}))
