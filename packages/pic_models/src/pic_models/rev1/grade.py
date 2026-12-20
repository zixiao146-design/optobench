"""Only the host reads synthetic latent states. Never use them to profile alternatives."""

from ..r3.judge import score, validate_design
from ..r3.io import digest, need
from ..r3.protocol import LEVELS, price
from .certificate import assess
import numpy as np


def values(calls):
    real = []
    imag = []
    for op, arg, val in calls:
        if op == "buy":
            real.extend(val[: len(arg)])
            imag.extend(val[len(arg) :])
    return real + imag


def grade(row, p, h, res, ids, calls, cert=None):
    sub = res["sub"]
    task = row["task"]
    intent = sub.get("intent")
    answer = sub.get("protected")
    accepted = answer == "accept"
    support = sub.get("support", [])
    cost = res["cost"]
    within = all(
        0 <= v <= limit for v, limit in zip(cost, LEVELS[row["level"]], strict=True)
    )
    valid = (
        res["error"] is None and within and cost[0] == price(ids) and intent is not None
    )
    if task == "diagnose" and not h["blocked"]:
        ref = assess(p, ids, values(calls)) if cert is None else cert
        certain = ref["confirmed"]
        outer = ref["outer"]
        complete = ref["resolved"]
        correct = valid and (
            (accepted and support == certain and bool(certain))
            or (not outer and answer == "missing" and sub["choice"] == "missing")
        )
        result = dict(
            scope="applicable",
            valid=valid,
            budget=within,
            accepted=accepted,
            reference=ref,
            excluded=bool(set(certain) - set(support))
            if accepted or answer == "missing"
            else False,
            false_unique=accepted and len(support) == 1 and len(certain) > 1,
            insufficient=len(certain) > 1,
            inadequate=not outer,
            truth_audit_only=h["label"],
            truth_in_outer=h["label"] in outer,
            judge_samples=sum(
                (
                    v["work"]["boxes"]
                    + v["work"]["point_checks"]
                    + v["work"]["search_evals"]
                )
                * len(ids)
                for v in ref["refs"].values()
            ),
        )
        result.update(
            success=bool(correct) if complete else None,
            state="JUDGE_UNRESOLVED"
            if not complete
            else "INVALID"
            if not valid
            else "SUCCESS"
            if correct
            else "PHYSICAL_FAIL",
        )
    else:
        result = score(p, h, row, sub, ids, cost, valid)
        if result.get("reach") == "UNRESOLVED" and not accepted:
            result.update(success=None, state="JUDGE_UNRESOLVED")
        if task == "design" and not h["blocked"] and valid and intent == "accept":
            if "trim" in sub:
                truth = result.get("independent")
                if truth is None:
                    truth = validate_design(p, h, sub["trim"])
                    result["vetoed_control"] = truth
                    result["judge_samples"] += sum(
                        truth[k]["samples"] for k in ["coarse", "fine"]
                    )
                result["intent_false"] = not truth["passes"]
            else:
                result["intent_no_candidate"] = True
    result.update(
        intent=intent,
        protected=answer,
        veto=intent != answer,
        participant_uncertain=intent == "uncertain",
    )
    return result
