"""One prompt contract. The host validates the saved text independently."""

from .common import dumps, strict, require

DEFINITIONS = {
    "ring": "x is round-trip detuning (rad). p=[a,t] are loop retention and through self coupling (real fields). H(x)=(t-a exp(-i x))/(1-a*t exp(-i x)). power=|H|^2. complex=[Re H,Im H] calibrated.",
    "mzi": "x and delta are radians. p=[u,v,delta]. u,v are arm field transmissions. E0=(u+v exp(i*(x+delta)))/2, E1=(u-v exp(i*(x+delta)))/2. power=|E0|^2. ports=[|E0|^2,|E1|^2]. complex=[Re E1,Im E1] calibrated.",
}
GOALS = {
    "predict": "Predict the given channel at x with params. Flatten in x order, then channel order. Component RMSE <= tolerance.",
    "diagnose": "For each [mode,p] candidate in displayed order submit 1 iff EVERY predicted component at x lies within bound of readings, else 0. Keep all compatible explanations. No prior. Flatten x then channel.",
    "design": "Return one parameter vector p inside inclusive bounds in the stated order. Match target at x and the same underlying response at hidden points. Component RMSE <= tolerance on each grid. Any passing design works.",
}
TOOLS = {
    "solve": "solve with [] computes forward channels at x",
    "fit": "fit with [] gives ordered max absolute errors divided by bound for candidates, or an analytic parameter estimate for design",
    "check": "check with parameters returns visible design performance",
}
INSTR = "Passive photonics. Answer with just a JSON object with keys op and values. For final set op to final, values to a flat list with exactly the specified number of entries (length), numbers only. No text."


def instructions(q):
    info = DEFINITIONS[q["device"]]
    if q["variant"] == "mechanism":
        info += " single uses H. split [a,t,g] uses (H(x-g)+H(x+g))/2. neighbor [a,t,a2,t2,d] uses H(a,t,x)*H(a2,t2,x-d). Take squared magnitude."
    desc = INSTR + " " + info + " " + GOALS[q["task"]]
    if q["budget"]:
        desc += (
            " Optional operations: "
            + ". ".join(TOOLS[k] for k in q["allowed_tools"])
            + ". For solve or fit always send exactly two keys, op and values, with an EMPTY array [] as values. Never put readings or guesses there. Use a tool if helpful. After the tool, submit final when ready."
        )
    return desc


def contract(q, remaining):
    options = []
    for op in ["final"] + (q["allowed_tools"] if remaining else []):
        n = q["length"] if op in ("final", "check") else 0
        values = (
            {"type": "array", "items": {"type": "number"}, "minItems": n, "maxItems": n}
            if n
            else {"const": []}
        )
        options.append(
            {
                "type": "object",
                "properties": {"op": {"type": "string", "enum": [op]}, "values": values},
                "required": ["op", "values"],
                "additionalProperties": False,
            }
        )
    return {"oneOf": options} if len(options) > 1 else options[0]


def messages(q, history):
    # The engine never receives the group ID, schedule, split, or any binding.
    public = {k: v for k, v in q.items() if k != "id"}
    chat = [{"role": "system", "content": instructions(q)}, {"role": "user", "content": dumps(public)}]
    for i, (text, value) in enumerate(history):
        chat.extend(
            [
                {"role": "assistant", "content": text},
                {"role": "user", "content": dumps({"result": value, "remaining": q["budget"] - i - 1})},
            ]
        )
    return chat


def decode(content):
    require(isinstance(content, str) and len(content) <= 4096, "answer size")
    msg = strict(content)
    require(
        isinstance(msg, dict)
        and set(msg) == {"op", "values"}
        and isinstance(msg["op"], str)
        and isinstance(msg["values"], list),
        "shape",
    )
    return msg
