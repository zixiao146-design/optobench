"""One public packet and one local terminal. D has one numerical round trip."""

import time
from .common import HIST, save, read, digest, require
from . import baselines, messages, ledger


def run(folder, obs, pack, arm, variant="", order=0, review=False, model=HIST["model"]):
    request = messages.request(
        obs, pack, arm, variant, bool(order % 2), model, order // 2
    )

    def single(label, body):
        wire = ledger.exchange(folder / label, body, review=review)
        result = messages.parse(wire, body, variant)
        result["request_hash"] = wire["request_sha256"]
        result["reply_hash"] = wire["raw_sha256"]
        result["calls"] = 1
        result["tools"] = 0
        result["tool_seconds"] = 0.0
        return result

    result = single("first", request)
    if arm != "Q-D":
        return {arm: result}
    provisional = {**result}
    action = result["action"]
    if result["decision"] is not None and action != "none":
        start = time.monotonic()
        try:
            output = baselines.tool(obs, pack, action)
            tool = dict(action=action, result=output, error=None)
        except (ValueError, RuntimeError, ArithmeticError) as e:
            tool = dict(action=action, result=None, error=str(e))
        path = folder / "tool.json"
        if path.exists():
            stored = read(path)
            seconds = stored.pop("seconds")
            require(digest(stored) == digest(tool), "tool result changed")
        elif review:
            raise ValueError("missing tool ledger")
        else:
            seconds = round(time.monotonic() - start, 7)
            save(path, {**tool, "seconds": seconds})
        if tool["error"]:
            result["decision"] = None
            result["error"] = "tool: " + tool["error"]
        else:
            result = single("final", messages.followup(request, result["raw"], tool))
            for k in ("prompt_tokens", "output_tokens", "seconds", "calls"):
                result[k] += provisional[k]
        result.update(action=action, tools=1, tool_seconds=seconds, tool_result=tool)
    return {"Q-D0": provisional, "Q-D": result}
