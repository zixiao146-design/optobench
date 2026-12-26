"""Public API. One state commit per operation. Disk hits are revalidated before use."""

from contextlib import nullcontext
from inspect import signature
from pathlib import Path
from copy import deepcopy
from pic_models.r3.io import digest, need, save, sha
from . import budget, memory
from .storage import Store, lock, rejected, Exhausted
from .project import (
    NC,
    CAT,
    TEMPLATES,
    SCHEMA,
    PORTS,
    edit,
    example,
    ids,
    label,
    load,
    migrate,
    scope,
    engine,
    schema,
    binding,
)
from .numerics import EvaluationSession, evaluate, sensitivity, sweep, verify, previous


def summary(p):
    return dict(
        project_id=p["project_id"],
        template=p["template"],
        ports=[p["input"], p["output"]],
        models=ids(p),
        control=p["control"],
        targets=p["requirements"],
        wavelength=p["wavelength"],
        conditions=p["conditions"],
        assumptions=p["assumptions"],
        intent=p["intent"],
    )


def add(st, document=None, file=None):
    need(not st.p, "WORKSPACE_EXISTS")
    need((file is None) != (document is None), "ONE_INPUT_REQUIRED")
    raw = load(file) if file else document
    p = migrate(raw)
    event = dict(
        action="import",
        input_sha256=sha(file) if file else digest(raw),
        schema=raw.get("schema_version", raw.get("schema")),
    )
    st.node(p, event)
    return dict(project=summary(p), source=event)


def update(st, key, value, unit):
    p = edit(st.p, key, value, unit)
    before = binding(st.p)
    after = binding(p)
    need(before["document"] != after["document"], "NO_CHANGE")
    st.node(p, dict(key=key, value=value, unit=unit))
    return dict(
        project=summary(p),
        response_key="UNCHANGED"
        if before["response"] == after["response"]
        else "INVALIDATED",
        derived="INVALIDATED",
    )


def export(st, file):
    path = Path(file).resolve()
    need(
        not path.is_relative_to(st.path) and not path.is_relative_to(st.library),
        "EXPORT_OUTSIDE_STORE",
    )
    save(path, st.p, exclusive=True)
    return dict(export=str(path), sha256=sha(path), document=digest(st.p))


def status(st):
    s = st.s
    return dict(
        workspace=s["workspace"],
        parent=s["nodes"].get(s["head"]),
        spent=s["used"],
        limit=st.limit,
        candidates=s["candidates"],
        reports=s["reports"].get(s["head"], {}),
        last=s["history"][-1:] or None,
        last_runs=len(s["ledger"]),
        next="evaluate or resume with current revision",
    )


def candidate(st, name):
    label(name)
    need(name not in st.s["candidates"], "NAME_EXISTS")
    st.s["candidates"][name] = st.s["head"]
    return dict(candidate=name, proofs=st.s["reports"].get(st.s["head"], {}))


def locate(st, name):
    if name is None:
        return st.s["head"]
    need(name in st.s["candidates"], "UNKNOWN_CANDIDATE")
    return st.s["candidates"][name]


def checkout(st, name):
    rev = locate(st, name)
    st.s["head"] = rev
    st.p = st.project(rev)
    return dict(
        candidate=name, project=summary(st.p), reports=st.s["reports"].get(rev, {})
    )


def compare(st, left, right=None):
    revs = [locate(st, k) for k in (left, right)]
    p, q = [st.project(r) for r in revs]
    for k in (
        "template",
        "input",
        "output",
        "mode",
        "plane",
        "power",
        "wavelength",
        "conditions",
        "requirements",
        "numeric",
        "objective",
    ):
        need(p[k] == q[k], "NOT_COMPARABLE " + k)
    rows = []
    for rev in revs:
        a = evaluate(st, rev)
        v = previous(st, rev, "verify")
        rows.append(
            dict(
                revision=rev,
                margin=a["requirements"]["margin"],
                requirements=a["requirements"],
                spectrum=a["response"],
                cache=a["cache"],
                verified=v["verdict"] if v else NC,
            )
        )
    return dict(
        comparison=rows,
        delta_margin=rows[1]["margin"] - rows[0]["margin"],
        numerical_status="OK",
        evidence_basis="MODEL",
    )


def dispatch(st, op, kw):
    r = st.s["head"]
    methods = {
        "project.import": add,
        "project.update": update,
        "project.export": export,
        "project.show": lambda s: dict(document=s.p, node=s.s["head"]),
        "project.check": lambda s: dict(
            project=summary(s.p), checked="CONTRACT_AND_GUARD", scope=scope(s.p)
        ),
        "task.status": status,
        "task.resume": lambda s: dict(status(s), audit=s.audit()),
        "evaluate": lambda s, only="requirements", fresh=False: evaluate(
            s, r, only, fresh
        ),
        "verify": lambda s: verify(s, r),
        "study.sweep": lambda s, count=17: sweep(s, count),
        "study.optimize": lambda s: sweep(s, 33, True),
        "study.sensitivity": lambda s, metric="mean", parameters=None: sensitivity(
            s, metric, parameters
        ),
        "candidate.save": candidate,
        "candidate.checkout": checkout,
        "candidate.compare": compare,
        "candidate.list": lambda s: dict(candidates=s.s["candidates"]),
        "budget.plan": budget.plan,
        "budget.execute": budget.execute,
        "budget.registry": lambda s: dict(actions=budget.registry(s.p)),
        "memory.record": memory.record,
        "memory.query": memory.query,
        "memory.apply": memory.apply,
        "memory.review": memory.review,
    }
    need(op in methods, "OPERATION")
    fn = methods[op]
    signature(fn).bind(st, **kw)
    return fn(st, **kw)


def discover(op, args):
    if op == "capabilities":
        return dict(
            engine=engine(),
            schema=SCHEMA,
            templates=TEMPLATES,
            ports=PORTS,
            all_templates=[
                "evaluate",
                "candidate",
                "sweep",
                "optimize",
                "sensitivity",
                "verify",
                "numerical checks",
            ],
            dependencies={
                "requirements": ["response"],
                "plan": ["requirements"],
                "memory.record": ["optimize", "verify"],
                "verify": ["four fresh SAX and independent grids"],
            },
            actions=[
                "NUMERICAL_CHECK",
                "MODEL_CHANGE with registered condition-matched pairs",
            ],
            unsupported=[
                "general netlist",
                "electrothermal conversion",
                "CALIBRATION_UPDATE",
                "physical validation",
            ],
            variable="first ideal phase rad",
            memory="verified local search, known conditions only",
        )
    if op == "schema":
        return schema()
    if op == "catalog.list":
        return dict(
            models={
                k: dict(
                    source=v["source"]["source"],
                    kind=v["card"]["kind"],
                    temperature_C=v["source"]["temperature_C"],
                    fit=v["fit"],
                    hash=digest(v),
                )
                for k, v in CAT.items()
            }
        )
    if op == "catalog.show":
        return deepcopy(CAT[args["name"]])
    raise ValueError("UNKNOWN_OPERATION")


class Workbench:
    def __init__(self, path, library=None, session=None):
        self.path = Path(path).resolve()
        self.library = Path(library).resolve() if library else self.path / "methods"
        self.session = session or EvaluationSession()

    def call(self, operation, **kwargs):
        try:
            if operation in ("schema", "capabilities", "catalog.list", "catalog.show"):
                return dict(
                    rejected(operation, ""),
                    execution="COMPLETED",
                    data=deepcopy(discover(operation, kwargs)),
                )
            if operation == "demo":
                return self.demo()
            st = Store(self.path)
            st.library = self.library
            st.session = self.session
            need(self.library != self.path, "LIBRARY_MUST_BE_SEPARATE")
            with (
                lock(st.path),
                (
                    lock(self.library)
                    if operation.startswith("memory.")
                    else nullcontext()
                ),
            ):
                st.open()
                pending = st.pending_record()
                if pending:
                    if operation != "task.resume":
                        return dict(
                            rejected(operation, "RESUME_REQUIRED"),
                            revision=st.s["head"],
                            pending=pending,
                        )
                    st.audit()
                    st.recover(pending)
                if not st.p and operation != "project.import":
                    return rejected(operation, "IMPORT_FIRST")
                args = deepcopy(kwargs)
                logged = {
                    k: str(v) if isinstance(v, Path) else v for k, v in args.items()
                }
                if "document" in logged:
                    logged["document"] = digest(logged["document"])
                st.begin(operation, logged)
                try:
                    result = dispatch(st, operation, args)
                    if pending:
                        result.update(
                            recovered=pending["run"],
                            restart="explicit new action; no automatic retry",
                        )
                except Exhausted as e:
                    return st.finish(
                        dict(error=str(e), incomplete=st.cost["forward"] > 0),
                        "BUDGET_EXHAUSTED",
                    )
                except Exception as e:
                    err = str(e)
                    failed = st.cost["forward"] or isinstance(
                        e, (TimeoutError, ArithmeticError, RuntimeError)
                    )
                    risk = "NUMERICAL_RISK" in err
                    domain = any(
                        k in err
                        for k in [
                            "MODE",
                            "PORT",
                            "CONDITION_CONFLICT",
                            "BAND",
                            "DOMAIN",
                        ]
                    )
                    return st.finish(
                        dict(
                            error=type(e).__name__ + " " + err,
                            numerical_status="NUMERICAL_RISK"
                            if risk
                            else "FAILED"
                            if failed
                            else NC,
                            model_scope="OUT_OF_DOMAIN" if domain else "UNKNOWN",
                        ),
                        "FAILED" if failed else "REJECTED",
                    )
                return st.finish(result)
        except (
            ValueError,
            OSError,
            KeyError,
            TypeError,
            AttributeError,
            OverflowError,
        ) as e:
            return rejected(operation, type(e).__name__ + " " + str(e))

    def demo(self):
        events = []
        for op, kw in [
            ("project.import", dict(document=example())),
            ("evaluate", {}),
            ("candidate.save", dict(name="start")),
            ("study.optimize", {}),
            ("verify", {}),
            ("candidate.save", dict(name="design")),
            ("candidate.compare", dict(left="start")),
        ]:
            event = self.call(op, **kw)
            events.append(
                {
                    k: event[k]
                    for k in (
                        "operation",
                        "execution",
                        "record",
                        "verdict",
                        "delta_margin",
                        "cost",
                    )
                    if k in event
                }
            )
            if event["execution"] != "COMPLETED":
                break
        return dict(event, sequence=events)
