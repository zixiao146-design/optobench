"""Reference participants. This module reads and writes only the public protocol."""

import argparse
import hashlib
import json
import math
import random
import sys
from statistics import NormalDist

from .config import BRANCHES, CONFIG, RESOLVING_ACTIONS
from .fitting import (
    fit_power, log_likelihood, posterior, predict_reading, resolving_distribution, sigmoid,
)

METHODS = ("initial", "random", "expert", "eig", "forced_point")
METHOD_LABELS = {
    "initial": "初始双分支",
    "random": "随机选测",
    "expert": "固定专家",
    "eig": "单位成本信息增益",
    "forced_point": "固定观测下强制点判",
}


def entropy(probability):
    if not 0 < probability < 1:
        return 0.0
    return -probability * math.log2(probability) - (1 - probability) * math.log2(1 - probability)


def expected_gain(p, fit, action):
    prior_entropy = entropy(p)
    if action["action"] not in RESOLVING_ACTIONS or prior_entropy == 0:
        return 0.0
    under, over = (resolving_distribution(fit, action, branch) for branch in BRANCHES)
    count = CONFIG["eig_quadrature_points"]
    prior_odds = math.log(p) - math.log1p(-p)
    posterior_entropy = 0.0
    normal = NormalDist()
    for weight, (mean, sigma) in zip((p, 1 - p), (under, over), strict=True):
        for index in range(count):
            sample = mean + sigma * normal.inv_cdf((index + 0.5) / count)
            odds = prior_odds + log_likelihood(sample, under) - log_likelihood(sample, over)
            posterior_entropy += weight * entropy(sigmoid(odds)) / count
    return max(0.0, prior_entropy - posterior_entropy)


def choose(method, start, observations, remaining, fit, p):
    seen = {obs["source"] for obs in observations}
    affordable = [
        spec for spec in start["actions"]
        if spec["cost"] <= remaining and spec["action"] not in seen
    ]
    if method == "initial" or not affordable:
        return None
    if method == "random":
        # The visible coarse trace gives repeatable random draws and shares them within power twins.
        material = [start["condition"], start["budget"], observations[0]["values"], len(observations)]
        digest = hashlib.sha256(json.dumps(material, separators=(",", ":")).encode()).digest()
        return random.Random(digest).choice([None, *affordable])
    if method == "eig":
        ranked = [(expected_gain(p, fit, spec) / spec["cost"], spec) for spec in affordable]
        gain, spec = max(ranked, key=lambda item: item[0])
        return spec if gain > CONFIG["eig_min_bits_per_cost"] else None
    if seen.intersection(RESOLVING_ACTIONS):
        return None
    return min(
        (spec for spec in affordable if spec["action"] in RESOLVING_ACTIONS),
        key=lambda spec: spec["cost"], default=None,
    )


def send(message):
    print(json.dumps(message, allow_nan=False, separators=(",", ":")), flush=True)
    line = sys.stdin.readline()
    if not line:
        raise ValueError("judge closed the exchange")
    response = json.loads(line)
    if response["type"] == "error":
        raise ValueError(response["code"])
    return response


def parameters(fit, branch):
    a, t = fit.parameters(branch)
    return {"branch": branch, "a": a, "t": t}


def participate(method, start):
    observations = start["observations"]
    remaining, cost = start["budget"], 0
    fit = fit_power(observations, start["model"])
    while True:
        p = posterior(fit, observations)
        probs = {"under": p, "over": 1 - p}
        action = choose(method, start, observations, remaining, fit, p)
        if action is None:
            send({"type": "stop", "probabilities": probs})
            break
        response = send({
            "type": "measure", "action": action["action"], "probabilities": probs,
            "expected": {branch: predict_reading(fit, action, branch) for branch in BRANCHES},
        })
        obs = response["observation"]
        observations.append(obs)
        remaining, cost = response["remaining"], response["cost_total"]
        if obs["kind"] == "power" and obs["state"] == "original":
            fit = fit_power(observations, start["model"])

    threshold = CONFIG["decision_probability"]
    if method == "forced_point":
        p = float(p >= 0.5)
    verdict = "under" if p >= threshold else "over" if p <= 1 - threshold else "undetermined"
    final = {"type": "submit", "verdict": verdict, "p_under": p, "cost": cost,
             "evidence_ids": [obs["id"] for obs in observations]}
    if verdict == "undetermined":
        final["candidates"] = {branch: parameters(fit, branch) for branch in BRANCHES}
    else:
        final["prediction"] = parameters(fit, verdict)
    send(final)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", choices=METHODS)
    args = parser.parse_args()
    participate(args.method, json.loads(sys.stdin.readline()))


if __name__ == "__main__":
    main()
