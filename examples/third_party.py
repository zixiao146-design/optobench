"""A standard-library participant for a development C/1 session."""

import cmath
import json
import math
import sys


def receive():
    return json.loads(sys.stdin.readline())


def send(message):
    print(json.dumps(message, allow_nan=False), flush=True)
    response = receive()
    if response["type"] == "error":
        raise ValueError(response["code"])
    return response


def transmission(a, t, phi):
    z = cmath.exp(-1j * phi)
    return (t - a * z) / (1 - a * t * z)


def fit_pair(observation, model):
    x = [4 * math.sin(phi / 2) ** 2 for phi in observation["phi_rad"]]
    y = [1 - value for value in observation["values"]]
    u, v = model["smaller_coefficient_range"], model["larger_coefficient_range"]
    low, high = u[0] * v[0], u[1] * v[1]
    best = (math.inf, 0.0, 0.0)
    for index in range(1001):
        product = low + (high - low) * index / 1000
        width = (1 - product) ** 2
        shape = [width / (width + product * position) for position in x]
        depth = sum(s * d for s, d in zip(shape, y)) / sum(s * s for s in shape)
        depth = min(1.0, max(0.0, depth))
        error = sum((d - depth * s) ** 2 for s, d in zip(shape, y))
        best = min(best, (error, product, depth))
    _, product, depth = best
    difference = (1 - product) * math.sqrt(1 - depth)
    total = math.sqrt(difference ** 2 + 4 * product)
    return (total - difference) / 2, (total + difference) / 2


def main():
    start = receive()
    if start["condition"] != "C" or start["budget"] < 1:
        raise ValueError("the demonstration expects condition C and at least one cost unit")
    coarse = start["observations"][0]
    lower, upper = fit_pair(coarse, start["model"])
    branches = {"under": (lower, upper), "over": (upper, lower)}
    action = next(action for action in start["actions"] if action["action"] == "loss_power")
    means = {
        key: abs(transmission(a * action["loss_factor"], t, 0)) ** 2
        for key, (a, t) in branches.items()
    }
    response = send({
        "type": "measure", "action": "loss_power", "probabilities": {"under": 0.5, "over": 0.5},
        "expected": {key: [mean] for key, mean in means.items()},
    })
    measured = response["observation"]["values"][0]
    sigma = action["noise"]["sigma_per_component"]
    distance = {key: ((measured - mean) / sigma) ** 2 for key, mean in means.items()}
    log_odds = 0.5 * (distance["over"] - distance["under"])
    probability = 1 / (1 + math.exp(-max(-700, min(700, log_odds))))
    verdict = min(distance, key=distance.get)
    send({"type": "stop", "probabilities": {"under": probability, "over": 1 - probability}})
    a, t = branches[verdict]
    prediction = [transmission(a, t, phi) for phi in start["prediction_phi_rad"]]
    send({
        "type": "submit", "verdict": verdict, "p_under": probability,
        "cost": response["cost_total"], "evidence_ids": [coarse["id"], response["observation"]["id"]],
        "prediction": {"field": [[value.real, value.imag] for value in prediction]},
    })


if __name__ == "__main__":
    main()
