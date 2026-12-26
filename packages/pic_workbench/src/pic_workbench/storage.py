"""Single-writer workspace. State replacement commits one run and all its object links."""

import fcntl
import time
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4
from copy import deepcopy

from pic_models.r3.io import digest, need, read, save
from .project import LIMIT, NC, binding, check, engine, scope

TIMEOUT = 120


def units(actions=0, forward=0, gradients=0, points=0):
    return dict(actions=actions, forward=forward, gradients=gradients, points=points)


def plus(a, b):
    return {k: a[k] + b[k] for k in LIMIT}


def remaining(limit, used):
    return {k: limit[k] - used[k] for k in LIMIT}


def fits(limit, want):
    return all(want[k] <= limit[k] for k in LIMIT)


def put(path, d):
    save(path, dict(content=d, sha256=digest(d)))


def get(path):
    d = read(path)
    need(digest(d["content"]) == d["sha256"], "INTEGRITY " + path.name)
    return d["content"]


@contextmanager
def lock(directory):
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".lock").open("a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


class Exhausted(Exception):
    pass


class Store:
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.state_path = self.path / "state.json"
        self.pending = self.path / "pending.json"

    def open(self):
        self.s = (
            get(self.state_path)
            if self.state_path.exists()
            else dict(
                format=1,
                workspace=uuid4().hex,
                head=None,
                nodes={},
                candidates={},
                cache={},
                reports={},
                plans={},
                ledger=[],
                used=units(),
                history=[],
                objects=[],
            )
        )
        self.start = deepcopy(self.s)
        self.written = []
        self.p = self.project(self.s["head"]) if self.s["head"] else None
        self.limit = self.p["budget"] if self.p else units()

    def path_for(self, h):
        need(
            isinstance(h, str)
            and len(h) == 64
            and all(x in "0123456789abcdef" for x in h),
            "INVALID_HASH",
        )
        return self.path / "objects" / (h + ".json")

    def save(self, d):
        key = digest(d)
        path = self.path_for(key)
        if not path.exists():
            save(path, d, exclusive=True)
        else:
            self.read(key)
        self.written.append(key)
        return key

    def read(self, key):
        d = read(self.path_for(key))
        need(digest(d) == key, "OBJECT_INTEGRITY " + key)
        return d

    def project(self, rev):
        need(rev in self.s["nodes"], "UNKNOWN_REVISION")
        node = self.read(rev)
        return check(node["project"])

    def node(self, p, why, head=True, parent=None):
        check(p)
        ancestor = parent or self.s["head"]
        rev = self.save(dict(project=p, parent=ancestor, event=why, run=self.run))
        self.s["nodes"][rev] = ancestor
        if head:
            self.s["head"] = rev
            self.p = p
        return rev

    def audit(self):
        s = self.s
        total = units()
        for r in s["ledger"]:
            event = self.read(r["event"])
            need(
                event["run_id"] == r["run"] and event["cost"] == r["cost"],
                "LEDGER_ENTRY",
            )
            total = plus(total, r["cost"])
        need(total == s["used"] and fits(self.limit, total), "LEDGER_TOTAL")
        need(len(s["history"]) == len(s["ledger"]), "HISTORY_LENGTH")
        for hist, row in zip(s["history"], s["ledger"], strict=True):
            need(hist["event"] == row["event"], "HISTORY_LINK")
        for h in s["objects"]:
            self.read(h)
        for rev, parent in s["nodes"].items():
            node = self.read(rev)
            need(
                node["parent"] == parent and (parent is None or parent in s["nodes"]),
                "ANCESTRY",
            )
            need(node["project"]["budget"] == self.limit, "BUDGET_BINDING")
        for key, h in s["cache"].items():
            need(self.read(h)["response"] == key, "CACHE_BINDING")
        for name, rev in s["candidates"].items():
            need(rev in s["nodes"], "CANDIDATE " + name)
        for rev, refs in s["reports"].items():
            p = self.project(rev)
            for ref in refs.values():
                r = self.read(ref)
                need(
                    r["revision"] == rev and r["binding"]["document"] == digest(p),
                    "REPORT_BINDING",
                )
        return dict(objects=len(s["objects"]), runs=len(s["ledger"]), spent=total)

    def begin(self, op, args):
        self.run = uuid4().hex
        self.op = op
        self.args = args
        self.t0 = time.monotonic()
        self.cost = {
            **units(),
            "hits": 0,
            "misses": 0,
            "jit_builds": 0,
            "jit_reuses": 0,
            "structures": 0,
            "jax_init_s": 0.0,
            "reference": 0,
            "ad_calls": 0,
            "sax_calls": 0,
        }
        self.inflight = None
        self.base = digest(self.start)

    def journal(self):
        put(
            self.pending,
            dict(
                base=self.base,
                run=self.run,
                op=self.op,
                args=self.args,
                cost=self.cost,
                inflight=self.inflight,
                started_from=self.start["head"],
                elapsed_s=time.monotonic() - self.t0,
            ),
        )

    def available(self):
        return remaining(self.limit, plus(self.start["used"], self.cost))

    def preflight(self, cost):
        if not fits(self.available(), cost):
            raise Exhausted(dict(need=cost, left=self.available()))

    def tick(self):
        if time.monotonic() - self.t0 > TIMEOUT:
            raise TimeoutError("ACTION_TIMEOUT")

    def action(self, worst=None):
        self.preflight(worst or units(actions=1))
        self.cost["actions"] += 1
        self.journal()

    def measure(self, kind, n, fn):
        self.tick()
        charge = units(forward=1, gradients=int(kind == "ad"), points=n)
        self.preflight(charge)
        self.cost.update(plus(self.cost, charge))
        if kind in ("ad", "sax"):
            self.cost[kind + "_calls"] += 1
        if kind == "ref":
            self.cost["reference"] += 1
        self.inflight = dict(kind=kind, charge=charge, index=self.cost["forward"])
        self.journal()
        result = fn()
        self.inflight = None
        self.journal()
        self.tick()
        return result

    def pending_record(self):
        if not self.pending.exists():
            return None
        event = get(self.pending)
        if self.s["ledger"] and event["run"] == self.s["ledger"][-1]["run"]:
            self.pending.unlink()
            return None
        need(
            event["base"] == digest(self.s) and event["started_from"] == self.s["head"],
            "RECOVERY_BINDING",
        )
        need(fits(self.limit, plus(self.s["used"], event["cost"])), "RECOVERY_COST")
        return event

    def recover(self, event):
        self.begin(event["op"], event["args"])
        self.run = event["run"]
        self.cost = event["cost"]
        self.inflight = event["inflight"]
        self.cost["elapsed_lower_bound_s"] = event["elapsed_s"]
        self.finish(
            dict(
                error="PROCESS_INTERRUPTED",
                consumption="RESERVED_UNKNOWN"
                if self.inflight
                else "CONFIRMED_TO_CHECKPOINT",
            ),
            "INTERRUPTED",
        )
        self.open()

    def finish(self, result, status="COMPLETED"):
        if status != "COMPLETED":
            self.s = self.start
            self.p = self.project(self.s["head"]) if self.s["head"] else None
            self.written = []
        if self.inflight:
            self.cost["conservative_reservation"] = self.inflight
        self.cost["wall_s"] = (
            time.monotonic() - self.t0 if status != "INTERRUPTED" else None
        )
        s = self.s
        s["used"] = plus(s["used"], self.cost)
        e = dict(
            run_id=self.run,
            operation=self.op,
            request=self.args,
            previous=self.start["head"],
            revision=s["head"],
            execution=status,
            numerical_status=NC,
            model_scope=scope(self.p) if self.p else "UNKNOWN",
            evidence_basis=NC,
            requirements=NC,
            physical_validation="NOT_VALIDATED",
            cost=self.cost,
            remaining=remaining(self.p["budget"], s["used"]) if self.p else None,
            provenance=dict(
                engine=digest(engine()), binding=binding(self.p) if self.p else None
            ),
            artifacts=sorted(set(self.written)),
        )
        e.update(result)
        h = self.save(e)
        s["objects"] = sorted(set(s["objects"] + self.written))
        s["ledger"].append(dict(run=self.run, event=h, cost=self.cost))
        s["history"].append(
            dict(op=self.op, status=status, revision=s["head"], event=h)
        )
        put(self.state_path, s)
        self.pending.unlink(missing_ok=True)
        return dict(e, record=str(self.path_for(h)))


def rejected(op, error):
    return dict(
        operation=op,
        run_id=uuid4().hex,
        revision=None,
        execution="REJECTED",
        error=str(error),
        cost=units(),
        numerical_status=NC,
        model_scope="UNKNOWN",
        evidence_basis=NC,
        requirements=NC,
        physical_validation="NOT_VALIDATED",
        artifacts=[],
    )
