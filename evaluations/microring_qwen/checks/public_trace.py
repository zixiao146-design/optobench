"""Replay paid public observations, submitted arrays and model packets without the private binding."""
import argparse
import json
from types import SimpleNamespace
from benchmarks.microring_v03.matrix import selection
from benchmarks.microring_v03.participant import Fitter
from benchmarks.microring_v03.protocol import Session
from ..adjudicate import answer_from_reply,parsed
from ..common import HERE,read_json,json_digest
from ..messages import payload


def check(data):
    result={}
    for arm,packet in data["sessions"].items():
        events=packet["public_events"]
        start=events[0]
        observations={e["action"]:e["data"] for e in events if e["type"]=="observation"}
        case=SimpleNamespace(start=start,observed=observations)
        session=Session(case,start["budget"],start["case_id"])
        assert session.start==start
        for req,resp in zip(events[1::2],events[2::2],strict=True):
            assert session.exchange(req)==resp
        fit=Fitter(start,selection()["rule"])
        for exchange in packet["model_calls"]:
            body=exchange["request"]
            visible=json.loads(body["messages"][1]["content"])
            assert visible["start"]==start
            assert all(observations[k]==v for k,v in visible["paid"].items())
            paid_in_time_order={k:v for k,v in observations.items() if k in visible["paid"]}
            expected=payload(start,paid_in_time_order,fit,arm,tuple(visible["templates"]),visible["legal"])
            assert expected==body and json_digest(body)==exchange["request_sha256"]
        if packet["judge_score"]["valid"]:
            final=fit.answer(session.history,session.spent)
            if arm in ("B","C","D"):
                reply=parsed(json.loads(packet["model_calls"][-1]["response"]["message"]["content"]))
                final=answer_from_reply(fit,session.history,session.spent,reply)
            assert final==session.answer
        result[arm]={"actions":list(session.history),"cost":session.spent,
                     "verdict":session.answer["verdict"] if session.answer else None,
                     "request_count":len(packet["model_calls"]),"valid":session.answer is not None}
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace",choices=("success","failure","selection"))
    name=parser.parse_args().trace
    directory=HERE/"results/blind/traces"
    item=read_json(directory/"index.json")[name]
    print(json.dumps(check(read_json(directory/(name+".json"))) if item["published"] else item,ensure_ascii=False))
