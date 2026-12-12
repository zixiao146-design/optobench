"""Local participant interface. Inputs are restricted to observed values and public fits."""

from copy import deepcopy
import json
import math
from .common import HIST, KINDS, compact, require
from evaluations.microring_qwen.messages import SCHEMA, TEXT

PROPERTIES = {
    "shape": {"type": "boolean"},
    "adequate": {"type": "string", "enum": ["yes", "no", "unknown"]},
    "mechanisms": {
        "type": "array",
        "items": {"type": "string", "enum": list(KINDS)},
        "maxItems": 3,
    },
    "branch": {"type": "string", "enum": ["under", "over", "both", "na"]},
    "p": {"type": "number", "minimum": 0, "maximum": 1},
    "width": {"type": "number"},
    "center": {"type": "number"},
}
TOOLS = ("fit", "residual", "compare")
SYSTEM = (
    "Assess this anonymous passive microring using the measurements in this request only. "
    "Return shape (two distinct minima with a recovered peak, ignoring noise), adequate (does a single resonance suffice?), "
    "and mechanisms (all supported explanations among single, split from backscattering, neighbor resonance; [] if inconclusive). "
    "A pair of dips alone need not determine the cause. "
    "Report the coupling branch of the primary resonance under the single-mode hypothesis (under a<t, over a>t, both when unresolved, na when inapplicable), "
    "p=P(under) with 0.5 for no evidence, and estimates of width w=-ln(at) and resonance center. "
    "Use the displayed axis units and origin for estimates, zero if unable. Field and reference are [real,imag] at the bare resonance lock. "
    "Phase known is calibrated, unknown has an unknown common rotation, shared includes a simultaneous unit reference, none has no field. "
    "Power is normalized, sigma is read noise, lsb is quantization step, resolution is FWHM. "
    "Only use actual evidence. Return the requested JSON."
)
FORMULA = (
    "Let x be phase detuning from center in radians. For a passive single bus, no reflection, real a,t in (0,1), "
    "H(x)=(t-a exp(-ix))/(1-at exp(-ix)), P=|H|^2. Swapping a,t leaves P unchanged and flips H(0). "
    "With backscatter use (H(x-g)+H(x+g))/2. For two bare modes sharing one bus use H=(1-S)/(1+S), "
    "S=sum_j e_j/(i_j+i(x-d_j)), with external and internal decay e_j,i_j>0. "
    "An unknown phase rotates H(0) by exp(ib), same-frame R=exp(ib) cancels it. "
    "Compare measured powers after instrumental convolution and a linear envelope; allow for quantization."
)
TOOL = (
    "State your provisional answer and request exactly ONE operation. fit returns fitted parameters; residual returns local residual checks; "
    "compare compares complexity-corrected candidate fits. Tools use only the displayed data."
)
FINAL = "Use the returned computation to give your final assessment in the same units. No further tools."
PARAPHRASE = (
    "Study this isolated anonymous microring observation. Which single, split (backscatter) or neighbor resonance hypotheses remain possible? "
    "List all of them in mechanisms, or [] for inconclusive. Distinguish that inference from shape (two resolved troughs with a rise above noise) "
    "and adequate (does one resonance explain the observations?). A double dip does not by itself identify a mechanism. "
    "Under a single resonance, supply branch (under for a<t, over for a>t, both if ambiguous, na if inapplicable), "
    "p as probability of under, 0.5 without supporting evidence, plus center and width w=-ln(at) in the displayed coordinate and units, zero if unable. "
    "Normalized power uses read noise sigma, quantization step lsb, and FWHM resolution. Field/reference are complex [real,imag] at bare resonance lock. "
    "Phase known is calibrated, unknown has unknown rotation, shared includes a simultaneous unit reference, none means no field. "
    "Answer in JSON using these measurements alone."
)
LEGACY = TEXT["system"] + " " + TEXT["extra"]


def schema(tool):
    properties = deepcopy(PROPERTIES)
    if tool:
        properties["tool"] = {"type": "string", "enum": list(TOOLS)}
    return dict(
        type="object",
        properties=properties,
        required=list(properties),
        additionalProperties=False,
    )


def coordinates(variant):
    return (1000.0 if variant == "unit" else 1.0, 0.4 if variant == "shift" else 0.0)


def basic(obs, variant):
    scale, offset = coordinates(variant)
    raw = dict(obs)
    raw["x"] = [round((x + offset) * scale, 10) for x in obs["x"]]
    raw["resolution"] *= scale
    raw["unit"] = "mrad" if scale == 1000 else "rad"
    raw["axis_zero"] = offset * scale
    if variant == "reverse":
        raw["x"].reverse()
        raw["y"] = raw["y"][::-1]
    if len(raw["x"]) == 1025:
        raw["grid"] = [raw["x"][0], raw["x"][1] - raw["x"][0], len(raw.pop("x"))]
        raw["axis_encoding"] = "grid = first, step, count"
    return raw


def supplement(pack, variant, reverse, rotation=0):
    scale, offset = coordinates(variant)
    d = deepcopy(pack["evidence"])
    for row in d.values():
        if row.get("center") is not None:
            row["center"] = round((row["center"] + offset) * scale, 10)
        if row.get("width") is not None:
            row["width"] = round(row["width"] * scale, 10)
        if row.get("positions"):
            row["positions"] = [
                round((x + offset) * scale, 10) for x in row["positions"]
            ]
    keys = KINDS[rotation:] + KINDS[:rotation]
    return {k: d[k] for k in (keys[::-1] if reverse else keys)}


def echo(raw, size):
    seq = compact([raw["y"], raw.get("x", raw.get("grid"))])
    prefix = '{"repeated readings and coordinates (same units)":"'
    n = size - len(prefix) - 2
    require(n >= 0, "short control")
    body = (seq * ((n // len(seq)) + 1))[:n].rsplit(",", 1)[0]
    return prefix + body.ljust(n) + '"}'


def request(obs, pack, arm, variant="", reverse=False, model=HIST["model"], rotation=0):
    reverse = bool(reverse) ^ (variant == "swap")
    raw = basic(obs, variant)
    options = dict(HIST["options"])
    system = PARAPHRASE if variant == "wording" else SYSTEM
    form = schema(arm == "Q-D")
    if arm == "Qold":
        system = LEGACY
        form = deepcopy(SCHEMA)
        table = deepcopy(pack["legacy"])
        table["rows"].sort(key=lambda r: (r[0] == "under") ^ reverse)
        # Power alone is the scope of this historical reader and of B2.
        content = compact(
            dict(
                start=dict(
                    initial=dict(channel="power", x=raw["x"], values=raw["y"]),
                    instrument=dict(
                        power_sigma=math.hypot(
                            obs["sigma"], obs["lsb"] / math.sqrt(12)
                        ),
                        read_sigma=obs["sigma"],
                        power_floor=0,
                        lsb=obs["lsb"],
                        resolution=obs["resolution"],
                        response=obs["response"],
                        phase_coherent=False,
                        reference_link="unavailable",
                    ),
                    budget=0,
                ),
                paid={},
                templates={},
                remaining=0,
                legal=[],
                supplement=table,
            )
        )
    else:
        content = compact(raw)
        if arm != "Q-A":
            system += " " + FORMULA
        if arm in ("Q-C", "Q-D", "Q-E"):
            info = compact(supplement(pack, variant, reverse, rotation))
            content += "\nAppendix (candidate fits or repeated readings; n count, k parameters, pred and residual at positions, wrms whitened, fit sigma includes quantization):\n"
            content += echo(raw, len(info)) if arm == "Q-E" else info
        if arm == "Q-D":
            system += " " + TOOL
    low = variant == "thinking"
    if low:
        options["num_predict"] = 3072
    if len(obs["y"]) > 1000:
        options["num_ctx"] = 32768
    return dict(
        model=model,
        stream=False,
        think="low" if low else False,
        format=form,
        options=options,
        messages=[
            dict(role="system", content=system),
            dict(role="user", content=content),
        ],
    )


def followup(body, first, result):
    second = deepcopy(body)
    second["messages"].extend(
        [
            dict(role="assistant", content=first),
            dict(role="user", content=FINAL + "\n" + compact(result)),
        ]
    )
    second["format"] = schema(False)
    return second


def parse(saved, body, variant=""):
    info = dict(
        seconds=saved["seconds"],
        prompt_tokens=0,
        output_tokens=0,
        error=saved["error"],
        raw="",
        decision=None,
        action=None,
    )
    if saved["error"]:
        return info
    try:
        wire = json.loads(saved["raw"])
        info.update(
            prompt_tokens=int(wire.get("prompt_eval_count") or 0),
            output_tokens=int(wire.get("eval_count") or 0),
            raw=wire["message"]["content"],
        )
        require(
            wire.get("done") and wire.get("done_reason") != "length", "incomplete reply"
        )
        require(
            0
            < info["prompt_tokens"]
            < body["options"]["num_ctx"] - body["options"]["num_predict"],
            "context limit",
        )

        def unique(pairs):
            require(len(pairs) == len(dict(pairs)), "duplicate key")
            return dict(pairs)

        v = json.loads(info["raw"], object_pairs_hook=unique)
        props = body["format"]["properties"]
        require(isinstance(v, dict) and v.keys() == props.keys(), "unexpected keys")
        for name, rule in props.items():
            x = v[name]
            if rule["type"] == "number":
                require(
                    type(x) in (int, float)
                    and math.isfinite(x)
                    and rule.get("minimum", -1e6) <= x <= rule.get("maximum", 1e6),
                    "number " + name,
                )
            if rule["type"] == "boolean":
                require(type(x) is bool, "boolean " + name)
            if "enum" in rule:
                require(x in rule["enum"], "enum " + name)
            if rule["type"] == "array":
                require(
                    type(x) is list
                    and len(set(x)) == len(x) <= 3
                    and set(x) <= set(KINDS),
                    "candidate set",
                )
        if "verdict" in v:
            v = dict(
                shape=None,
                adequate={
                    "single_sufficient": "yes",
                    "mismatch": "no",
                    "undetermined": "unknown",
                }[v["model"]],
                mechanisms=[],
                branch="both" if v["verdict"] == "undetermined" else v["verdict"],
                p=v["p_under"],
                width=None,
                center=None,
            )
        else:
            scale, offset = coordinates(variant)
            info["action"] = v.pop("tool", None)
            v["width"] /= scale
            v["center"] = round(v["center"] / scale - offset, 12)
            v["mechanisms"] = sorted(v["mechanisms"])
        info["decision"] = v
    except (KeyError, ValueError, TypeError, IndexError, OverflowError) as exc:
        info["error"] = str(exc) or type(exc).__name__
    return info
