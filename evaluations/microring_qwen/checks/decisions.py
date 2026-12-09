"""Descriptive localization of observed decisions after the confirmatory test. Public input only."""
import ast
from collections import Counter,defaultdict
import csv
import json
from ..common import HERE
from ..statistics import Groups


def readout():
    with (HERE/"results/blind/groups.csv").open(encoding="utf8",newline="") as stream:
        groups=defaultdict(dict)
        for r in csv.DictReader(stream):
            groups[r["arm"]][r["group"]]=r
    def yes(r,key):
        return r[key]=="True"
    def stage(r):
        if not yes(r,"valid"):
            return "protocol"
        if not yes(r,"sufficient"):
            return "insufficient_evidence"
        if yes(r,"dual"):
            return "abstained"
        return "field_only" if yes(r,"correct_branch") else "wrong_branch"
    transitions={}
    for arm,ref in (("C","B"),("C","D"),("A","B"),("A","C")):
        by_action=defaultdict(Counter)
        loss=defaultdict(Counter)
        for k,a in groups[arm].items():
            b=groups[ref][k]
            if not yes(a,"eligible"):
                continue
            name=" + ".join(ast.literal_eval(a["actions"])) or "opening"
            by_action[name]["eligible"]+=1
            if a["joint"]!=b["joint"]:
                key="left_only" if yes(a,"joint") else "right_only"
                by_action[name][key]+=1
                loser=b if yes(a,"joint") else a
                loss[key][stage(loser)]+=1
        transitions[arm+"-"+ref]={"by_action":dict(by_action),"decision_in_discordant_pair":dict(loss)}
    metrics={}
    for arm in "ABCD":
        confusion=Counter()
        conflicts=0
        for r in groups[arm].values():
            if yes(r,"sufficient"):
                label="under" if yes(r,"true_under") else "over"
                confusion[label+" to "+r["verdict"]]+=1
            if yes(r,"unique") and float(r["p"])!=.5:
                conflicts+=((r["verdict"]=="under")!=(float(r["p"])>.5))
        metrics[arm]={"sufficient_decisions":dict(confusion),"unique_probability_sign_conflicts":conflicts,
                      "unique_denominator":sum(yes(r,"unique") for r in groups[arm].values())}
    paired={}
    for field,denominator in (("unsupported_unique",lambda r:not yes(r,"sufficient")),
                              ("missed_split",lambda r:yes(r,"detectable"))):
        g=Groups(list(groups["C"].values()))
        den=g.arr(denominator)
        diff=g.arr(lambda r:int(yes(r,field))-int(yes(groups["A"][r["group"]],field)))
        paired[field]={"contrast":"C-A","denominator":int(sum(den)),**g.effect(den*diff,den)}
    agreement={}
    for arm in "BCD":
        records=groups[arm+"repeat"]
        n=0; deviations=[]
        for k,r in sorted(records.items()):
            primary=groups[arm][k]
            if all(r[f]==primary[f] for f in ("p","verdict","model","valid")):
                n+=1
            else:
                deviations.append({"group":k,"first_p":primary["p"],"repeat_p":r["p"],
                                   "same_verdict":primary["verdict"]==r["verdict"],"same_model":primary["model"]==r["model"]})
        agreement[arm]={"exact_parsed_decision_equal":n,"denominator":len(records),"differences":deviations}
    return {"matched_transitions":transitions,"decision_profile":metrics,"exploratory_paired_risks":paired,
            "identical_request_semantic_agreement":agreement}


if __name__=="__main__":
    print(json.dumps(readout(),indent=2,ensure_ascii=False,sort_keys=True))
