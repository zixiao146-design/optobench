"""Public three-stage client. Tools have no access to the synthetic reference."""

import sys, json, time
import numpy as np
from ..r3.solver import Bench, fixed_plan
from ..r3.io import encode, digest, need
from ..r3.protocol import INIT, LABELS, GRID, legal
from .public import (
    context,
    outside,
    fit_view,
    decision_view,
    request,
    parse,
    select,
    rule,
    protect,
)


def start(item, b, query):
    p = b.p
    method = item["actor"]
    task = item["task"]
    level = item["level"]
    info = context(p, task, level)

    def phase(step, packet, default):
        b.views.append(dict(stage=step, packet=packet, sha=digest(packet)))
        resp = (
            parse(step, query("model", request(step, packet)))
            if method == "local"
            else default
        )
        b.views[-1]["reply"] = resp
        return resp

    def finish(sub):
        view = decision_view(info, sub, b.c.copy())
        intent = phase("final", view, rule(view))
        outcome = protect(view, intent)
        return dict(
            sub,
            intent=intent,
            protected=outcome,
            decision="accept" if outcome == "accept" else "reject",
            reason=outcome,
            inspection=digest(view),
        )

    nominal = [0.0, p["ng0"], p["base"]]
    if outside(p):
        query("prior", dict(rejected=True))
        return finish(dict(choice="domain", support=[]))
    zero = abs(b.pay("zero", "plain+", GRID, nominal)[0]) ** 2
    query("prior", dict(grid=GRID, power=zero, z=nominal))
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
        packet = fit_view(info, "plan", b.calls.copy(), b.ids, prelim, b.c.copy(), None)
        if method == "F2":
            count = min(
                count, 24 if prelim[0]["red"] > 1.6 or p["kind"] == "ring" else 16
            )
            if not p["coherent"] and prelim[0]["red"] < 1.2 and task == "diagnose":
                plan = "stop"
    else:
        packet = fit_view(info, "plan", b.calls.copy(), b.ids, [], b.c.copy(), None)
    plan = phase("plan", packet, plan)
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

    packet = fit_view(info, "choose", b.calls.copy(), b.ids, f, b.c.copy(), plan)
    choice = phase("choose", packet, select(f, task, b.c[0]))
    selected = [v for v in f if v["label"] in choice.split("|")]
    sub = dict(
        choice=choice,
        support=sorted(v["label"] for v in selected),
        plan=plan,
        candidates=f,
    )
    if selected and task == "predict":
        sub.update(b.forecast(selected))
    if selected and task == "design":
        sub.update(b.design(selected))
    return finish(sub)


def solve(item, query):
    b = Bench(item["public"], item["level"])
    b.views = []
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
        views=b.views,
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
