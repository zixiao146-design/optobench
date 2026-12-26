"""A small versioned local method library. Fixed tool grammar, no code evaluation."""

from datetime import datetime, timezone
from copy import deepcopy
from pic_models.r3.io import digest, need
from .project import engine, model, label, scope, binding
from .storage import get, put
from .numerics import previous, sweep, verify, report

STEPS = ["project.check", "study.optimize", "verify"]


def now():
    return datetime.now(timezone.utc).isoformat()


def dependencies(p):
    return dict(
        template=p["template"],
        mode=p["mode"],
        input=p["input"],
        output=p["output"],
        plane=p["plane"],
        power=p["power"],
        objective=p["objective"],
        process=p["conditions"]["process"],
        temperature_C=p["conditions"]["temperature_C"],
        band_nm=[1520, 1580],
        families=[model(i)["card"]["kind"] for i in p["instances"]],
        calibrated_models=[digest(model(i)) for i in p["instances"]],
        tool=digest(engine()),
    )


def match(st, m):
    p = st.p
    reasons = []
    unknown = []
    review = []
    cur = dependencies(p)
    if m["state"] == "SUSPENDED":
        return dict(
            status="SUSPENDED", reasons=["counterexample"], pending=[], review=[]
        )
    if m["scope"] == "task" and st.s["workspace"] != m["origin"]["workspace"]:
        reasons.append("task")
    if m["scope"] == "project" and p["project_id"] != m["origin"]["project"]:
        reasons.append("project")
    for k, v in m["requires"].items():
        if k == "band_nm":
            w = p["wavelength"]
            if not v[0] <= w["start_nm"] < w["stop_nm"] <= v[1]:
                reasons.append(k)
        elif k in ("tool", "calibrated_models"):
            if cur[k] != v:
                review.append(k)
        elif cur[k] is None or v is None:
            unknown.append(k)
        elif cur[k] != v:
            reasons.append(k)
    if m["steps"] != STEPS:
        review.append("tool_grammar")
    if scope(p) == "UNKNOWN":
        unknown.append("model_conditions")
    return dict(
        status="INAPPLICABLE"
        if reasons
        else "NEEDS_REVIEW"
        if review
        else "CONDITIONAL"
        if unknown
        else "APPLICABLE",
        reasons=reasons,
        pending=unknown,
        review=review,
    )


def path(st, name):
    return st.library / (label(name) + ".method.json")


def chain(st, name):
    records = get(path(st, name))
    for n, m in enumerate(records, 1):
        need(
            m["id"] == name
            and m["version"] == n
            and m["parent"] == (digest(records[n - 2]) if n > 1 else None),
            "METHOD_HISTORY",
        )
    return records


def source(st):
    rev = st.s["head"]
    return dict(
        workspace=st.s["workspace"],
        project=st.p["project_id"],
        revision=rev,
        binding=binding(st.p),
        reports=deepcopy(st.s["reports"].get(rev, {})),
    )


def record(st, name, scope_name="user"):
    dest = path(st, name)
    need(
        not dest.exists() and scope_name in ("task", "project", "user"),
        "METHOD_NAME_OR_SCOPE",
    )
    rev = st.s["head"]
    v = previous(st, rev, "verify")
    o = previous(st, rev, "optimize")
    need(
        o and o["solver"] == "CONVERGED" and v and v["verdict"] == "MET",
        "REQUIRE_VERIFIED_OPTIMIZATION",
    )
    need(scope(st.p) == "IN_DOMAIN", "UNKNOWN_METHOD_DEPENDENCY")
    m = dict(
        id=name,
        version=1,
        parent=None,
        name="有限相移搜索并复核目标",
        description="在当前控制边界粗扫，局部最大化较小余量，再用独立矩阵和嵌套网格复验",
        requires=dependencies(st.p),
        steps=STEPS,
        binding="first instance trim in rad within current bounds",
        origin=dict(source(st), study_run=o["run"], verify_run=v["run"]),
        scope=scope_name,
        limitation="有限网格局部方法，未保证新规格达标或真实器件性能",
        strength="anecdotal",
        reviewed=now(),
        counterexamples=[],
        state="ACTIVE",
        observations=[],
    )
    put(dest, [m])
    return dict(
        method=name,
        method_record=st.save(m),
        version=1,
        match=match(st, m),
        strength=m["strength"],
    )


def query(st, name=None):
    names = (
        [name]
        if name
        else sorted(p.name.split(".")[0] for p in st.library.glob("*.method.json"))
    )
    out = []
    for key in names:
        m = chain(st, key)[-1]
        out.append(
            dict(
                method=key,
                version=m["version"],
                hash=digest(m),
                match=match(st, m),
                strength=m["strength"],
                counterexamples=len(m["counterexamples"]),
            )
        )
    return dict(methods=out)


def apply(st, name):
    m = chain(st, name)[-1]
    test = match(st, m)
    need(test["status"] == "APPLICABLE", test["status"] + " " + str(test))
    start = st.s["head"]
    st.action()
    result = sweep(st, 33, True, False)
    answer = verify(st, st.s["head"], False)
    proof = dict(
        method=name,
        version=m["version"],
        method_hash=digest(m),
        match=test,
        before=start,
        bound=st.p["control"]["id"],
        steps=STEPS,
        study=result["study"],
        solver=result["solver"],
        verification=answer["verification"],
        verdict=answer["verdict"],
    )
    h = report(st, st.s["head"], "apply", proof=proof)
    return dict(
        answer,
        application=h,
        method=name,
        version=m["version"],
        bound=proof["bound"],
        solver=result["solver"],
        selected=result["selected"],
        study=result["study"],
    )


def review(st, name):
    records = chain(st, name)
    m = records[-1]
    rev = st.s["head"]
    a = previous(st, rev, "apply")
    v = previous(st, rev, "verify")
    o = previous(st, rev, "optimize")
    need(
        v and o and o["solver"] == "CONVERGED" and v["verdict"] in ("MET", "NOT_MET"),
        "NEED_DECISIVE_VERIFICATION",
    )
    evidence = source(st)
    proof = st.s["reports"][rev]["verify"]
    need(
        proof != m["origin"]["reports"]["verify"]
        and all(
            z["reports"]["verify"] != proof
            for z in m["observations"] + m["counterexamples"]
        ),
        "DUPLICATE_EVIDENCE",
    )
    if m["state"] == "SUSPENDED":
        need(
            v["verdict"] == "MET"
            and dependencies(st.p) == m["requires"]
            and all(
                z["binding"]["document"] != evidence["binding"]["document"]
                for z in m["counterexamples"] + [m["origin"]] + m["observations"]
            ),
            "NEW_INDEPENDENT_SUPPORT_REQUIRED",
        )
        need(
            st.read(rev)["event"] == "optimize"
            and datetime.fromisoformat(m["reviewed"])
            < datetime.fromisoformat(v["recorded"]),
            "NEWER_VERIFICATION_REQUIRED",
        )
    else:
        need(
            a
            and a["proof"]["method_hash"] == digest(m)
            and a["proof"]["verification"] == proof,
            "REQUIRE_MATCHED_APPLICATION",
        )
    updated = deepcopy(m)
    updated.update(parent=digest(m), version=len(records) + 1, reviewed=now())
    if v["verdict"] == "MET":
        updated["observations"].append(evidence)
        updated.update(state="ACTIVE", strength="observed")
    else:
        updated["counterexamples"].append(evidence)
        updated.update(state="SUSPENDED", strength="anecdotal")
    put(path(st, name), records + [updated])
    return dict(
        method=name,
        method_record=st.save(updated),
        version=updated["version"],
        state=updated["state"],
        review_verdict=v["verdict"],
        match=match(st, updated),
    )
