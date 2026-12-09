"""Print the physical measurements and scored decisions from one publicly replayed study example."""
import argparse
import json
from ..artifacts import public_example
from ..common import HERE, read_json


def view(name):
    replayed=public_example(name)
    if replayed["group"] is None:
        return replayed
    example=read_json(HERE/"results/blind/examples"/(name+".json"))
    q=example["model_calls"]["Qextra"]["intent"]["request"]
    received=json.loads(q["messages"][1]["content"])
    scored=example["judge"]
    a=scored["A"]
    return {
        "group":replayed["group"], "event":name, "main_events":replayed["main_events"], "stress_events":replayed["stress_events"],
        "observed":{"budget":a["budget"],"cost":a["cost"],"actions":a["actions"],"frame":received["supplement"]["frame"],
                    "coherent":received["supplement"]["coherent"],
                    "blocks":[{"branch":branch,"family":shape,"block":block,"n":n,"whitened_rms":rms,"sigma":sigma}
                              for branch,shape,block,n,_,__,___,rms,sigma in received["supplement"]["rows"]],
                    "visible_fold_comparison":received["appendix"]},
        "submissions":{arm:{k:r[k] for k in ("verdict","p","model","joint","correct_dual","rmse","cutoff","valid")}
                       for arm,r in scored.items()},
        "judge_after_submission":{k:a[k] for k in ("eligible","sufficient","true_under","injected","budget_split","visible_split",
                                                    "observed_branch_distance","budget_model_distance","visible_model_distance")}
    }


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    print(json.dumps(view(parser.parse_args().name),indent=2,ensure_ascii=False))
