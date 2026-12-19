"""从公开题面走冻结 act 的注入点。适配器拿不到评分信息。"""

import argparse
from contextlib import ExitStack
from collections import Counter
import csv
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
MODES = {"demo": 24, "dev": 192}
ATOL, RTOL = 1e-12, 1e-10


def require(ok, why):
    if not ok:
        raise ValueError(why)


def public_suite(name):
    if name not in MODES:
        raise ValueError("only demo or dev are allowed")
    return name


def bootstrap(tmp):
    src = ROOT / "src"
    if (src / "optobench/v11/engine.py").is_file():
        sys.path.insert(0, str(src))
        return "git/src"
    legacy = ROOT / "legacy" / "OptoBench-v1.1-82dbbf718.zip"
    require(
        hashlib.sha256(legacy.read_bytes()).hexdigest()
        == "3746d8a35b66638c7e558e491ad289459b6caebf22a54840e1f4855258022fbb",
        "legacy ZIP",
    )
    # The frozen config loader uses Path(__file__).with_name("config.json").
    # zipimport can import its Python but cannot supply a filesystem sibling.
    site = Path(tmp) / "v11-wheel"
    site.mkdir()
    with ZipFile(legacy) as z:
        data = z.read(legacy.stem + "/optobench-1.1.0-py3-none-any.whl")
    with ZipFile(BytesIO(data)) as wheel:
        wheel.extractall(site)
    sys.path.insert(0, str(site))
    return "legacy ZIP wheel (temporary extraction)"


def compare(a, b, scale=1.0):
    if isinstance(a, dict):
        require(a.keys() == b.keys(), "protocol fields")
        for k in a:
            if k == "parameters":
                # A valid equivalent inverse need not have identical coordinates.
                require(len(a[k]) == len(b[k]), k)
            elif k in (
                "compatible_indices",
                "dimension",
                "port",
                "in_bounds",
                "meets_config",
            ):
                require(a[k] == b[k], k)
            else:
                compare(a[k], b[k], scale if k == "max_ratio" else 1.0)
    elif isinstance(a, (list, tuple)):
        for x, y in zip(a, b, strict=True):
            compare(x, y, scale)
    elif type(a) is float:
        require(
            abs(a - b) <= ATOL * scale + RTOL * abs(b), ("numerical difference", a, b)
        )
    else:
        require(a == b, (a, b))


def run(suite, out, tmp):
    public_suite(suite)
    hidden = Path(tmp) / "isolated"
    hidden.mkdir()
    os.environ["OPTOBENCH_V11_HOME"] = str(hidden)
    source = bootstrap(tmp)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import pic_core
    import adapter
    from optobench.v1 import physics
    from optobench.v1.common import dumps
    from optobench.v11 import engine, flows, core, solver, judge, bank

    raw_loader = bank.load
    with patch.object(bank, "load", lambda which: raw_loader(public_suite(which))):
        qs, keys = bank.load(suite)
    require(len(qs) == len({q["id"] for q in qs}) == MODES[suite], "missing inputs")
    require(core.TIME["tool"] == 2, "tool timeout")
    start = time.perf_counter()
    warm = []
    for d, p, sizes in [
        ("ring", [0.96, 0.98], (2, 3, 5)),
        ("mzi", [0.7, 0.9, 0.4], (2, 3, 4)),
    ]:
        for n in sizes:
            r = adapter.phase(d, p, [i * 0.01 for i in range(n)])
            warm.append(dict(device=d, n=n, cost=r.cost))
    warm_s = time.perf_counter() - start
    start = time.perf_counter()
    rows = []
    traces = []
    check_seen = set()
    mechanisms = Counter()

    def blocked(*args, **kwargs):
        raise AssertionError("old solver, field or judge reached from the new backend")

    def act(q, op):
        text = dumps(op)
        backend = adapter.PublicAdapter()
        with ExitStack() as stack:
            spy = stack.enter_context(
                patch.object(pic_core, "simulate", wraps=pic_core.simulate)
            )
            for module, n in [
                (physics, "field"),
                (solver, "field"),
                (solver, "response"),
                (solver, "compute"),
                (judge, "grade"),
                (judge, "truth"),
                (bank, "load"),
            ]:
                stack.enter_context(patch.object(module, n, blocked))
            _, new, stats = engine.act(
                q, text, dict.fromkeys(core.LIMITS, 0), 4, backend=backend.compute
            )
        require("error" not in new, (q["id"], new))
        require(spy.call_count == len(backend.calls) > 0, "core not reached")
        require(
            all(c["cost"]["backend_evaluations"] == 1 for c in backend.calls), "backend"
        )
        _, old, original = engine.act(
            q, text, dict.fromkeys(core.LIMITS, 0), 4, backend=solver.compute
        )
        require(
            stats["config"] == original["config"] and stats["work"] == original["work"],
            "configuration",
        )
        compare(new, old, 1 / q.get("bound", 1.0))
        diff = dict(real=0.0, imag=0.0, complex=0.0, power=0.0)
        max_scaled = 0.0
        comparisons = []
        ports = 0
        points = 0
        for d, p, x, m, port, fields in backend.channels:
            mechanisms[m] += 1
            points += len(x)
            require(port in ([0, 1] if d == "mzi" else [0]), "port")
            for angle, actual in zip(x, fields, strict=True):
                reference = physics.field(d, p, angle, m)
                for channel, (z, v) in enumerate(zip(actual, reference, strict=True)):
                    ports += 1
                    comparisons.append([channel, z.real, z.imag, v.real, v.imag])
                    for key, a, b in [
                        ("real", z.real, v.real),
                        ("imag", z.imag, v.imag),
                        ("power", abs(z) ** 2, abs(v) ** 2),
                        ("complex", z, v),
                    ]:
                        diff[key] = max(diff[key], abs(a - b))
                        require(abs(a - b) <= ATOL + RTOL * abs(b), (key, a, b))
                        max_scaled = max(
                            max_scaled, abs(a - b) / (ATOL + RTOL * abs(b))
                        )
        require(points == stats["work"]["evaluations"], "protocol accounting")
        if op["op"] == "test":
            require(
                [int(i in new["compatible_indices"]) for i in (1, 2, 3)]
                == judge.support(q)[0],
                "support",
            )
        record = dict(
            id=q["id"],
            operation=op["op"],
            config=stats["config"],
            work=stats["work"],
            probes=spy.call_count,
            measurements=ports,
            tool_seconds=stats["tool_seconds"],
            inversions=backend.inversions,
            calls=backend.calls,
            max_abs=diff,
            max_scaled_error=max_scaled,
            fields=comparisons,
        )
        traces.append(record)
        return text, new, old, record

    for raw in qs:
        q = core.packet(raw, "tools")
        msg = flows.choose(q, [], "B1")
        text, result, reference, rec = act(q, msg)

        def finish(response):
            final = flows.choose(q, [(text, dict(result=response, remaining=3))], "B1")
            v, feedback, _ = engine.act(
                q, dumps(final), rec["work"], 3, backend=blocked
            )
            require(v is not None and feedback is None, "illegal final")
            return judge.grade(q, keys[q["id"]], v), v

        score, v = finish(result)
        control, _ = finish(reference)
        compare(score, control)
        require(score["success"] == score["valid"] == 1, "grading")
        calls = rec["calls"]
        rows.append(
            dict(
                id=q["id"],
                device=q["device"],
                task=q["task"],
                variant=q["variant"],
                action=rec["operation"],
                port=rec["config"].get("port", q.get("port")),
                passes=score["success"],
                probes=rec["probes"],
                old_units=rec["work"]["evaluations"],
                samples=sum(c["cost"]["samples"] for c in calls),
                comparisons=rec["measurements"],
                inverse=rec["inversions"],
                max_scaled_error=rec["max_scaled_error"],
                **rec["max_abs"],
            )
        )
        if (
            suite == "demo"
            and q["variant"] == "process"
            and q["device"] not in check_seen
        ):
            check_seen.add(q["device"])
            _, checked, _, _ = act(q, dict(op="check", values=v, **rec["config"]))
            require(checked["meets_config"], "explicit check")
    require(len(check_seen) == (2 if suite == "demo" else 0), "check coverage")
    require(not any(hidden.iterdir()), "private home touched")
    require(
        {"split", "neighbor", "single", "mzi"} <= set(mechanisms),
        "effective models missing",
    )
    result = dict(
        suite=suite,
        source=source,
        core=pic_core.__version__,
        passed=sum(r["passes"] for r in rows),
        n=len(rows),
        unique=len({r["id"] for r in rows}),
        method="B1 / engine.act(backend=PublicAdapter.compute)",
        probe="pic_core.simulate with frozen solver/field/judge/loader blocked",
        legacy_design="v1.methods.invert fixed public power anchors",
        atol=ATOL,
        rtol=RTOL,
        tool_timeout_s=core.TIME["tool"],
        warm_up_seconds=warm_s,
        warm_up=warm,
        elapsed_s=time.perf_counter() - start,
        max_abs={
            k: max(r[k] for r in rows) for k in ("real", "imag", "complex", "power")
        },
        max_scaled_error=max(r["max_scaled_error"] for r in rows),
        field_columns=[
            "port_index",
            "actual_re",
            "actual_im",
            "reference_re",
            "reference_im",
        ],
        totals={
            k: sum(r[k] for r in rows)
            for k in ("probes", "old_units", "samples", "comparisons", "inverse")
        },
        operations=dict(Counter(r["action"] for r in rows)),
        extra_interface_checks=len(check_seen),
        measured_models_including_checks=dict(mechanisms),
    )
    out.mkdir(parents=True, exist_ok=True)

    def encode(v):
        return json.dumps(v, ensure_ascii=False, allow_nan=False, sort_keys=True)

    (out / "sidecar.jsonl").write_text("".join(encode(t) + "\n" for t in traces))
    with (out / "questions.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    (out / "summary.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    print(suite, result["passed"], "/", len(rows), result["totals"], result["max_abs"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--suite", choices=tuple(MODES), required=True)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        run(args.suite, args.out, tmp)
