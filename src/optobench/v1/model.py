"""Stateless model adapters. Only the explicit run path can send a request."""

import os
import time
from urllib import request, error
from .common import strict, dumps, require
from .protocol import messages, contract

HOST = "http://127.0.0.1:11434"
OPTIONS = {"num_ctx": 4096, "num_predict": 128, "temperature": 0, "seed": 10317}
TIMEOUT = 90


def transport(url, body=None, token=None, timeout=TIMEOUT):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = request.Request(url, None if body is None else dumps(body).encode(), headers)
    # Do not route local requests through shell proxy settings or retry POSTs.
    op = request.build_opener(request.ProxyHandler({}), request.HTTPRedirectHandler())
    with op.open(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8")


def info(name):
    entry = next(
        (m for m in strict(transport(HOST + "/api/tags"))["models"] if m["name"] == name), None
    )
    require(entry is not None, "install the local Ollama tag (including :tag) first")
    show = strict(transport(HOST + "/api/show", {"model": name}))
    meta = show["model_info"]
    arch = meta.get("general.architecture")
    return dict(
        name=name,
        digest=entry["digest"],
        size=entry["size"],
        family=arch,
        params=meta.get("general.parameter_count"),
        quantization=entry["details"]["quantization_level"],
        context=meta.get(str(arch) + ".context_length", entry["details"].get("context_length")),
        capabilities=show.get("capabilities", []),
        license_tag=meta.get("general.license"),
        license_text=show.get("license", ""),
    )


def make_request(config, q, hist, last=False):
    opts = dict(OPTIONS)
    chat = messages(q, hist)
    schema = contract(q, q["budget"] - len(hist))
    if config["adapter"] == "openai":
        return dict(
            model=config["name"],
            messages=chat,
            temperature=opts["temperature"],
            max_tokens=opts["num_predict"],
            stream=False,
            response_format={"type": "json_object"},
        )
    body = dict(
        model=config["name"],
        messages=chat,
        format=schema,
        options=opts,
        stream=False,
        keep_alive=0 if last else "10m",
    )
    if config["thinking"]:
        body["think"] = False
    return body


def endpoint(config):
    if config["adapter"] == "openai":
        url = os.environ.get("OPTOBENCH_OPENAI_BASE", "")
        require(
            url.startswith(("https://", "http://localhost:", "http://127.0.0.1:")),
            "set OPTOBENCH_OPENAI_BASE incl /v1",
        )
        return url.rstrip("/") + "/chat/completions"
    return HOST + "/api/chat"


def post(config, req):
    url = endpoint(config)
    start = time.monotonic()
    try:
        raw = transport(
            url, req, os.getenv("OPTOBENCH_API_KEY") if config["adapter"] == "openai" else None
        )
        status = "received"
    except error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        status = "http_" + str(exc.code)
    except (OSError, ValueError) as exc:
        raw = type(exc).__name__
        status = "timeout" if isinstance(exc, TimeoutError) else "send_unknown"
    return dict(status=status, raw=raw, seconds=round(time.monotonic() - start, 6))


def answer(config, result):
    if result["status"] != "received":
        return "", 0, 0, result["status"]
    try:
        body = strict(result["raw"])
        if config["adapter"] == "openai":
            usage = body.get("usage", {})
            row = body["choices"][0]
            text = row["message"]["content"]
            a, b = usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
            done = row["finish_reason"] == "stop"
        else:
            text = body["message"]["content"]
            a, b = body.get("prompt_eval_count", 0), body.get("eval_count", 0)
            done = body["done"] and body.get("done_reason") == "stop"
        require(all(type(k) is int and k >= 0 for k in (a, b)), "token counts")
        if not done:
            return text, a, b, "truncated"
        if config["adapter"] == "ollama" and (
            a <= 0 or a + OPTIONS["num_predict"] >= OPTIONS["num_ctx"]
        ):
            return text, a, b, "context"
        return text, a, b, None
    except (TypeError, ValueError, KeyError, AttributeError, IndexError, RecursionError):
        return "", 0, 0, "malformed_response"
