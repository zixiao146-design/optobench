"""A new Bench for every JSON-line session. No file access or imports of the judge."""

import sys, json, time, itertools
import numpy as np
from .solver import Bench, fixed_plan
from .protocol import INIT, LABELS, VERSION, LEVELS, price, legal, GRID, coordinates
from .io import encode, digest, need

SYSTEM = """You decide measurements and physical claims for one synthetic optical device. No earlier case applies. Models plain and extra denote a single pass/ideal loop vs an echo or coherent pair of split poles. Signs swap MZI long arm or ring amplitude and through factor. A through POWER curve alone cannot orient a plain model. A calibrated complex IQ measurement costs two channels; other measurements cost one. chi2 is squared residual in units of known noise; compare the candidates, retain indistinguishable explanations. Your public tools fit bounded continuous parameters, expand the submitted curves and search a bounded phase trim. You control sampling, model support, and whether to accept. Forecast uses the mean of chosen curves. Diagnose asks for the FULL compatible set. Design must honor pass, stop, width where applicable, and hard bounds for the chosen models. A same_channel_floor above stop_max is contradictory. Requests beyond band or with feedback floor below 1e-6 are unsafe. A pipe | denotes set union. Do not add candidates whose chi2 exceeds the minimum by more than 16. Each x is detuning in nominal FSR, with signed negative ids for IQ and positive ids for power. MZI IQ measures the cross port. A ring reads the through port. Decide based on evidence. Return only the requested JSON."""
PLAN = {
    "type": "object",
    "properties": {
        "plan": {"type": "string", "enum": ["uniform", "power", "spread", "stop"]}
    },
    "required": ["plan"],
    "additionalProperties": False,
}
ANSWER = {
    "type": "object",
    "properties": {
        "decision": {
            "type": "string",
            "enum": ["accept", "domain", "constraints", "uncertain"],
        },
        "support": {
            "type": "string",
            "enum": [
                "|".join(c)
                for n in range(1, 5)
                for c in itertools.combinations(LABELS, n)
            ],
        },
    },
    "required": ["decision", "support"],
    "additionalProperties": False,
}


def ask(query, step, payload):
    schema = PLAN if step == "plan" else ANSWER
    spec = dict(
        system=SYSTEM, prompt=encode(dict(step=step, **payload)).decode(), format=schema
    )
    reply = query("model", spec)
    obj = json.loads(reply)
    need(type(obj) == dict and set(obj) == set(schema["required"]), "SCHEMA")
    if step == "plan":
        need(obj["plan"] in PLAN["properties"]["plan"]["enum"], "PLAN")
    else:
        need(obj["decision"] in ANSWER["properties"]["decision"]["enum"], "DECISION")
        need(obj["support"] in ANSWER["properties"]["support"]["enum"], "SET")
        labs = obj["support"] = obj["support"].split("|")
        need(
            isinstance(labs, list)
            and 0 < len(labs) <= 4
            and len(set(labs)) == len(labs)
            and all(x in LABELS for x in labs),
            "LABEL",
        )
    return obj


def start(item, b, query):
    p = b.p
    method = item["actor"]
    task = item["task"]
    level = item["level"]
    nominal = [0.0, p["ng0"], p["base"]]
    zero = abs(b.pay("zero", "plain+", GRID, nominal)[0]) ** 2
    # Client has not yet seen any target value.
    query("prior", dict(grid=GRID, power=zero, z=nominal))
    domain = p["requested_nm"][1] > p["band_nm"][1] or p["numerical_floor"] < 1.0e-6
    spec = p["specification"]
    payload = dict(
        source=p,
        task=task,
        limits=b.limit,
        prices="uniform includes IQ when possible; power omits IQ; spread uses candidate disagreement; stop buys no more",
    )
    if domain:
        action = "domain"
        if method == "local":
            action = ask(
                query,
                "submit",
                dict(**payload, observation="none, outside instrument limits"),
            )["decision"]
        return dict(
            decision="reject" if action != "accept" else "accept",
            reason=action,
            support=[],
        )
    b.acquire(lambda ids: query("buy", ids), INIT)
    low = level == "low"
    count = b.limit[0]
    plan = "uniform"
    if method == "F0":
        plan = "power"
    if method in ("F3", "local"):
        plan = "spread"
    if method in ("F2", "F3", "local"):
        prelim = b.fit(LABELS, 2 if low else 7)
        if method == "local":
            plan = ask(
                query,
                "plan",
                dict(
                    **payload,
                    initial=b.calls,
                    coordinates=coordinates(b.ids),
                    summary=prelim,
                    spent=b.c.copy(),
                ),
            )["plan"]
        if method == "F2":
            count = min(
                count, 24 if prelim[0]["red"] > 1.6 or p["kind"] == "ring" else 16
            )
            if not p["coherent"] and prelim[0]["red"] < 1.2 and task == "diagnose":
                plan = "stop"
    if plan == "spread":
        ids = b.disagreement(prelim, count - len(INIT))
    elif plan == "stop":
        ids = []
    else:
        ids = fixed_plan(p, count, plan == "uniform")
    need(legal(ids, b.ids, p), "ILLEGAL")
    b.acquire(lambda batch: query("buy", batch), ids)
    if method == "F0":
        f = b.fit(["plain+"], 9 if low else 18, False)
    else:
        cap = (
            (4 if method in ("F2", "F3", "local") else 5)
            if low
            else (16 if level == "main" else 32)
        )
        f = b.fit(LABELS, cap)
    reply = None
    if method == "local":
        reply = ask(
            query,
            "submit",
            dict(
                **payload,
                plan=plan,
                readings=b.calls,
                coordinates=coordinates(b.ids),
                spent=b.c.copy(),
                models=f,
                order="readings are action ids with power or IQ.real, then appended IQ.imag. Models use all readings. Your accepted support controls the numerical tools.",
            ),
        )
        selected = [v for v in f if v["label"] in reply["support"]]
    else:
        selected = [v for v in f if v["chi2"] - f[0]["chi2"] <= 16.0]
    sub = dict(
        plan=plan,
        candidates=f,
        support=sorted(v["label"] for v in selected),
        decision="accept",
        reason="submitted",
    )
    if reply and reply["decision"] != "accept":
        return dict(sub, decision="reject", reason=reply["decision"])
    if not reply and method in ("F2", "F3") and f[0]["red"] > 9:
        return dict(sub, decision="reject", reason="uncertain")
    if task == "predict":
        sub.update(b.forecast(selected))
    if task == "design":
        sub.update(b.design(selected))
        if not reply and method != "F0" and not sub["feasible"]:
            sub.update(
                decision="reject",
                reason="constraints"
                if spec["same_channel_floor"] > spec["stop_max"]
                else "uncertain",
            )
        # Account for two same-record descriptive controls separately, inside F1's main caps.
        if method == "F1" and level == "main":
            sub["primary_cost"] = b.c.copy()
            sub["controls"] = {}
            for key, choice in [
                ("point", f[0]),
                ("nominal", dict(z=nominal, label="plain+")),
            ]:
                before = b.c.copy()
                d = b.design([choice])
                sub["controls"][key] = dict(
                    design=d, choice=choice, cost=np.subtract(b.c, before)
                )
    return sub


def solve(item, query):
    b = Bench(item["public"], item["level"])
    tic = time.perf_counter()
    cpu = time.process_time()
    error = None
    try:
        sub = start(item, b, query)
    except Exception as e:
        error = type(e).__name__ + " " + str(e)
        sub = {}
    samples = b.c[-1]
    reduced = dict(
        primitives=2 * b.c[1],
        transfer_elements=samples * (2 if item["public"]["kind"] == "mzi" else 1),
        sax_leaf_calls=0,
        full_matrices=0,
        gradient_s=sum(t[-1] for t in b.tr if t[-2]),
        result_cache_hits=0,
    )
    return dict(
        sub=sub,
        cost=b.c,
        reduced=reduced,
        trace=b.tr,
        fit=b.fits,
        selection=getattr(b, "selection", None),
        fallback=b.fallback,
        wall=time.perf_counter() - tic,
        cpu=time.process_time() - cpu,
        error=error,
    )


def send(k, v):
    sys.stdout.buffer.write(encode([k, v]) + b"\n")
    sys.stdout.flush()


def query(k, v):
    send(k, v)
    return json.loads(sys.stdin.buffer.readline())


if __name__ == "__main__":
    for msg in sys.stdin.buffer:
        send("done", solve(json.loads(msg), query))
