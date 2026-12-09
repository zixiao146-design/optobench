"""Read the previous study as known evidence. Its labels never enter this study's design."""
import csv
import json
from collections import Counter
from benchmarks.microring_v03.devices import capabilities,devices
from benchmarks.microring_v03.matrix import selection
from benchmarks.microring_v03.participant import Fitter
from benchmarks.microring_v03.protocol import replay
from evaluations.microring_qwen import common as previous
from evaluations.microring_qwen.lock import official
from evaluations.microring_qwen.checks.public_trace import check
from .common import OUT,read_json,write_json,json_digest,file_digest


def run():
    directory=previous.HERE/"results/blind"
    with (directory/"groups.csv").open() as stream:
        data=list(csv.DictReader(stream))
    arms={a:{r["group"]:r for r in data if r["arm"]==a} for a in "ABC"}
    groups=arms["A"]
    yes=lambda r,k:r[k]=="True"
    evidence=Counter()
    verified=0
    shapes=set()
    columns={}
    for k in groups:
        for arm in ("C","D"):
            logged=read_json(previous.STATE/"blind"/k/(arm+"-0.intent.json"))
            req=logged["request"]
            assert json_digest(req)==logged["sha256"]
            table=json.loads(req["messages"][1]["content"])["supplement"]
            columns[arm]=table["columns"]
            shapes.add(tuple(sorted(set(row[1] for row in table["rows"]))))
            evidence[arm]+=len(table["rows"])
            verified+=1
    single=[k for k,r in groups.items() if not yes(r,"injected")]
    split=[k for k,r in groups.items() if yes(r,"detectable")]
    boundary=[k for k,r in groups.items() if yes(r,"injected") and not yes(r,"detectable")]
    panel={}
    for arm in "AC":
        m=arms[arm]
        s=sum(m[k]["model"]=="single_sufficient" for k in single)
        d=sum(m[k]["model"]=="mismatch" for k in split)
        panel[arm]={"single":[s,len(single)],"split":[d,len(split)],"balanced":(s/len(single)+d/len(split))/2}
    gains=sum(yes(r,"joint") and not yes(arms["B"][k],"joint") for k,r in arms["C"].items())
    losses=sum(not yes(r,"joint") and yes(arms["B"][k],"joint") for k,r in arms["C"].items())
    counts=[len(groups),sum(yes(r,"eligible") for r in groups.values()),sum(yes(r,"sufficient") for r in groups.values()),
            sum(not yes(r,"sufficient") for r in groups.values()),len(split),len(boundary),gains,losses,
            sum(yes(r,"unsupported_unique") for r in arms["C"].values())]
    assert counts==[378,298,292,86,36,18,142,6,32] and panel["C"]["single"]==[322,324]
    assert panel["A"]["split"]==[34,36] and panel["C"]["split"]==[0,36]
    trace=read_json(directory/"traces/failure.json")
    check(trace)
    seed,rec=next((s,r) for s,r in official() if r["group"]==trace["group"])
    cs=devices(seed,tuple(rec["cell"]),rec["index"])
    case=cs[rec["twin_coin"]%len(cs)]
    s=replay(case,trace["sessions"]["A"]["public_events"])
    fit=Fitter(s.start,selection()["rule"])
    w=fit.posterior(s.history)[0]
    oracle=capabilities(case)
    actual=next(d for a,(_,_,d) in oracle.items() if set(a)==set(s.history))
    packet=json.loads(trace["sessions"]["C"]["model_calls"][0]["request"]["messages"][1]["content"])
    audit={"denominators_in_order":counts,"roles":["groups","opening","sufficient","insufficient","budget_detectable",
           "boundary","C_only_vs_B","B_only_vs_C","C_unsupported"],"verified_actual_intents":verified,
           "actual_columns":columns,"rows_read":dict(evidence),"shape_sets":sorted(shapes),"natural_balanced_recall":panel,
           "boundary_group_ids":sorted(boundary),"trace":trace["group"],"observed_actions":list(s.history),
           "budget_model_distance":max(d for c,_,d in oracle.values() if c<=s.budget),
           "purchased_v03_model_distance":actual,"A_doublet_probability":float(w[2]+w[3]),"rows":packet["supplement"]["rows"],
           "scores_sha256":file_digest(directory/"groups.csv"),"historical_archive_sha256":file_digest(directory/"archive.json")}
    write_json(OUT/"history/audit.json",audit)
    return audit
