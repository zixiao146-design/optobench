"""Shared protocol definitions and frozen configuration."""

import json
from pathlib import Path

CONFIG = json.loads(Path(__file__).with_name("config.json").read_text(encoding="utf-8"))
PROTOCOL = CONFIG["protocol"]
CONDITIONS = CONFIG["conditions"]
BRANCHES = ("under", "over")
RESOLVING_ACTIONS = ("phase_field", "loss_power")


def grid(name):
    spec = CONFIG[name]
    count = spec["half_count"]
    return [round(index * spec["step_rad"], 10) for index in range(-count, count + 1)]


def observation_spec(action):
    phi = {
        "initial_power": grid("initial_grid"),
        "repeat_power": grid("initial_grid"),
        "fine_power": grid("fine_grid"),
        "phase_field": [0.0],
        "loss_power": [0.0],
    }[action]
    field = action == "phase_field"
    spec = {
        "kind": "field" if field else "power",
        "phi_rad": phi,
        "unit": "normalized_field" if field else "normalized_power",
        "calibration": "shared_phase_reference" if field else "normalized_through_power",
        "state": "attenuated" if action == "loss_power" else "original",
        "noise": {
            "distribution": "gaussian",
            "mean": 0.0,
            "sigma_per_component": CONFIG["field_component_sigma" if field else "power_sigma"],
        },
    }
    if action == "loss_power":
        spec["loss_factor"] = CONFIG["loss_factor"]
    return spec


def action_table(condition):
    return [
        {"action": action, "cost": CONFIG["action_costs"][action], **observation_spec(action)}
        for action in CONDITIONS[condition]["actions"]
    ]
