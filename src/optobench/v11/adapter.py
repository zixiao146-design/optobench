"""One local Ollama contract. All generation goes through the campaign journal."""

import time
import urllib.error
import urllib.request
import http.client
import json
from ..v1.common import strict, dumps, digest, require
from ..v1.model import info, HOST, transport
from .core import TIME, DEFAULT, Expired, clock_limit

MODELS = {"qwen": "qwen4:35b-a3b-q4_K_M", "gemma": "gemma3:4b", "llama": "llama3.2:3b"}
OPTIONS = dict(num_ctx=4096, num_predict=256, temperature=0, seed=110317)


def inventory(name):
    meta = info(name)
    license = meta.pop("license_text")
    return dict(
        meta,
        license_hash=digest(license),
        license_header=license.strip().replace("\n", " ")[:90],
        backend=strict(transport(HOST + "/api/version"))["version"],
        options=OPTIONS,
        think=False if "thinking" in meta["capabilities"] else None,
        format="JSON Schema oneOf, locally revalidated",
    )


def instructions(q):
    ring = q["device"] == "ring"
    text = (
        "Passive integrated photonics. Angles in radians. Power and field normalized to input. "
        "Return ONLY one JSON object. Final answer: op=final, values a flat numeric array with exactly the specified number (length) of components. "
    )
    text += (
        "Ring p=[a,t]. H=(t-a exp(-ix))/(1-at exp(-ix)), port 0. "
        if ring
        else "MZI p=[u,v,delta]. z=v exp(i(x+delta)). E0=(u+z)/2, E1=(u-z)/2. "
    )
    text += "power is squared magnitude. field means real then imaginary, per x in order. "
    if q["variant"] == "mechanism":
        text += "single=H. split [a,t,g] averages fields at x+g and x-g. neighbor [a,t,a2,t2,d] multiplies H by H2(x-d). "
    if q["task"] == "predict":
        text += "Given params, predict the optical RESPONSE at grids[required.grid] for the required channel and port. "
        help = "forward: computes the response array from params. Specify op=forward with channel, port and grid."
    elif q["task"] == "diagnose":
        text += "For each candidate in displayed order return 1 iff ALL components agree with readings within bound, else 0. Keep every compatible candidate. "
        help = "test: no other keys. Tests all candidates using current measurements. compatible_indices starts at 1. Convert indices to a 3-number binary mask."
    else:
        text += "Return parameters p inside bounds matching power target at x on port and any secondary calibrated field target, also over hidden points in region. "
        help = (
            "design: set power port and profile. nominal solves only power with broad bounds. process also enforces given bounds and secondary field when supplied. Returns parameters. "
            "check: same configuration plus values=p to verify visible performance. meets_config only covers selected settings."
        )
    if q["actions"]:
        text += (
            "You may call the high-level solver before submitting. One JSON operation per turn. "
            + help
            + " Set op to the operation name. At most four actions including errors. After each result decide whether to submit final. "
        )
    return text


def schema(q, remaining):
    def array(n):
        return dict(type="array", items=dict(type="number"), minItems=n, maxItems=n)

    def shape(name):
        props = dict(op=dict(type="string", enum=[name]))
        if name in ("final", "check"):
            props["values"] = array(q["length"])
        for key in DEFAULT.get(name, {}):
            if key == "port":
                props[key] = dict(type="integer", enum=[0, 1])
            else:
                props[key] = dict(
                    type="string",
                    enum={
                        "channel": ["power", "field"],
                        "grid": ["base", "offset"],
                        "profile": ["nominal", "process"],
                    }[key],
                )
        return dict(
            type="object", properties=props, required=list(props), additionalProperties=False
        )

    opts = [shape("final")] + [shape(n) for n in q["allowed"] if remaining]
    return opts[0] if len(opts) == 1 else dict(oneOf=opts)


def wire(q, cfg, history, last=False):
    public = {k: v for k, v in q.items() if k != "id"}
    messages = [
        dict(role="system", content=instructions(q)),
        dict(role="user", content=dumps(public)),
    ]
    for raw, feedback in history:
        messages.extend(
            [dict(role="assistant", content=raw), dict(role="user", content=dumps(feedback))]
        )
    payload = dict(
        model=cfg["name"],
        messages=messages,
        options=OPTIONS,
        stream=False,
        format=schema(q, q["actions"] - len(history)),
        keep_alive=0 if last else "10m",
    )
    if cfg["think"] is not None:
        payload["think"] = cfg["think"]
    return payload


def _post(envelope):
    start = time.monotonic()
    cap = envelope["limit"]
    try:
        with clock_limit(cap):
            # Keep op first in every alternative. The database binds these exact bytes.
            req = urllib.request.Request(
                HOST + "/api/chat", envelope["http"].encode(), {"Content-Type": "application/json"}
            )
            op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with op.open(req, timeout=cap) as res:
                raw = res.read().decode("utf-8")
        status = "received"
    except urllib.error.HTTPError as e:
        raw = str(e.reason)
        status = f"http_{e.code}"
    except (Expired, TimeoutError):
        raw = ""
        status = "timeout"
    except (ValueError, OSError, http.client.HTTPException) as e:
        raw = type(e).__name__
        status = "send_unknown"
    return dict(raw=raw, status=status, seconds=round(time.monotonic() - start, 6))


def generate(db, phase, key, q, cfg, history, remaining, last=False, sender=None):
    payload = wire(q, cfg, history, last)
    req = dict(
        http=json.dumps(payload, allow_nan=False, ensure_ascii=False, separators=(",", ":")),
        config=digest(cfg),
        input=digest(q),
        limit=min(remaining, TIME["request"]),
    )
    result, h, rh = db.exchange(phase, key, req, sender or _post)
    meta = dict(request=h, reply=rh, seconds=result["seconds"], prompt=0, output=0)
    if result["status"] != "received":
        return "", meta, result["status"]
    try:
        body = strict(result["raw"])
        text = body["message"]["content"]
        a, b = body["prompt_eval_count"], body["eval_count"]
        require(
            type(text) is str and type(a) is int and type(b) is int and a > 0 and b >= 0,
            "transport",
        )
        meta.update(prompt=a, output=b)
        if not body["done"] or body["done_reason"] != "stop":
            return text, meta, "truncated"
        if a + OPTIONS["num_predict"] >= OPTIONS["num_ctx"]:
            return text, meta, "context"
        return text, meta, None
    except (ValueError, KeyError, TypeError, IndexError, RecursionError):
        return "", meta, "malformed"
