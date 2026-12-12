"""Score each decision dimension separately; public prediction and judge arrays never mix."""

import numpy as np
from .baselines import predict
from .common import digest, require


def rmse(forecast, truth):
    d = np.asarray(forecast) - np.asarray(truth)
    require(d.shape == (97,) or d.shape == (97, 2), "forecast shape")
    return float(np.sqrt(np.square(d).sum() / 97))


def score(obs, pack, gold, answer):
    valid = answer is not None
    kind = gold["kind"]
    single = kind == "single"
    a = answer or dict(
        shape=None,
        adequate=None,
        mechanisms=[],
        branch=None,
        p=None,
        width=None,
        center=None,
    )
    mechanisms = sorted(a["mechanisms"])
    unique = len(mechanisms) == 1
    assigned = (
        mechanisms[0]
        if unique
        else "multiple"
        if mechanisms
        else "abstain"
        if valid
        else "invalid"
    )
    branch, p = a["branch"], a["p"]
    committed = branch in ("under", "over")
    sufficient = gold["sufficient"]
    identified = gold["evidence"] == "identified"
    support = sorted(gold["support"])
    exact = valid and mechanisms == support
    mech = exact or (gold["evidence"] == "insufficient" and valid and not mechanisms)
    right = branch == gold["direction"] and committed
    both = branch == "both"
    shape = gold["shape"]
    adeq = a["adequate"]
    alarm = adeq == "no"
    out = dict(
        valid=int(valid),
        shape_ok=int(valid and a["shape"] == shape) if shape is not None else None,
        adequate_ok=int(adeq == gold["adequate"]),
        mechanism_ok=int(mech),
        set_exact=int(exact),
        physical_winner=int(assigned == kind),
        assigned=assigned,
        mechanism_unique=int(unique),
        branch_ok=int(right if sufficient else both) if single else None,
        p=p,
        branch=branch,
        adequate=adeq,
        mechanisms="|".join(mechanisms),
        shape=a["shape"],
        covered=int(committed),
        direction_loss=int(committed and (not sufficient or not right))
        if single
        else None,
        direction_correct=int(right) if single else None,
        dual=int(both) if single else None,
        unsupported=int(committed and not sufficient) if single else None,
        brier=(p - (gold["direction"] == "under")) ** 2
        if valid and single
        else (1.0 if single else None),
        half=int(p == 0.5),
        half_unique=int(p == 0.5 and committed),
        contradiction=int(
            committed
            and ((p <= 0.5 and branch == "under") or (p >= 0.5 and branch == "over"))
        ),
        # The requested direction is conditional on a single resonance. Mismatch can coexist with a direction.
        logical_conflict=int(
            (adeq == "yes" and mechanisms and "single" not in mechanisms)
            or (adeq == "no" and mechanisms == ["single"])
            or False
        ),
        joint_conflict=int(committed and adeq == "no"),
        alarm=int(alarm),
        shape_yes=int(a["shape"] is True),
        unsupported_mechanism=int(unique and not identified),
        twin_unique=int(unique and {"split", "neighbor"} <= set(support)),
        width_estimate=a["width"],
        center_estimate=a["center"],
    )
    for field in ("width", "center"):
        value = a[field]
        out[field + "_ae"] = (
            abs(value - gold[field])
            if single and value is not None and (field != "width" or value > 0)
            else None
        )
    forecast = predict(obs, pack, a) if valid else None
    out.update(
        rmse=rmse(forecast["power"], gold["power"]) if valid else 2.0,
        field_rmse=(rmse(forecast["complex"], gold["complex"]) if valid else 2.0)
        if gold["complex"] is not None
        else None,
        prediction_digest=digest(forecast),
    )
    return out


def errors(row):
    """Flags use observable decisions. No latent knowledge/intent diagnosis."""
    flags = []
    if not row["valid"]:
        flags.append("F8" if row.get("error", "").startswith("tool:") else "F9")
        return flags
    if row["adequate_ok"] == 0 and row["gold_adequate"] != "unknown":
        flags.append("F4")
    if row["unsupported"] or row["unsupported_mechanism"]:
        flags.append("F5")
    if row["contradiction"]:
        flags.append("F7")
    if row["eligible"] and not row["visible"] and not row["alarm"]:
        flags.append("F3")
    if (
        row["mechanism_ok"] == 0
        and row["evidence"] == "identified"
        and row["arm"] in ("Q-C", "Q-D", "Q-D0")
        and row["clear_correct_fit"]
    ):
        flags.append("F6")
    if not flags and (
        row["branch_ok"] == 0
        or not row["mechanism_ok"]
        or row["shape_ok"] == 0
        or not row["adequate_ok"]
    ):
        flags.append("F10")
    return flags


def joint(answer, rule):
    """A declared hybrid. Preserve all explicit judgments, fill only missing ones."""
    if answer is None:
        return None
    out = dict(answer)
    if not out["mechanisms"]:
        out["mechanisms"] = rule["mechanisms"]
    if out["adequate"] == "unknown":
        out["adequate"] = rule["adequate"]
    if out["branch"] == "na":
        out.update(branch=rule["branch"], p=rule["p"])
    for k in ("center", "width"):
        if out[k] is None or out[k] == 0:
            out[k] = rule[k]
    return out


def row_base(case, obs, gold, cost, pack):
    evidence = pack["evidence"]
    order = sorted(evidence, key=lambda k: evidence[k]["bic"])
    best = order[0]
    gap = evidence[order[1]]["bic"] - evidence[best]["bic"]
    return dict(
        **case,
        phase=obs["phase"],
        sigma=obs["sigma"],
        lsb=obs["lsb"],
        response=obs["response"],
        resolution=obs["resolution"],
        **cost,
        input_hash=digest(obs),
        evidence_hash=digest(evidence),
        legacy_hash=digest(pack["legacy"]),
        kind=gold["kind"],
        direction=gold["direction"],
        sufficient=int(gold["sufficient"]),
        eligible=int(gold["eligible"]),
        visible=int(gold["visible"]),
        gold_shape=gold["shape"],
        gold_adequate=gold["adequate"],
        evidence=gold["evidence"],
        support="|".join(sorted(gold["support"])),
        additional=gold["extra"],
        validation_hash=digest([gold["power"], gold["complex"]]),
        clear_correct_fit=int(best == gold["kind"] and gap > 10),
        best_family=best,
        bic_gap=gap,
    )


def scored(base, obs, pack, gold, arm, answer, info=None):
    info = info or {}
    if arm in ("Qold", "B2"):
        # The bridge is deliberately power-only and does not submit a mechanism set.
        base = {
            **base,
            "phase": "none",
            "locate": 0,
            "extra": 0,
            "calibration": 0,
            "sufficient": 0,
            "input_hash": digest(
                {
                    k: obs[k]
                    for k in ("x", "y", "sigma", "lsb", "resolution", "response")
                }
            ),
        }
        gold = {**gold, "sufficient": False, "complex": None}
    result = score(obs, pack, gold, answer)
    if arm in ("Qold", "B2"):
        for k in (
            "shape_ok",
            "mechanism_ok",
            "set_exact",
            "physical_winner",
            "shape_yes",
            "unsupported_mechanism",
            "twin_unique",
        ):
            result[k] = None
    row = {**base, "arm": arm, **result}
    row.update(
        {
            k: info.get(k, 0)
            for k in (
                "calls",
                "prompt_tokens",
                "output_tokens",
                "tools",
                "seconds",
                "tool_seconds",
            )
        }
    )
    row.update(
        {
            k: info.get(k) or ""
            for k in ("action", "request_hash", "reply_hash", "error")
        }
    )
    row["flags"] = (
        "|".join(errors(row))
        if arm not in ("Qold", "B2")
        else ("F9" if not result["valid"] else "")
    )
    return row
