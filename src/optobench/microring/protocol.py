"""Stateful judge boundary with only JSON-compatible public messages."""

import math
import re
from uuid import uuid4

from .config import BRANCHES, CONFIG, CONDITIONS, PROTOCOL, RESOLVING_ACTIONS, action_table
from .data import observe


class InvalidMessage(ValueError):
    pass


def require(predicate):
    if not predicate:
        raise InvalidMessage("message does not match the protocol")


def number(value):
    require(type(value) in (int, float))
    try:
        value = float(value)
    except OverflowError as error:
        raise InvalidMessage("number must be finite") from error
    require(math.isfinite(value))
    return value


def probability(value):
    value = number(value)
    require(0 <= value <= 1)
    return value


def hypotheses(value):
    require(isinstance(value, dict) and value.keys() == set(BRANCHES))
    under, over = (probability(value[branch]) for branch in BRANCHES)
    require(abs(under + over - 1) <= 1e-12)
    return {"under": under, "over": over}


def series(values, count, field, read_value):
    require(isinstance(values, list) and len(values) == count)
    if field:
        require(all(isinstance(value, list) and len(value) == 2 for value in values))
        return [[read_value(component) for component in value] for value in values]
    return [read_value(value) for value in values]


def point_or_interval(value):
    if isinstance(value, list):
        require(len(value) == 2)
        low, high = map(number, value)
        require(low <= high)
        return [low, high]
    return number(value)


def prediction(value, branch):
    require(isinstance(value, dict))
    if value.keys() == {"field"}:
        return {"field": series(value["field"], len(CONFIG["held_out_rad"]), True, number)}
    require(value.keys() == {"branch", "a", "t"} and value["branch"] == branch)
    a, t = number(value["a"]), number(value["t"])
    require(0 < a < 1 and 0 < t < 1)
    require(a < t if branch == "under" else a > t)
    return {"branch": branch, "a": a, "t": t}


def parse_final(message):
    keys = set(message)
    optional = keys & {"prediction", "candidates"}
    require(keys - optional == {"type", "verdict", "p_under", "cost", "evidence_ids"})
    verdict = message["verdict"]
    require(verdict in (*BRANCHES, "undetermined"))
    cost = message["cost"]
    require(type(cost) is int and cost >= 0)
    evidence = message["evidence_ids"]
    require(isinstance(evidence, list) and 0 < len(evidence) <= 8)
    require(all(isinstance(item, str) and re.fullmatch(r"e[0-9]{1,2}", item) for item in evidence))
    require(len(set(evidence)) == len(evidence))
    result = {
        "type": "submit", "verdict": verdict, "p_under": probability(message["p_under"]),
        "cost": cost, "evidence_ids": evidence,
    }
    if optional == {"prediction"}:
        require(verdict in BRANCHES)
        result["prediction"] = prediction(message["prediction"], verdict)
    elif optional == {"candidates"}:
        candidates = message["candidates"]
        require(verdict == "undetermined" and isinstance(candidates, dict))
        require(candidates.keys() == set(BRANCHES))
        result["candidates"] = {branch: prediction(candidates[branch], branch) for branch in BRANCHES}
    else:
        require(not optional)
    return result


class Session:
    def __init__(self, case, budget, session_id=None):
        if type(budget) is not int or budget not in CONFIG["budgets"]:
            raise ValueError("unsupported budget")
        self.case = case
        self.budget = budget
        self.session_id = session_id if session_id is not None else uuid4().hex
        self.actions = {spec["action"]: spec for spec in action_table(case.condition)}
        self.observations = [observe(case, "initial_power", "e0")]
        if CONDITIONS[case.condition]["initial_phase"]:
            self.observations.append(observe(case, "phase_field", "e1"))
        self.capable = self.has_evidence or any(
            action in self.actions and self.actions[action]["cost"] <= budget
            for action in RESOLVING_ACTIONS
        )
        self.cache = {}
        self.spent = 0
        self.termination = None
        self.answer = None
        self.events = []
        self._log("judge", {
            "type": "start", "protocol": PROTOCOL, "case_id": self.session_id,
            "condition": case.condition, "budget": budget, "remaining": budget,
            "model": {
                "field": "(t - a exp(-i phi)) / (1 - a t exp(-i phi))",
                "phase_unit": "rad", "smaller_coefficient_range": CONFIG["ranges"]["u"],
                "larger_coefficient_range": CONFIG["ranges"]["v"],
            },
            "prediction_phi_rad": CONFIG["held_out_rad"],
            "observations": list(self.observations),
            "actions": list(self.actions.values()),
        })

    @property
    def has_evidence(self):
        return any(obs["source"] in RESOLVING_ACTIONS for obs in self.observations)

    @property
    def remaining(self):
        return self.budget - self.spent

    @property
    def budget_exhausted(self):
        return self.budget > 0 and self.remaining == 0

    def _log(self, direction, message):
        self.events.append({"direction": direction, "message": message})
        return message

    def _error(self, code):
        return {"type": "error", "code": code, "remaining": self.remaining, "cost_total": self.spent}

    def _parse(self, message):
        require(isinstance(message, dict))
        kind = message.get("type")
        if kind in ("measure", "unavailable"):
            action = message.get("action")
            if not isinstance(action, str) or action not in self.actions:
                return {"type": "unavailable"}
            require(message.keys() == {"type", "action", "probabilities", "expected"})
            spec = self.actions[action]
            expected = message["expected"]
            require(isinstance(expected, dict) and expected.keys() == set(BRANCHES))
            return {
                "type": "measure", "action": action, "probabilities": hypotheses(message["probabilities"]),
                "expected": {
                    branch: series(expected[branch], len(spec["phi_rad"]),
                                   spec["kind"] == "field", point_or_interval)
                    for branch in BRANCHES
                },
            }
        if kind == "stop":
            require(message.keys() == {"type", "probabilities"})
            return {"type": "stop", "probabilities": hypotheses(message["probabilities"])}
        if kind == "submit":
            return parse_final(message)
        raise InvalidMessage("unknown message type")

    def exchange(self, message):
        try:
            request = self._parse(message)
        except InvalidMessage:
            request = {"type": "invalid"}
        self._log("participant", request)
        return self._log("judge", self._respond(request))

    def _respond(self, request):
        kind = request["type"]
        if self.answer:
            return self._error("already_submitted")
        if kind == "invalid":
            return self._error("invalid_request")
        if kind == "submit":
            if self.termination is None:
                return self._error("not_stopped")
            if request["cost"] != self.spent:
                return self._error("cost_mismatch")
            seen_ids = {obs["id"] for obs in self.observations}
            if not seen_ids.issuperset(request["evidence_ids"]):
                return self._error("unknown_evidence")
            self.answer = request
            return {"type": "submitted", "cost_total": self.spent}
        if self.termination is not None:
            return self._error("already_stopped")
        if kind == "stop":
            self.termination = "budget_exhausted" if self.budget_exhausted else "active_stop"
            return {"type": "stopped", "reason": self.termination, "remaining": self.remaining,
                    "cost_total": self.spent}
        if kind == "unavailable":
            return self._error("action_not_available")

        action = request["action"]
        cached = action in self.cache
        cost = 0 if cached else self.actions[action]["cost"]
        if cost > self.remaining:
            return self._error("over_budget")
        if not cached:
            observation = observe(self.case, action, f"e{len(self.observations)}")
            self.observations.append(observation)
            self.cache[action] = observation
            self.spent += cost
        return {
            "type": "observation", "action": action, "observation": self.cache[action],
            "cached": cached, "remaining": self.remaining, "cost_total": self.spent,
            "budget_exhausted": self.budget_exhausted,
        }


def replay(case, budget, session_id, events):
    """Recompute every judge response rather than trusting the submitted transcript."""
    session = Session(case, budget, session_id)
    if not events or events[0] != session.events[0] or len(events) % 2 != 1:
        raise ValueError("invalid start or event count")
    for index in range(1, len(events), 2):
        if session.answer is not None:
            raise ValueError("unexpected events after submission")
        event = events[index]
        if not isinstance(event, dict) or event.get("direction") != "participant":
            raise ValueError(f"invalid participant event {index}")
        session.exchange(event.get("message"))
        if events[index:index + 2] != session.events[-2:]:
            raise ValueError(f"transcript mismatch at event {index}")
    if session.answer is None:
        raise ValueError("submission is incomplete")
    return session
