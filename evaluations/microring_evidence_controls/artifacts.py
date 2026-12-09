"""Public replay never reads a physical parameter. Ground-truth fields live in a separate judge record."""
import json
from collections import defaultdict,Counter
from types import SimpleNamespace
from benchmarks.microring_v03.matrix import selection
from benchmarks.microring_v03.participant import Fitter
from benchmarks.microring_v03.protocol import replay
from evaluations.microring_qwen.adjudicate import answer_from_reply
from .common import HERE,STATE,read_json,write_json,json_digest,file_digest,QARMS
from .packet import packet,predictive_check,ORIGINAL
from .trial import decode,kind,quality
from .rules import features,decide


def files(root):
    return {p.relative_to(root).as_posix():file_digest(p) for p in sorted(root.rglob("*")) if p.is_file()}


def publish(records,out):
    groups=defaultdict(dict)
    for r in records:
        groups[r["group"]][r["arm"]]=r
    archive={};stamps=set();calls=0;size=0
    token=defaultdict(list);byte=defaultdict(list);limit=Counter()
    for k,g in sorted(groups.items()):
        folder=STATE/"blind"/k
        archive[k]=files(folder)
        size+=sum((folder/n).stat().st_size for n in archive[k])
        if len({r["evidence_sha256"] for r in g.values()})!=1 or len({r["cost"] for r in g.values()})!=1:
            raise ValueError("different paid evidence")
        for q,r in (("Qold","Min"),("Qold","Rold"),("Qsingle","Rsingle"),("Qextra","Rextra"),("Qecho","Recho")):
            assert g[q]["packet_sha256"]==g[r]["packet_sha256"]
        assert g["Qextra"]["rendered_bytes"]==g["Qecho"]["rendered_bytes"]
        for a,r in g.items():
            if a.startswith("Q"):
                intent=read_json(folder/(a+".intent.json"));body=intent["request"];view=decode(body)
                assert json_digest(body)==r["packet_sha256"]==intent["sha256"]
                assert [m["role"] for m in body["messages"]]==["system","user"]
                assert set(view)<={"start","paid","templates","legal","remaining","supplement","appendix"}
                assert view["remaining"]==r["budget"]-r["cost"] and set(view["paid"])==set(r["actions"])
                assert all(v[2] in {"opening",*view["paid"]} for v in view["supplement"]["rows"])
                calls+=1
                if r["server_time"]:
                    if r["server_time"] in stamps:raise ValueError("reused server response")
                    stamps.add(r["server_time"])
                if r["error"] and ("length" in r["error"] or "context" in r["error"]):limit[a]+=1
                token[a].append(r["prompt_tokens"]);byte[a].append(r["rendered_bytes"])
    write_json(out/"archive.json",{"groups":archive,"sha256":json_digest(archive),"files":sum(map(len,archive.values())),"bytes":size})
    token_gap=[g["Qextra"]["prompt_tokens"]-g["Qecho"]["prompt_tokens"] for g in groups.values()
               if g["Qextra"]["valid"] and g["Qecho"]["valid"]]
    wire={"requests":calls,"distinct_response_times":len(stamps),"truncation_failures":dict(limit),
          "extra_echo_equal_rendered_bytes":len(groups),"extra_minus_echo_tokens_min_mean_max":
             [min(token_gap),sum(token_gap)/len(token_gap),max(token_gap)] if token_gap else None,
          "tokens":{a:[min(v),sum(v)/len(v),max(v)] for a,v in token.items()},
          "rendered_bytes_mean":{a:sum(v)/len(v) for a,v in byte.items()},
          "same_packet_all_readers":len(groups),"native_and_common_arrays_equal":sum(g["A"]["field_sha256"]==g["A"]["native_field_sha256"] for g in groups.values()),
          "native_and_common_joint_equal":sum(g["A"]["native_joint"]==g["A"]["joint"] for g in groups.values())}
    write_json(out/"requests.json",wire)
    index={}
    for dimension in ("dual","split","branch_vs_min"):
        for case_type in ("gain","regression","both_wrong"):
            candidates=[]
            for k,g in groups.items():
                x,b=(g["Qold"],g["Min"]) if dimension=="branch_vs_min" else (g["Qextra"],g["Qold"])
                if dimension=="dual":
                    if x["sufficient"]:continue
                    left,right=x["correct_dual"],b["correct_dual"]
                elif dimension=="split":
                    if not x["budget_split"]:continue
                    left,right=x["model"]=="mismatch",b["model"]=="mismatch"
                else:
                    if not x["eligible"]:continue
                    left,right=x["joint"],b["joint"]
                expected={"gain":(True,False),"regression":(False,True),"both_wrong":(False,False)}[case_type]
                if (left,right)==expected:candidates.append((int(x["panel"]!="main"),k))
            name=dimension+"-"+case_type
            m=sum(t==0 for t,_ in candidates)
            index[name]={"main_events":m,"stress_events":len(candidates)-m,"group":None}
            if not candidates:continue
            _,k=min(candidates);index[name]["group"]=k
            folder=STATE/"blind"/k
            bundle=read_json(folder/"group.json")
            calls={a:{"intent":read_json(folder/(a+".intent.json")),"response":read_json(folder/(a+".json"))} for a in QARMS}
            selected=("A","Qold","Qsingle","Qextra","Qecho","Min","Rold","Rsingle","Rextra")
            write_json(out/"examples"/(name+".json"),{"group":k,"criterion":name,"numeric_events":bundle["numeric_events"],
                       "model_calls":calls,"submissions":{a:bundle["arms"][a]["answer"] for a in selected},
                       "judge":{a:bundle["arms"][a]["score"] for a in selected}})
    write_json(out/"examples/index.json",index)


def public_example(name,root=None):
    folder=(root or HERE/"results/blind")/"examples"
    index=read_json(folder/"index.json")
    info=index[name]
    if info["group"] is None:return info
    obj=read_json(folder/(name+".json"))
    events=obj["numeric_events"];start=events[0]
    observed={e["action"]:e["data"] for e in events if e["type"]=="observation"}
    s=replay(SimpleNamespace(start=start,observed=observed),events)
    fit=Fitter(start,selection()["rule"])
    cv=predictive_check(start,s.history)
    cfg=read_json(HERE/"results/design/plan.json")["rule"]
    for a,gold in obj["submissions"].items():
        rec=obj["judge"][a]
        order=tuple(rec["order"].split("/"))
        body=packet(start,s.history,fit,kind(a),order,cv)
        if a=="A":
            decision={k:s.answer[k] for k in ("verdict","model","p_under")}
        elif a.startswith("Q"):
            call=obj["model_calls"][a]
            if body!=call["intent"]["request"] or json_digest(body)!=rec["packet_sha256"]:raise ValueError("public renderer mismatch")
            try:
                decision=quality(call["response"])[0]
            except (ValueError,KeyError,TypeError):
                assert gold is None and not rec["valid"]
                continue
        else:
            decision=decide(features(decode(body),cfg["exponent"],cfg["cv_weight"]),a,cfg)
        assert answer_from_reply(fit,s.history,s.spent,decision)==gold
    return {"group":obj["group"],"criterion":name,"cost":s.spent,"replayed":list(obj["submissions"]),**info}
