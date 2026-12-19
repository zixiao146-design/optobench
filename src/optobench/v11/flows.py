"""Fair participants. This module receives the public offer and prior solver output only."""


def requested(q):
    if q["task"] == "diagnose":
        return {}
    if q["task"] == "predict":
        return q["required"]
    return dict(port=q["port"], profile="process" if "secondary" in q else "nominal")


def choose(q, history, method):
    if not history:
        op = q["allowed"][0]
        return dict(op=op, **(requested(q) if method == "B1" else {}))
    result = history[-1][1]["result"]
    if "error" in result:
        return dict(op="final", values=[0] * q["length"])
    if q["task"] == "diagnose":
        idx = result["compatible_indices"]
        if method == "B0":
            idx = idx[:1]
        values = [int(i + 1 in idx) for i in range(3)]
    else:
        values = result["response" if q["task"] == "predict" else "parameters"]
    return dict(op="final", values=values)
