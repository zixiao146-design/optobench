"""Audit actual local request boundaries and distinct replies without opening any private truth."""
import argparse
from collections import Counter
import json
from pathlib import Path
from ..common import STATE,HERE,json_digest,read_json
from ..messages import TEXT,ORIGINAL


def audit():
    directory=STATE/"blind"
    archive=read_json(HERE/"results/blind/archive.json")
    banned={"truth","mechanism","difficulty","group","uid","seed","binding","true_under","detectable","observed_capable",
            "opening_capable","eligible","joint","judge_score","field_rmse","split_injected","future","a","t"}
    def keys(obj):
        if isinstance(obj,dict):
            return set(obj).union(*(keys(value) for value in obj.values()))
        if isinstance(obj,list):
            return set().union(*(keys(value) for value in obj))
        return set()
    seen=set()
    identical_repeats=0
    count=Counter()
    invalid=0
    wire_issues=Counter()
    size=Counter()
    tokens=Counter()
    server_models=set()
    reads=0
    for group,names in archive["groups"].items():
        folder=directory/group
        bundles=read_json(folder/"group.json")
        paid_by_arm={}
        requests_by_arm={}
        for name in sorted(n for n in names if n.endswith(".intent.json")):
            arm=name.split("-")[0]
            recorded=read_json(folder/name)
            body=recorded["request"]
            assert json_digest(body)==recorded["sha256"]
            assert [m["role"] for m in body["messages"]]==["system","user"]
            view=json.loads(body["messages"][1]["content"])
            base={"start","paid","templates","legal","remaining"}
            supplemental=arm[0] in ("C","D")
            assert set(view)==(base|{"supplement"} if supplemental else base)
            assert body["messages"][0]["content"]==TEXT["system"]+(" "+TEXT["extra"] if supplemental else "")
            assert not keys(view)&banned
            assert set(view["templates"])==set(ORIGINAL)
            events=bundles[arm]["events"]
            assert view["start"]==events[0]
            known={e["action"]:e["data"] for e in events if e["type"]=="observation"}
            position=int(name.split("-")[1].split(".")[0])
            if arm=="select":
                assert list(known)[:position]==[k for k in known if k in view["paid"]]
            else:
                assert set(known)==set(view["paid"])
            assert all(block==known[act] for act,block in view["paid"].items())
            remaining=view["start"]["budget"]-sum(view["start"]["actions"][a]["cost"] for a in view["paid"])
            assert view["remaining"]==remaining
            if supplemental:
                assert set(view["supplement"])=={"rows","columns","frame","coherent","units"}
                for row in view["supplement"]["rows"]:
                    assert row[0] in ORIGINAL and row[2] in {"opening",*view["paid"]}
            resp=read_json(folder/(name.split(".intent.json")[0]+".json"))
            assert resp["sha256"]==recorded["sha256"]
            if resp["raw"]:
                try:
                    raw=json.loads(resp["raw"])
                except ValueError:
                    raw={}
                    wire_issues["non_json"]+=1
                timestamp=raw.get("created_at") if isinstance(raw,dict) else None
                if timestamp:
                    wire_issues["reused_timestamp"]+=int(timestamp in seen)
                    seen.add(timestamp)
                else:
                    wire_issues["missing_timestamp"]+=1
                if isinstance(raw,dict) and "model" in raw:
                    server_models.add(raw["model"])
                    tokens[arm]+=raw.get("prompt_eval_count") or 0
            else:
                invalid+=1
            count[arm]+=1
            size[arm]+=len(body["messages"][1]["content"].encode())
            reads+=1
            if arm!="select":
                paid_by_arm[arm]=json_digest([view["start"],view["paid"]])
                requests_by_arm[arm]=recorded["sha256"]
        assert len(set(paid_by_arm.values()))==1
        for arm in "BCD":
            if arm+"repeat" in requests_by_arm:
                assert requests_by_arm[arm]==requests_by_arm[arm+"repeat"]
                assert requests_by_arm[arm]!=requests_by_arm[arm+"swap"]
                identical_repeats+=1
    return {"groups":len(archive["groups"]),"requests_checked":reads,"calls_by_role":dict(count),
            "received_distinct_server_timestamps":len(seen),"no_raw_response":invalid,"wire_issues":dict(wire_issues),"server_model_tags":sorted(server_models),
            "same_order_identical_request_pairs":identical_repeats,"forbidden_private_keys_found":0,
            "mean_user_message_bytes":{a:round(size[a]/count[a],1) for a in "BCD"},
            "mean_reported_prompt_tokens":{a:round(tokens[a]/count[a],1) for a in "BCD"}}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    result=json.dumps(audit(),indent=2,sort_keys=True)+"\n"
    if args.out:
        args.out.write_text(result,encoding="utf8")
    print(result,end="")
