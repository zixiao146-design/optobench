"""Standalone JSONL participant for MZI predictions, no OptoBench import."""

import cmath
import json
import sys


def predict(q):
    if q["device"] != "mzi" or q["task"] != "predict":
        raise ValueError("export MZI prediction tasks")
    u, v, phase = q["params"]
    values = []
    for x in q["x"]:
        b = v * cmath.exp(1j * (x + phase))
        z = (u - b) * 0.5
        if q["channel"] == "ports":
            values.extend([abs((u + b) / 2) ** 2, abs(z) ** 2])
        else:
            values.extend([z.real, z.imag])
    return {"op": "final", "values": values}


for line in sys.stdin:
    q = json.loads(line)
    print(json.dumps({"id": q["id"], "answer": json.dumps(predict(q))}))
