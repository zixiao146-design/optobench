"""Record actual standalone CLI calls or replay those calls using a different installed wheel."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import time
import shutil
from pic_models.r3.io import read, save, digest, append, sha
from pic_workbench.storage import get
from pic_workbench.project import engine

ROOT = Path(__file__).resolve().parents[2]
EX = ROOT / "examples/pic_workbench_r4"
A = ROOT / "artifacts/pic_workbench_r4"
LOG = A / "operations.json.gz"


def rows(out):
    fp = out / "commands.jsonl"
    return (
        [json.loads(line) for line in fp.read_bytes().splitlines()]
        if fp.exists()
        else []
    )


def at(out, name, key):
    for r in reversed(rows(out)):
        if r["workspace"] == name and key in r["result"]:
            return r["result"][key]
    raise ValueError("missing previous " + key)


def execute(out, name, args):
    assert name in ("A", "B", "C", "unknown", "stress")
    folder = out / "inputs"
    folder.mkdir(parents=True, exist_ok=True)
    argv = list(args)
    if argv[:2] == ["project", "import"]:
        path = EX / argv[2]
        assert path.parent == EX
        if not (folder / path.name).exists():
            shutil.copyfile(path, folder / path.name)
        assert sha(path) == sha(folder / path.name)
        argv[2] = "inputs/" + path.name
    for idx, s in enumerate(argv):
        if s == "@plan":
            argv[idx] = at(out, name, "plan")
        if s == "@model":
            argv[idx] = next(
                r["result"]["candidate"]
                for r in reversed(rows(out))
                if r["workspace"] == name and "child" in r["result"]
            )
    cmd = ["pic-workbench", "--work", name, "--library", "methods", *argv]
    exe = Path(sys.executable).parent / cmd[0]
    start = time.monotonic()
    proc = subprocess.run([str(exe), *cmd[1:]], cwd=out, capture_output=True)
    record = dict(
        workspace=name,
        arguments=args,
        command=cmd,
        exit=proc.returncode,
        seconds=time.monotonic() - start,
        stderr=proc.stderr.decode(),
    )
    try:
        result = json.loads(proc.stdout)
    except ValueError:
        append(out / "failed.jsonl", dict(record, stdout=proc.stdout.decode()))
        raise RuntimeError(record)
    path = Path(result.pop("record"))
    assert path.parent == out.resolve() / name / "objects"
    raw = read(path)
    assert digest(raw) == path.stem and raw["run_id"] == result["run_id"]
    log = dict(record, event=path.stem, result=raw)
    append(out / "commands.jsonl", log)
    print(
        json.dumps(
            dict(
                operation=raw["operation"],
                execution=raw["execution"],
                cost={
                    k: raw["cost"][k]
                    for k in ("actions", "forward", "gradients", "points", "hits")
                },
                remaining=raw["remaining"],
                **{
                    k: v
                    for k, v in raw.items()
                    if k
                    in "project requirements active margin numerical_status error ranking methods state before after verification verdict comparison max_ratio study change probe_run plan rows review_verdict candidate selected solver bound delta_margin new old cache match version methods scope".split()
                },
            ),
            ensure_ascii=False,
        ),
        flush=True,
    )
    return log


def projection(row):
    r = row["result"]
    fields = "operation execution numerical_status evidence_basis model_scope physical_validation requirements verdict change grid grids max_ratio active margin solver trials selected unit rows ranking action before after old new acquisition adoption delta_margin derived cache state version method match bound review_verdict reason error best_sample".split()
    value = {k: r[k] for k in fields if k in r}
    value.update(
        exit=row["exit"],
        binding=r["provenance"]["binding"],
        remaining=r["remaining"],
        costs={
            k: r["cost"][k]
            for k in [
                "actions",
                "forward",
                "gradients",
                "points",
                "hits",
                "misses",
                "sax_calls",
                "ad_calls",
                "reference",
            ]
        },
    )
    if "methods" in r:
        value["methods"] = [
            {k: v for k, v in m.items() if k != "hash"} for m in r["methods"]
        ]
    if "comparison" in r:
        value["comparison"] = [
            {k: v for k, v in m.items() if k not in ("revision", "spectrum")}
            for m in r["comparison"]
        ]
    return value


def same(a, b, path=""):
    if type(a) is float:
        assert type(b) is float and abs(a - b) <= 1e-12 + 1e-10 * abs(a), (path, a, b)
    elif isinstance(a, dict):
        assert isinstance(b, dict) and set(a) == set(b), (path, a.keys(), b.keys())
        for k in a:
            same(a[k], b[k], path + "/" + k)
    elif isinstance(a, list):
        assert isinstance(b, list) and len(a) == len(b), path
        for j, (x, y) in enumerate(zip(a, b)):
            same(x, y, path + "/" + str(j))
    else:
        assert type(a) is type(b) and a == b, (path, a, b)


def collect(out):
    log = rows(out)
    aux = {}
    workspaces = {}
    for name in sorted(set(r["workspace"] for r in log)):
        doc = get(out / name / "state.json")
        workspaces[name] = dict(
            head=doc["head"],
            used=doc["used"],
            nodes=doc["nodes"],
            candidates=doc["candidates"],
            reports=doc["reports"],
        )
        assert [entry["event"] for entry in doc["ledger"]] == [
            r["event"] for r in log if r["workspace"] == name
        ]
        for h in doc["objects"]:
            obj = read(out / name / "objects" / (h + ".json"))
            assert digest(obj) == h
            if "physical" not in obj and "run_id" not in obj:
                aux[h] = obj
    methods = [get(p) for p in sorted((out / "methods").glob("*.method.json"))]
    return dict(
        log=log,
        objects=aux,
        workspaces=workspaces,
        methods=methods,
        delivery=read(out / "design.json"),
    )


def audit(d):
    history = d["log"]
    ws = d["workspaces"]
    objects = d["objects"]

    def find(w, op):
        return [
            r["result"]
            for r in history
            if r["workspace"] == w and r["result"]["operation"] == op
        ]

    def method(w):
        return [a["methods"][0]["match"]["status"] for a in find(w, "memory.query")]

    for h, o in objects.items():
        assert digest(o) == h
    for r in history:
        event = r["result"]
        assert digest(event) == r["event"]
        if r["exit"] != 0:
            assert (
                event["execution"] == "REJECTED"
                and event["operation"] == "memory.apply"
                and r["workspace"] in ("C", "unknown", "stress", "A", "B")
            )
        else:
            assert event["execution"] == "COMPLETED"
        doc = objects[event["revision"]]["project"]
        assert digest(doc) == event["provenance"]["binding"]["document"]
        if "verification" in event and event["verification"] != "NOT_COMPUTED":
            v = objects[event["verification"]]
            assert (
                v["revision"] == event["revision"]
                and v["binding"] == event["provenance"]["binding"]
            )
            assert v["max_ratio"] <= 1 and v["verdict"] == event["verdict"]
    for w, summary in ws.items():
        for k, v in summary["used"].items():
            assert v == sum(
                r["result"]["cost"][k] for r in history if r["workspace"] == w
            )
    a = find("A", "evaluate")
    v = find("A", "verify")[-1]
    assert a[0]["requirements"]["status"] == "NOT_MET" and find("A", "project.update")
    assert (
        len(a) >= 2
        and v["verdict"] == "MET"
        and v["revision"] == ws["A"]["candidates"]["final"]
    )
    assert (
        objects[v["revision"]]["project"] == d["delivery"]
        and d["delivery"]["requirements"] == read(EX / "A.json")["requirements"]
    )
    assert find("A", "candidate.compare")[-1]["delta_margin"] > 0
    assert "NEEDS_REVIEW" in method("A")
    b = find("B", "memory.apply")[0]
    assert (
        "APPLICABLE" in method("B")
        and b["verdict"] == "MET"
        and b["bound"] == read(EX / "B.json")["control"]["id"]
    )
    assert b["selected"] != d["delivery"]["control"]["value"]
    assert "CONDITIONAL" in method("unknown") and "INAPPLICABLE" in method("C")
    assert (
        find("C", "memory.apply")[0]["execution"]
        == find("unknown", "memory.apply")[0]["execution"]
        == "REJECTED"
    )
    assert (
        find("C", "study.optimize")
        and find("C", "verify")[-1]["numerical_status"] == "OK"
    )
    assert find("stress", "memory.review")[-1]["state"] == "SUSPENDED"
    assert "SUSPENDED" in method("B")
    assert len(d["methods"]) == 1
    for idx, m in enumerate(d["methods"][0]):
        assert m["version"] == idx + 1 and m["parent"] == (
            digest(d["methods"][0][idx - 1]) if idx else None
        )
        assert objects[m["origin"]["reports"]["verify"]]["verdict"] == "MET"
    assert d["methods"][0][-1]["counterexamples"]
    return dict(
        commands=len(history),
        refusals=sum(r["exit"] != 0 for r in history),
        initial=a[0]["requirements"]["minimum"]["value"],
        final=v["requirements"]["minimum"]["value"],
        B=b["verdict"],
        C=find("C", "verify")[-1]["verdict"],
        memory="SUSPENDED",
        costs={k: v["used"] for k, v in ws.items()},
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path)
    cli.add_argument(
        "--mode", choices=["call", "archive", "replay", "check"], default="call"
    )
    cli.add_argument("args", nargs=argparse.REMAINDER)
    a = cli.parse_args()
    frozen = read(A / "freeze.json")
    assert digest(engine()) == frozen["implementation"]
    for k, h in frozen["files"].items():
        assert sha(ROOT / k) == h, k
    out = a.out
    if a.mode == "call":
        return execute(out, a.args[0], a.args[1:])["exit"]
    if a.mode == "archive":
        data = collect(out)
        print(audit(data))
        save(LOG, data, exclusive=True)
    else:
        data = read(LOG)
        print(audit(data))
        if a.mode == "replay":
            out.mkdir(parents=True, exist_ok=False)
            for row in data["log"]:
                new = execute(out, row["workspace"], row["arguments"])
                same(projection(row), projection(new))
            replay = collect(out)
            summary = audit(replay)
            same(audit(data), summary)
            same(data["delivery"], replay["delivery"])
            save(
                out / "replay.json",
                dict(summary, comparison="PASS", operations_sha256=sha(LOG)),
            )
            print("REPLAY PASS", summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
