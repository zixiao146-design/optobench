"""Budgeted JSONL exchange, pre-observation log and deterministic replay."""

import json
import math
import os
from uuid import uuid4

from .common import PROTOCOL, encode
from .methods import FULL, Estimator, scrambled_history


def finite(value):
    return type(value) in (int,float) and abs(value) <= 1e100 and math.isfinite(value)


def values_ok(data,n):
    return isinstance(data,list) and len(data)==n and all(finite(value) for value in data)


class Session:
    def __init__(self,case,budget,uid=None,journal=None):
        self.case = case
        self.budget = budget
        self.spent = 0
        self.history = {}
        self.answer = None
        self.stopped = False
        self.uid = uid or uuid4().hex
        self.start = json.loads(encode({"type":"start","protocol":PROTOCOL,
                                        "case_id":self.uid, "budget":budget, **case.start}))
        self.events = [self.start]
        self.journal = journal
        if self.journal:
            self.journal.write(encode(self.start)+"\n")

    def exchange(self,request):
        # The transcript retains the committed forecast before returning any data.
        self.events.append(request)
        if self.journal:
            self.journal.write(encode(request)+"\n")
            self.journal.flush()
            if isinstance(request,dict) and request.get("type")=="measure":
                os.fsync(self.journal.fileno())
        result = self._exchange(request)
        self.events.append(result)
        if self.journal:
            self.journal.write(encode(result)+"\n")
        return json.loads(encode(result))

    def _exchange(self,request):
        def fail(code):
            return {"type":"error","code":code,"remaining":self.budget-self.spent}

        if not isinstance(request,dict) or self.answer is not None:
            return fail("invalid_state")
        kind = request.get("type")
        if kind == "stop" and not self.stopped:
            self.stopped = True
            reason = "budget_exhausted" if self.budget and self.budget == self.spent else "active_stop"
            return {"type":"stopped","reason":reason,"spent":self.spent}
        if kind == "measure" and not self.stopped:
            name = request.get("action")
            if not isinstance(name,str) or name not in self.start["actions"]:
                return fail("unavailable")
            action = self.start["actions"][name]
            n, p = len(action["x"]),request.get("p_under")
            forecast = request.get("expected")
            holdout = request.get("holdout_expected")
            num_hold = len(self.start["holdout_x"])
            if not (finite(p) and 0<=p<=1 and isinstance(forecast,dict) and
                    forecast.keys()=={"under","over"} and all(values_ok(v,n) for v in forecast.values()) and
                    isinstance(holdout,dict) and holdout.keys()=={"under","over"} and all(
                        isinstance(v,dict) and v.keys()=={"power","phase"} and
                        all(values_ok(item,num_hold) for item in v.values()) for v in holdout.values())):
                return fail("invalid_forecast")
            cached = name in self.history
            if not cached and action["cost"]+self.spent > self.budget:
                return fail("over_budget")
            if not cached:
                self.history[name] = self.case.observed[name]
                self.spent += action["cost"]
            return {"type":"observation","action":name,"data":self.history[name],"cached":cached,
                    "spent":self.spent,"remaining":self.budget-self.spent}
        if kind=="submit" and self.stopped:
            n=len(self.start["holdout_x"])
            p=request.get("p_under")
            field=request.get("field")
            if not (finite(p) and 0<=p<=1 and request.get("verdict") in ("under","over","undetermined")
                    and request.get("model") in ("single_sufficient","mismatch","undetermined")
                    and type(request.get("cost")) is int and request["cost"]==self.spent
                    and values_ok(request.get("power"),n) and values_ok(request.get("phase"),n)
                    and isinstance(field,list) and len(field)==n and all(values_ok(v,2) for v in field)):
                return fail("invalid_submission")
            self.answer=request
            return {"type":"accepted","cost":self.spent}
        return fail("invalid_state")


def perform(case,budget,method,estimator=None,*,trace_id=None,fixed_actions=None,journal=None):
    session = Session(case,budget,trace_id,journal)
    # Estimator sees only a serialized start and the messages returned by exchange.
    solver = estimator or Estimator(session.start)
    history = {}
    for step in range(len(session.start["actions"])):
        policy_history = scrambled_history(history) if method=="scrambled" else history
        if fixed_actions is not None:
            name = fixed_actions[step] if step < len(fixed_actions) else None
        else:
            name = solver.choose(method,policy_history,budget-session.spent,step)
        if name is None:
            break
        msg = solver.forecast_message(name,solver.posterior(history))
        response = session.exchange(msg)
        if response["type"] != "observation":
            raise RuntimeError(f"baseline invalid action: {method} {response}")
        history[name] = response["data"]
    session.exchange({"type":"stop"})
    accepted = session.exchange(solver.final(history,session.spent,single_only=method=="fixed_single"))
    if accepted["type"] != "accepted":
        raise RuntimeError(f"baseline invalid final answer: {method} {accepted}")
    return session


def replay(case,events):
    if not events or len(events)%2 != 1:
        raise ValueError("invalid JSONL event count")
    opening = events[0]
    fresh = Session(case,opening["budget"],opening["case_id"])
    if encode(fresh.start) != encode(opening):
        raise ValueError("opening differs from judge binding")
    for request,response in zip(events[1::2],events[2::2],strict=True):
        if encode(fresh.exchange(request)) != encode(response):
            raise ValueError("observations or costs differ from judge binding")
    if fresh.answer is None:
        raise ValueError("submission incomplete")
    return fresh
