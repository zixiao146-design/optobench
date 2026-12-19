"""Bounded actions, durable generations and independently reconstructed first trajectories."""

import time
from ..v1.common import require, digest, dumps, read, write
from . import solver
from .adapter import generate
from .flows import choose, requested
from .core import TIME, LIMITS, clock_limit, Expired, parse
from .judge import grade

MESSAGES = {
    "tool_name": "Unknown or unavailable operation.",
    "fields": "Unexpected key.",
    "axis": "Invalid channel or grid.",
    "port": "Invalid physical port.",
    "profile": "Profile unavailable.",
    "check_bounds": "Invalid parameter dimension or outside solver domain.",
    "empty_values": "This operation takes no values.",
    "format": "One JSON object with an op string required.",
    "final_shape": "Submit only op and numeric values of requested length.",
    "final_binary": "Mask must contain only 0 and 1.",
    "limit": "Calculation limit reached.",
    "tool_timeout": "Solver timed out.",
    "tool_error": "Numerical failure.",
}


def act(q, raw, cost, remaining, stored=None, backend=solver.compute):
    stats = dict(tool_seconds=0.0, config=None, work=None)
    try:
        msg = parse(raw, q)
        if msg["op"] == "final":
            return msg["values"], None, stats
        if not remaining:
            return None, {"error": "final_only"}, stats
        cfg = solver.configure(q, msg)
        stats["config"] = cfg
        n = solver.counts(q, msg["op"], cfg)
        require(all(cost[k] + v <= LIMITS[k] for k, v in n.items()), "limit")
        stats["work"] = n
        start = time.monotonic()
        try:
            if stored and stored.get("response", {}).get("error") == "tool_timeout":
                raise Expired
            with clock_limit(TIME["tool"]):
                value = backend(q, msg, cfg)
        except Expired:
            raise ValueError("tool_timeout")
        except (ArithmeticError, ValueError):
            raise ValueError("tool_error")
        finally:
            stats["tool_seconds"] = (
                stored["tool_seconds"] if stored else round(time.monotonic() - start, 8)
            )
        return None, value, stats
    except ValueError as exc:
        code = str(exc)
        return None, dict(error=code, message=MESSAGES[code]), stats


def session(
    q,
    ident,
    cfg,
    *,
    db=None,
    phase="official",
    exchange=None,
    sender=None,
    stored=None,
    last=False,
    save=None,
):
    kind = cfg["kind"]
    trajectory = []
    history = []
    cost = dict(
        calls=0,
        actions=0,
        legal=0,
        errors=0,
        evaluations=0,
        analytic=0,
        iterations=0,
        actual_evaluations=0,
        prompt=0,
        output=0,
        seconds=0.0,
        tool_seconds=0.0,
    )
    final = None
    failure = None
    for i in range(q["actions"] + 1):
        left = round(TIME["session"] - cost["seconds"] - cost["tool_seconds"], 8)
        if left <= 0:
            failure = "session_timeout"
            break
        meta = {}
        if kind == "ollama":
            raw, meta, failure = generate(
                db, phase, f"{ident}/{i}", q, cfg, history, left, last, sender
            )
            cost["calls"] += 1
            for k in ("prompt", "output", "seconds"):
                cost[k] += meta[k]
        elif kind in ("B0", "B1"):
            raw = dumps(choose(q, history, kind))
        else:
            raw = exchange(q, history, left)
            if raw is None:
                failure = "missing"
                raw = ""
        step = dict(text=raw, **meta)
        trajectory.append(step)
        if failure:
            break
        recorded = stored["steps"][i] if stored else None
        if save is not None:
            p = save / f"turn-{i}.json"
            if p.exists():
                recorded = read(p)
        remaining = q["actions"] - i
        final, feedback, stats = act(q, raw, cost, remaining, recorded)
        step.update(stats)
        if final is not None:
            break
        step["response"] = feedback
        if not remaining:
            failure = "invalid_final" if feedback.get("error") != "final_only" else "budget"
            break
        cost["actions"] += 1
        if stats["work"]:
            for k, v in stats["work"].items():
                cost[k] += v
            cost["tool_seconds"] += stats["tool_seconds"]
            if "error" not in feedback:
                cost["actual_evaluations"] += stats["work"]["evaluations"]
        if "error" in feedback:
            cost["errors"] += 1
        else:
            cost["legal"] += 1
        if save is not None:
            if recorded:
                require(recorded == step, "changed tool result")
            else:
                write(p, step, once=True)
        history.append((raw, dict(result=feedback, remaining=remaining - 1)))
    cost["seconds"] = round(cost["seconds"], 6)
    cost["tool_seconds"] = round(cost["tool_seconds"], 8)
    return dict(
        input=digest(q),
        config=digest(cfg),
        steps=trajectory,
        final=final,
        failure=failure,
        cost=cost,
    )


def score(q, key, record):
    r = grade(q, key, record["final"])
    if record["failure"]:
        r["reason"] = record["failure"]
    wanted = requested(q)
    proposals = []
    config_error = execution_error = 0
    for step in record["steps"]:
        feedback = step.get("response", {})
        error = feedback.get("error")
        if error in ("tool_error", "tool_timeout"):
            execution_error = 1
        if error in (
            "fields",
            "axis",
            "port",
            "profile",
            "check_bounds",
            "empty_values",
            "tool_name",
        ):
            config_error = 1
        if step.get("config") is not None and step["config"] != wanted:
            config_error = 1
        if step.get("config") != wanted or error:
            continue
        if "compatible_indices" in feedback:
            proposals.append([int(i in feedback["compatible_indices"]) for i in (1, 2, 3)])
        elif "response" in feedback:
            proposals.append(feedback["response"])
        elif feedback.get("meets_config"):
            proposals.append(feedback["parameters"])
    # A valid answer fails despite an observed correct proposal. Overlap is intentional.
    offered = int(any(grade(q, key, v)["success"] for v in proposals))
    return dict(
        **r,
        **record["cost"],
        config_error=config_error,
        execution_error=execution_error,
        offered=offered,
        interpretation=int(offered and r["valid"] and not r["success"]),
        physical=int(r["valid"] and not r["success"]),
    )
