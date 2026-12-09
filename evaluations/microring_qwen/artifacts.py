"""Release selected actual conversations, paired decisions and commitments to every raw request."""
from collections import Counter, defaultdict
import json
from .common import ARMS,STATE,file_digest,json_digest,read_json,write_json,csv_publish


def files_at(root):
    return {p.relative_to(root).as_posix():file_digest(p) for p in sorted(root.rglob("*")) if p.is_file()}


def transitions(index,out):
    rows=[]
    for a,b in (("B","C"),("D","C"),("A","B")):
        for k in sorted(index[a]):
            first,second=index[a][k],index[b][k]
            if first["evidence_sha256"]!=second["evidence_sha256"]:
                raise ValueError("unmatched evidence")
            if not first["eligible"]:
                continue
            rows.append(dict(group=k,comparison=b+" minus "+a,cell=first["cell"],actions=first["actions"],
                             enough=first["sufficient"],first_valid=first["valid"],second_valid=second["valid"],
                             first_verdict=first["verdict"],second_verdict=second["verdict"],
                             first_applicability=first["model"],second_applicability=second["model"],
                             first_joint=first["joint"],second_joint=second["joint"],
                             first_prediction=first["prediction"],second_prediction=second["prediction"],
                             first_wrong=first["wrong_with_evidence"],second_wrong=second["wrong_with_evidence"],
                             first_abstained=first["abstain_with_evidence"],second_abstained=second["abstain_with_evidence"]))
    csv_publish(out/"transitions.csv",rows)


def published(records,out):
    index=defaultdict(dict)
    for r in records:
        index[r["arm"]][r["group"]]=r
    transitions(index,out)
    keys=sorted(index["A"])
    supplemental_keys=sorted(index["select"])
    def eligible_group(k):
        return index["A"][k]["eligible"]
    pools={
        "success":[(k,"C passes, B fails") for k in keys if eligible_group(k) and index["C"][k]["joint"] and not index["B"][k]["joint"]],
        "failure":[(k,"B passes, C fails") for k in keys if eligible_group(k) and index["B"][k]["joint"] and not index["C"][k]["joint"]],
        "selection":[(k,"purchase makes phase unaffordable and eliminates a feasible disambiguation") for k in supplemental_keys if index["select"][k]["priced_out_phase"]]}
    counts={q:len(v) for q,v in pools.items()}
    if not pools["failure"]:
        pools["failure"]=[(k,"A passes, C fails") for k in keys if eligible_group(k) and index["A"][k]["joint"] and not index["C"][k]["joint"]]
    if not pools["selection"]:
        pools["selection"]=[(k,"premature stop") for k in supplemental_keys if index["select"][k]["early"]]
    if not pools["selection"]:
        pools["selection"]=[(k,"A passes, selector fails") for k in supplemental_keys if index["A"][k]["joint"] and not index["select"][k]["joint"]]
    manifest={}
    for kind,group_pool in pools.items():
        if not group_pool:
            manifest[kind]={"preferred_events":counts[kind],"published":False}
            continue
        key,reason=group_pool[0]
        folder=STATE/"blind"/key
        bundle=read_json(folder/"group.json")
        arms=("A","select") if kind=="selection" else ARMS
        sessions={}
        for arm in arms:
            packet=bundle[arm]
            exchanges=[]
            for entry in packet["requests"]:
                call=entry["key"]
                inp=read_json(folder/(call+".intent.json"))
                resp=read_json(folder/(call+".json"))
                if inp["sha256"]!=entry["sha256"] or resp["sha256"]!=entry["sha256"]:
                    raise ValueError("request commitment drift")
                exchanges.append({"request":inp["request"],"request_sha256":inp["sha256"],
                                  "response":json.loads(resp["raw"]) if resp["raw"] else None,"error":resp["error"]})
            sessions[arm]={"public_events":packet["events"],"model_calls":exchanges,"judge_score":packet["score"]}
        write_json(out/"traces"/(kind+".json"),{"group":key,"selection_reason":reason,"sessions":sessions})
        manifest[kind]={"group":key,"criterion":reason,"preferred_events":counts[kind],"matching_events":len(group_pool),"published":True}
    write_json(out/"traces/index.json",manifest)
    # Hash the original, byte-preserved response, request intent and trajectory for every group.
    archive={}
    for group in keys:
        directory=STATE/"blind"/group
        archive[group]=files_at(directory)
    write_json(out/"archive.json",{"groups":archive,"sha256":json_digest(archive),
                                   "files":sum(map(len,archive.values()))})
    return manifest
