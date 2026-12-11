"""Verify an archived real-chip example and independently refit its published observations."""
import argparse
import hashlib
import json
import math

import numpy as np

from benchmarks.microring_v02.common import json_digest
from benchmarks.microring_v03.matrix import selection
from benchmarks.microring_v03.participant import Fitter
from evaluations.microring_evidence_controls.packet import ORIGINAL, packet, predictive_check
from evaluations.microring_evidence_controls.rules import decide, features
from evaluations.microring_evidence_controls.trial import quality
from evaluations.microring_qwen.adjudicate import answer_from_reply
from ..acquire import HERE


NAMES = ("coherent", "published", "engineered")
RESULTS = HERE / "results"
# Absolute tolerances only. Geometry, observations, table order and decisions are exact.
PREDICTION_ATOL = 1e-6
CV_ATOL = 5e-5  # candidate diagnostics publish out-of-fold chi2 and RMS to five decimals


def compare(expected, actual, path=()):
    """Allow floating-point drift only in named outputs of the numerical fits."""
    if type(expected) is type(actual):
        if isinstance(expected, dict) and expected.keys() == actual.keys():
            for key in expected:
                compare(expected[key], actual[key], (*path, key))
            return
        if isinstance(expected, list) and len(expected) == len(actual):
            for i, (left, right) in enumerate(zip(expected, actual)):
                compare(left, right, (*path, i))
            return
        if isinstance(expected, float):
            atol = 0.0
            if path and path[0] in ("power", "field", "phase", "alternatives"):
                atol = PREDICTION_ATOL
            elif len(path) == 4 and path[0] == "templates" and path[2] in ("amplitude", "phase"):
                atol = PREDICTION_ATOL
            elif len(path) == 4 and path[:2] == ("appendix", "rows") and path[3] in (4, 5):
                atol = CV_ATOL
            if math.isfinite(actual) and math.isclose(expected, actual, abs_tol=atol, rel_tol=0):
                return
        elif expected == actual:
            return
    location = "/".join(map(str, path))
    raise ValueError(f"regeneration differs at {location or 'root'}")


def check_request(archived, rebuilt):
    # Keep the system prompt, model, options, message roles and format exact.
    messages = [*rebuilt["messages"]]
    messages[1] = {**messages[1], "content": archived["messages"][1]["content"]}
    if {**rebuilt, "messages": messages} != archived:
        raise ValueError("request envelope differs")
    expected = json.loads(archived["messages"][1]["content"])
    actual = json.loads(rebuilt["messages"][1]["content"])
    if list(expected["templates"]) != list(actual["templates"]):
        raise ValueError("candidate display order differs")
    compare(expected, actual)
    return expected, actual


def replay(name, results=RESULTS):
    if name not in NAMES:
        raise ValueError("unknown public example")
    relative = f"examples/{name}.json"
    receipt = json.loads((results / "verification.json").read_bytes())
    raw = (results / relative).read_bytes()
    checksum = hashlib.sha256(raw).hexdigest()
    if checksum != receipt["verified_output_hashes"][relative]:
        raise ValueError(f"archived file digest differs: {relative}")
    example = json.loads(raw)
    group = example["group"]["arms"]
    start, paid = example["input"]["start"], example["input"]["paid"]
    fit = Fitter(start, selection()["rule"])
    fit.forecast.setdefault("phase_near", np.empty((4, 0)))
    cv = predictive_check(start, paid)
    order = tuple(reversed(ORIGINAL)) if example["reverse"] else ORIGINAL
    plan = HERE.parent / "microring_evidence_controls/results/design/plan.json"
    rule = json.loads(plan.read_bytes())["rule"]
    arms = {}
    for kind, rules in (("old", ("Rold", "Min")), ("extra", ("Rextra",))):
        qarm = "Q" + kind
        intent = example["wire"][qarm + ".intent.json"]
        saved = example["wire"][qarm + ".json"]
        request = intent["request"]
        request_hash = json_digest(request)
        if intent["sha256"] != request_hash or saved["sha256"] != request_hash:
            raise ValueError(f"archived request digest differs for {qarm}")

        rebuilt = packet(start, paid, fit, kind, order, cv)
        archived_view, view = check_request(request, rebuilt)
        archived_scores = features(archived_view, rule["exponent"], rule["cv_weight"])
        scores = features(view, rule["exponent"], rule["cv_weight"])
        model_decision, tokens, _ = quality(saved)
        decisions = {qarm: model_decision}
        for arm in rules:
            decisions[arm] = decide(scores, arm, rule)
            compare(decide(archived_scores, arm, rule), decisions[arm])
        for arm, decision in decisions.items():
            expected = group[arm]
            metadata = {"packet_sha256": request_hash, "error": None, "fit_failed": fit.failed,
                        "tokens": tokens if arm == qarm else None,
                        "seconds": saved["seconds"] if arm == qarm else None}
            compare({k: v for k, v in expected.items() if k != "answer"}, metadata)
            answer = answer_from_reply(fit, paid, 0, decision)
            compare(expected["answer"], answer)
            arms[arm] = [answer["verdict"], answer["model"]]
    if arms.keys() != group.keys():
        raise ValueError("set of terminal arms differs")
    return {"id": example["id"], "source": example["source"], "archive_sha256": checksum,
            "prediction_atol": PREDICTION_ATOL, "cv_atol": CV_ATOL, "arms": arms}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", choices=NAMES, required=True)
    print(json.dumps(replay(parser.parse_args().name), ensure_ascii=False, sort_keys=True))
