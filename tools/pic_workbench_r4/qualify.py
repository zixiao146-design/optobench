"""R4 acceptance boundary tests, installed public API. Faults injected only in this harness."""

import argparse
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import numpy as np
from pic_models.r3.io import digest, read, save, sha
from pic_models.r3.check_circuit import ref
from pic_workbench import Workbench, EvaluationSession
from pic_workbench import budget, numerics
from pic_workbench.project import CAT, engine, edit, cards, PORTS
from pic_workbench.storage import get

ROOT = Path(__file__).resolve().parents[2]
EX = ROOT / "examples/pic_workbench_r4"
PROTOCOL = ROOT / "artifacts/pic_workbench_r4/freeze.json"


def verify_inputs():
    f = read(PROTOCOL)
    assert digest(engine()) == f["implementation"], "Use the frozen wheel"
    for k, h in f["files"].items():
        assert sha(ROOT / k) == h, k


def sample(name):
    return read(EX / (name + ".json"))


def go(w, op, expect="COMPLETED", **kw):
    row = w.call(op, **kw)
    assert row["execution"] == expect, (op, row.get("error"), row["execution"])
    return row


def obj(w, h):
    data = read(w.path / "objects" / (h + ".json"))
    assert digest(data) == h
    return data


def spent(w):
    return get(w.path / "state.json")["used"]


def charge(row):
    return {
        k: row["cost"][k]
        for k in (
            "actions",
            "forward",
            "gradients",
            "points",
            "hits",
            "reference",
            "sax_calls",
            "ad_calls",
        )
    }


def fields_check(w, row, p):
    # Rebuild the selected channel independently, with no cache or project adapter.
    data = obj(w, row["response"])
    wv = p["wavelength"]
    x = np.linspace(wv["start_nm"], wv["stop_nm"], wv["points"])
    np.testing.assert_array_equal(x, data["nm"])
    mat = ref(p["template"], cards(p), x, p["control"]["value"])
    ports = PORTS[p["template"]]
    h = mat[:, ports.index(p["output"]), ports.index(p["input"])]
    got = np.array(data["real"]) + 1j * np.array(data["imag"])
    np.testing.assert_allclose(got, h, rtol=1e-10, atol=1e-12)
    np.testing.assert_allclose(data["power"], abs(h) ** 2, rtol=1e-10, atol=1e-12)
    return float(np.max(abs(h - got)))


def workspace(root, name, p, s):
    w = Workbench(root / name, session=s)
    go(w, "project.import", document=p)
    return w


def changes(root, s):
    p = sample("A")
    w = workspace(root, "changes", p, s)
    a = go(w, "evaluate", only="response")
    assert a["requirements"] == a["verification"] == a["sensitivity"] == "NOT_COMPUTED"
    first = go(w, "evaluate")
    assert first["cache"] == "DISK_HIT"
    first["requirements"]["minimum"]["value"] = -1
    assert go(w, "evaluate")["requirements"]["minimum"]["value"] >= 0
    events = []
    prior = a["response"]
    for k, v, unit in [
        ("minimum", 0.0, "normalized"),
        ("launch.trim", 0.35, "rad"),
        ("points", 49, "count"),
        ("stop_nm", 1550.25, "nm"),
    ]:
        go(w, "project.update", key=k, value=v, unit=unit)
        p = edit(p, k, v, unit)
        b = go(w, "evaluate")
        f = go(w, "evaluate", fresh=True)
        assert f["cache"] == "BYPASS" and f["cost"]["forward"] == 1
        err = fields_check(w, b, p)
        d1 = obj(w, b["response"])
        d2 = obj(w, f["response"])
        for field in ["real", "imag", "power"]:
            np.testing.assert_allclose(d1[field], d2[field], atol=1e-12, rtol=1e-10)
        if k == "minimum":
            assert (
                b["response"] == prior
                and b["cost"]["forward"] == 0
                and b["requirements"]["status"] == "MET"
            )
        else:
            assert b["response"] != prior and b["cost"]["forward"] == 1
        events.append(
            dict(
                edit=k,
                cache=b["cache"],
                status=b["requirements"]["status"],
                max_abs=err,
                fresh=charge(f),
                normal=charge(b),
            )
        )
        prior = b["response"]
    out = root / "roundtrip.json"
    go(w, "project.export", file=str(out))
    assert read(out) == p
    other = Workbench(root / "other", session=s)
    go(other, "project.import", file=str(out))
    r = go(other, "evaluate")
    assert r["provenance"]["binding"] == b["provenance"]["binding"]
    p["output"] = "out1"
    p["input"] = "in0"
    p["budget"]["actions"] = 5
    altered = workspace(root, "ports", p, s)
    f = go(altered, "evaluate")
    assert (
        f["provenance"]["binding"]["response"] != r["provenance"]["binding"]["response"]
    )
    porterr = fields_check(altered, f, p)
    derivatives = []
    for value in (0.35, -0.45):
        if value != 0.35:
            go(altered, "project.update", key="launch.trim", value=value, unit="rad")
        row = go(
            altered,
            "study.sensitivity",
            metric="mean",
            parameters=["launch.trim", "filter.ng"],
        )
        assert row["numerical_status"] == "OK" and row["cost"]["reference"] == 8
        derivatives.append(dict(point=value, rows=row["rows"], cost=charge(row)))
    # Use an existing valid R3-rev1 public specification through its import adapter.
    old = Workbench(root / "cascade", session=s)
    go(old, "project.import", file=str(EX / "legacy-hybrid.json"))
    q = go(old, "project.show")["document"]
    compat = fields_check(old, go(old, "evaluate"), q)
    for name in ["mzi", "ring"]:
        unit = workspace(root, name, sample(name), s)
        field = go(unit, "evaluate")
        fields_check(unit, field, sample(name))
        go(unit, "candidate.save", name="native")
        go(unit, "candidate.checkout", name="native")
        assert go(unit, "candidate.compare", left="native")["delta_margin"] == 0
    return dict(
        changes=events,
        roundtrip=True,
        ports=["in0", "out1"],
        port_error=porterr,
        legacy=compat,
        ad=derivatives,
    )


def scheduling(root, s):
    p = edit(sample("A"), "launch.trim", 0.35, "rad")
    w = workspace(root, "rank", p, s)
    before = go(w, "evaluate")
    r = go(w, "budget.plan")
    ranks = [d for d in r["ranking"] if not d["blocked"]]
    assert len(ranks) >= 2 and ranks[0]["score"] > ranks[1]["score"]
    assert r["selected"].startswith("compare-")
    rows = budget.registry(p)
    with patch.object(budget, "registry", return_value=rows[::-1]):
        rr = go(w, "budget.plan")
    assert rr["ranking"] == r["ranking"] and rr["cost"]["forward"] == 0
    a = go(w, "budget.execute", plan=rr["plan"])
    assert a["revision"] == before["revision"] and a["spectra"][0] != a["spectra"][1]
    assert a["cost"]["forward"] == 1 and not a["adoption"]
    go(w, "candidate.checkout", name=a["candidate"])
    new = go(w, "project.show")["document"]
    assert (
        p["requirements"] == new["requirements"]
        and p["wavelength"] == new["wavelength"]
    )
    fresh = go(w, "evaluate", fresh=True)
    assert (
        fresh["provenance"]["binding"]["response"]
        != before["provenance"]["binding"]["response"]
    )
    err = fields_check(w, fresh, new)
    old = obj(w, a["spectra"][1])
    freshdata = obj(w, fresh["response"])
    for key in ["real", "imag", "power"]:
        np.testing.assert_allclose(old[key], freshdata[key], rtol=1e-10, atol=1e-12)
    go(w, "budget.execute", "REJECTED", plan=r["plan"])
    p["budget"].update(gradients=0, forward=3, points=195)
    low = workspace(root, "limited", p, s)
    go(low, "evaluate")
    rp = go(low, "budget.plan")
    assert rp["selected"] == "crosscheck"
    check = go(low, "budget.execute", plan=rp["plan"])
    return dict(
        normal=r["ranking"],
        limited=rp["ranking"],
        limited_selection=rp["selected"],
        limited_cost=charge(check),
        reverse_identical=True,
        model=dict(
            old=a["old"],
            new=a["new"],
            selected=a["action"],
            before=a["before"],
            after=a["after"],
            cost=charge(a),
            probe=charge(r),
            impact=a["delta_margin"],
            max_abs=err,
        ),
    )


def limits(root, s):
    rows = []
    for rem in (0, -1):
        p = sample("unknown")
        n = p["wavelength"]["points"]
        p["budget"].update(gradients=0, actions=2, forward=3, points=n * 3 + rem)
        w = workspace(root, "limit" + str(rem), p, s)
        go(w, "evaluate")
        r = go(w, "budget.plan")
        assert all(z["impact"] is None for z in r["ranking"])
        assert any(z["blocked"] == "UNKNOWN_CONDITIONS" for z in r["ranking"])
        if rem == 0:
            a = go(w, "budget.execute", plan=r["plan"])
            assert a["remaining"]["points"] == 0 and a["cost"]["forward"] == 2
        else:
            assert r["selected"] is None
            with patch.object(
                s, "compute", side_effect=AssertionError("must not run")
            ) as f:
                a = go(
                    w,
                    "budget.execute",
                    "BUDGET_EXHAUSTED",
                    plan=r["plan"],
                    action="crosscheck",
                )
                assert not f.called and not a["cost"]["forward"]
        assert go(w, "budget.plan")["selected"] is None
        rows.append(
            dict(
                limit=p["budget"],
                remaining=a["remaining"],
                state=a["execution"],
                actual=charge(a),
                ranking=r["ranking"],
            )
        )
    w = workspace(root, "fault", sample("unknown"), s)
    go(w, "evaluate")
    r = go(w, "budget.plan")

    def fail(*args):
        ref(*args)
        raise RuntimeError("AFTER_REAL_REFERENCE")

    with patch.object(numerics, "ref", side_effect=fail):
        failed = go(w, "budget.execute", "FAILED", plan=r["plan"], action="crosscheck")
    assert "AFTER_REAL_REFERENCE" in failed["error"] and failed["cost"]["forward"] == 2
    retry = go(w, "budget.execute", plan=r["plan"], action="crosscheck")
    assert retry["cost"]["forward"] == 2 and spent(w)["forward"] == 5
    return dict(
        cases=rows,
        failure=failed["error"],
        failed_charge=charge(failed),
        retry=charge(retry),
        spent=spent(w),
    )


def interrupted(path):
    from pic_models.r3 import network

    real = network.evaluate

    def stop(*a, **kw):
        real(*a, **kw)
        os._exit(73)

    with patch.object(network, "evaluate", side_effect=stop):
        Workbench(path).call("evaluate", fresh=True)
    raise RuntimeError("no controlled exit")


def recovery(root, s):
    w = workspace(root, "restart", sample("mzi"), s)
    first = go(w, "evaluate")
    go(w, "candidate.save", name="start")
    proc = subprocess.run(
        [sys.executable, "-I", __file__, "--interrupt", str(w.path)], timeout=120
    )
    assert proc.returncode == 73
    assert go(w, "task.status", "REJECTED")["error"] == "RESUME_REQUIRED"
    path = w.path / "objects" / (first["response"] + ".json")
    original = path.read_bytes()
    try:
        path.write_text("{}")
        bad = go(w, "task.resume", "REJECTED")
        assert (
            "OBJECT_INTEGRITY" in bad["error"] and (w.path / "pending.json").is_file()
        )
    finally:
        path.write_bytes(original)
    resumed = go(w, "task.resume")
    assert resumed["spent"]["forward"] == 2
    event = obj(w, resumed["last"][0]["event"])
    assert (
        event["execution"] == "INTERRUPTED"
        and event["consumption"] == "RESERVED_UNKNOWN"
    )
    cached = go(w, "evaluate")
    assert cached["response"] == first["response"] and not cached["cost"]["forward"]
    new = go(w, "evaluate", fresh=True)
    assert new["cost"]["forward"] == 1
    results = [go(w, "verify") for _ in range(2)]
    assert all(
        z["cost"]["forward"] > 0 and z["revision"] == first["revision"] for z in results
    )
    for z in results:
        report = obj(w, z["verification"])
        assert report["binding"] == first["provenance"]["binding"]
    r = go(w, "task.resume")
    assert r["spent"]["forward"] == 3 + sum(z["cost"]["forward"] for z in results)
    return dict(
        exit=proc.returncode,
        altered=bad["error"],
        status=event["execution"],
        reserved=event["cost"]["conservative_reservation"],
        reuse=charge(cached),
        retry=charge(new),
        verify=[charge(z) for z in results],
        audit=r["audit"],
    )


def boundaries(root, s):
    events = {}
    p = sample("ring")
    for name, fields in [
        ("topology", dict(template="mesh")),
        ("mode", dict(mode="TM")),
        ("port", dict(output="out0")),
        ("plane", dict(plane="other")),
        ("fields", dict(undocumented=True)),
        ("band", dict(wavelength=dict(p["wavelength"], stop_nm=1581))),
        ("unit", dict(wavelength=dict(p["wavelength"], unit="um"))),
        ("kind", dict(instances=[dict(id="loop", model="AdanW_MZI1.A0")])),
        (
            "risk",
            dict(
                instances=[
                    dict(
                        id="loop",
                        model=dict(
                            version="pic-models/3",
                            card=dict(
                                CAT["IME_die6_418.A0"]["card"], a=1.0, t=0.999999999999
                            ),
                        ),
                    )
                ]
            ),
        ),
    ]:
        w = Workbench(root / ("bad-" + name), session=s)
        e = go(w, "project.import", "REJECTED", document=dict(p, **fields))
        assert e["cost"]["forward"] == 0 and e["revision"] is None
        events[name] = e["error"]
        if name == "risk":
            assert e["numerical_status"] == "NUMERICAL_RISK"
    w = workspace(root, "atomic", p, s)
    a = go(w, "project.show")
    for name, key, value, unit in [
        ("unknown", "loop.ng", 4.2, "1"),
        ("voltage", "loop.trim", 1, "V"),
        ("bounds", "loop.trim", 6, "rad"),
        ("invalid", "minimum", 1.1, "normalized"),
    ]:
        e = go(w, "project.update", "REJECTED", key=key, value=value, unit=unit)
        assert e["revision"] == a["revision"] and go(w, "project.show")["document"] == p
        events[name] = e["error"]
    go(w, "study.sensitivity", "REJECTED", parameters=["loop.length_um"])
    assert spent(w)["forward"] == 0
    return events


def run(root):
    verify_inputs()
    root.mkdir(parents=True, exist_ok=False)
    s = EvaluationSession()
    data = {}
    for name, fn in [
        ("F2", changes),
        ("F3", scheduling),
        ("F4", limits),
        ("F7", recovery),
        ("F8", boundaries),
    ]:
        result = fn(root, s)
        data[name] = result
        save(root / "boundary.json", data)
        print(name, "PASS", flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", type=Path)
    group.add_argument("--interrupt", type=Path)
    a = cli.parse_args()
    if a.interrupt:
        interrupted(a.interrupt)
    else:
        run(a.out)
