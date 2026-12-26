"""Explicit quotes and first-order effects. An alternative model is never installed in place."""

from copy import deepcopy
from pic_models.r3.io import need
from .project import CAT, NC, binding, check, model, scope
from .storage import units, fits, TIMEOUT
from .numerics import (
    verification_cost,
    comparison,
    evaluate,
    local,
    previous,
    reference,
    report,
    response_doc,
    verify,
)


def registry(p):
    rows = []
    n = p["wavelength"]["points"]

    def row(name, kind, cost, gain, block=None, **extra):
        rows.append(
            dict(
                action_id=name,
                type=kind,
                version=1,
                entry="budget.execute" if not block else None,
                scope=binding(p),
                requires="current requirements evaluation",
                cap=cost,
                estimate=cost,
                adds=gain,
                timeout_s=TIMEOUT,
                interrupt="between evaluations",
                output="immutable report",
                recovery="audit/resume then explicit retry",
                blocked=block,
                **extra,
            )
        )

    row(
        "crosscheck",
        "NUMERICAL_CHECK",
        units(1, 2, 0, 2 * n),
        "independent matrix on current grid",
        invalidation="none",
    )
    row(
        "nested",
        "NUMERICAL_CHECK",
        verification_cost(p),
        "dense extrema and independent matrices",
        invalidation="none",
    )
    for idx, i in enumerate(p["instances"]):
        src = model(i)
        alt = next(
            (
                k
                for k, x in CAT.items()
                if x["card"]["kind"] == src["card"]["kind"]
                and x["fit"] != src["fit"]
                and x["source"] == src["source"]
                and x["train_sha256"] == src.get("train_sha256")
            ),
            None,
        )
        block = (
            "NO_REGISTERED_PAIR"
            if not alt
            else "UNKNOWN_CONDITIONS"
            if scope(p) != "IN_DOMAIN"
            else None
        )
        delta = None
        if not block:
            q = deepcopy(p)
            q["instances"][idx]["model"] = alt
            check(q)
            a, b = src["card"], CAT[alt]["card"]
            need(
                all(
                    a[k] == b[k]
                    for k in (
                        "length_um",
                        "port",
                        "mode",
                        "plane",
                        "kind",
                        "power",
                        "band_nm",
                        "binding",
                        "branch",
                        "lambda_nm",
                    )
                ),
                "PAIR_MISMATCH",
            )
            delta = {
                i["id"] + "." + k: b[k] - a[k]
                for k in ("phase_rad", "a", "ng", "slope_per_THz", "t")
                if a[k] != b[k]
            }
        row(
            "compare-" + i["id"],
            "MODEL_CHANGE",
            units(1, 1, 0, n),
            "same observation fit contrast",
            block,
            invalidation="new branch: response, derived metrics, verification, memory review",
            index=idx,
            instance=i["id"],
            source=i["model"] if alt else None,
            target=alt,
            difference=delta,
        )
    row(
        "calibrate",
        "CALIBRATION_UPDATE",
        None,
        "new independent calibration",
        "NO_REGISTERED_CALIBRATION_RUN",
        invalidation="would require new identity",
    )
    return rows


def rank(rows, q, grad, left, done):
    """All impacts and margins are fractions of normalized power. No unknown is imputed."""
    pressure = abs(q["margin"]) + 0.001
    out = deepcopy(rows)
    for x in out:
        aid = x["action_id"]
        x.update(score=None, impact=None, evidence="HEURISTIC")
        if x["blocked"]:
            continue
        if aid in done:
            x["blocked"] = "ALREADY_CHECKED"
            continue
        if not fits(left, x["cap"]):
            x["blocked"] = "BUDGET"
            continue
        cost = 1 + sum(x["cap"][k] / left[k] for k in left if x["cap"][k])
        if x["type"] == "MODEL_CHANGE":
            if grad is None or grad["unstable"]:
                x["blocked"] = "UNKNOWN_OR_UNSTABLE_SENSITIVITY"
                continue
            impact = sum(abs(grad["coeff"][k] * d) for k, d in x["difference"].items())
            x["impact"] = impact
            gain = impact / pressure
        else:
            # priorities for closing evidence gaps; not assumed model errors
            gain = (0.012 if aid == "crosscheck" else 0.03) / (1 + pressure * 10)
        x.update(score=gain / cost, relative_cost=cost)
    return sorted(
        out, key=lambda r: (r["score"] is None, -(r["score"] or 0), r["action_id"])
    )


def plan(st):
    p = st.p
    rev = st.s["head"]
    base = previous(st, rev, "requirements")
    need(base is not None, "EVALUATE_REQUIREMENTS_FIRST")
    q = base["requirements"]
    n = p["wavelength"]["points"]
    rows = registry(p)
    done = {
        x["action_id"] for x in rows if previous(st, rev, "action-" + x["action_id"])
    }
    if previous(st, rev, "verify"):
        done.update(["crosscheck", "nested"])
    grad = None
    source = None
    stored = previous(st, rev, "probe")
    if stored:
        grad = stored["local"]
        source = stored["run"]
    elif any(
        x["type"] == "MODEL_CHANGE" and not x["blocked"] and x["action_id"] not in done
        for x in rows
    ):
        probe = units(1, 1, 1, n)
        if fits(st.available(), units(2, 2, 1, 2 * n)):
            st.action(probe)
            grad = local(st, p, q["active"])
            source = st.run
            need(
                abs(grad["value"] - q[q["active"]]["value"])
                <= 1e-12 + 1e-10 * abs(grad["value"]),
                "PROBE_BINDING",
            )
            report(st, rev, "probe", local=grad)
    left = st.available()
    order = rank(rows, q, grad, left, done)
    selected = next((r["action_id"] for r in order if not r["blocked"]), None)
    h = report(
        st,
        rev,
        "plan",
        ranking=order,
        selected=selected,
        remaining=left,
        base=base,
        local=grad,
        probe_run=source,
    )
    st.s["plans"][h] = rev
    return dict(
        plan=h,
        selected=selected,
        reason="MARGIN_EFFECT_AND_COST" if selected else "NO_ELIGIBLE_ACTION",
        ranking=[
            {k: x[k] for k in ("action_id", "score", "impact", "blocked", "cap")}
            for x in order
        ],
        evidence_basis="HEURISTIC",
        numerical_status=NC
        if grad is None
        else "UNSTABLE"
        if grad["unstable"]
        else "OK",
        active=q["active"],
        margin=q["margin"],
        probe_run=source,
    )


def execute(st, plan, action=None):
    rev = st.s["head"]
    p = st.p
    need(st.s["plans"].get(plan) == rev, "STALE_PLAN")
    record = st.read(plan)
    need(record["binding"] == binding(p), "PLAN_BINDING")
    aid = action or record["selected"]
    rows = {x["action_id"]: x for x in record["ranking"]}
    need(aid in rows, "NO_ELIGIBLE_ACTION")
    x = rows[aid]
    if x["blocked"] == "BUDGET":
        st.preflight(x["cap"])
    need(not x["blocked"], x["blocked"])
    need(previous(st, rev, "action-" + aid) is None, "ALREADY_EXECUTED")
    need(x["scope"] == binding(p), "ACTION_SCOPE")
    st.action(x["cap"])
    if aid == "nested":
        answer = verify(st, rev, False)
    elif aid == "crosscheck":
        m, meta = st.session.compute(st, p)
        checks = comparison(m, reference(st, p))
        h = st.save(response_doc(p, m, meta))
        answer = dict(
            numerical_status="OK",
            evidence_basis="MODEL_NUMPY_CROSSCHECK",
            comparison=checks,
            spectrum=h,
        )
    else:
        new = deepcopy(p)
        item = new["instances"][x["index"]]
        need(item["model"] == x["source"], "MODEL_ID")
        item["model"] = x["target"]
        after = st.node(
            check(new), dict(action=aid, old=x["source"], new=x["target"]), head=False
        )
        evaluated = evaluate(st, after, fresh=True, charge=False)
        before = record["base"]
        name = "model-" + after[:16]
        need(name not in st.s["candidates"], "NAME_EXISTS")
        st.s["candidates"][name] = after
        answer = dict(
            numerical_status="OK",
            evidence_basis="PAIRED_MODEL_VALUES",
            candidate=name,
            child=after,
            parent=rev,
            old=x["source"],
            new=x["target"],
            before=before["requirements"],
            after=evaluated["requirements"],
            spectra=[before["spectrum"], evaluated["response"]],
            delta_margin=evaluated["requirements"]["margin"]
            - before["requirements"]["margin"],
            adoption=False,
            added_evidence="MODEL_DISAGREEMENT_ONLY",
            calibration="UNCHANGED",
        )
    key = report(st, rev, "action-" + aid, plan=plan, action=aid, result=answer)
    return dict(
        answer,
        action=aid,
        chosen_by="explicit" if action else "policy",
        action_report=key,
    )
