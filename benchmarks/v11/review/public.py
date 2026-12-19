"""Public verification needs no private key, model service or inference journal."""

import csv
from collections import Counter
from pathlib import Path
from optobench.v1.common import digest, read, require, hash_bytes, lines
from optobench.v1.report import csv_text
from optobench.v11 import bank, metrics
from optobench.v11.core import CELLS
from ..study import sources, HERE
from .build import PLAN, FREEZE, artifacts


def old_science():
    """Original hashes stay unchanged. Package version files belong to the v1.0 checkout."""
    root = Path("benchmarks/v1")
    before = read(root / "freeze.json")
    require(
        digest(before) == "6b0a2bb298dda576630fe64991a2194286ed9967bca4c029685f4e308caa3769",
        "v1.0 freeze changed",
    )
    changes = {n for n, v in before["sources"].items() if hash_bytes(Path(n).read_bytes()) != v}
    require(changes == {"src/optobench/__init__.py", "pyproject.toml"}, "unexpected v1.0 changes")
    proof = root / "results/verification.json"
    require(
        hash_bytes(proof.read_bytes())
        == "277e10c74778614dd3da2ee0fac3fccaa06b348a83e1cd13a14719ceb22b0d26",
        "old receipt",
    )
    for name, h in read(proof)["artifacts"].items():
        require(hash_bytes((proof.parent / name).read_bytes()) == h, name)
    return len(before["sources"]) - len(changes)


def verify_hist(root, data, matched):
    file = "matched-intervals" if matched else "intervals"
    h = read(root / (file + "-hist.json"))
    labels = metrics.MODELS * 2 if matched else metrics.TOOLS
    size = 40 if matched else 320
    counter = Counter()
    for row in h:
        require(
            set(row) == {"device", "task", "variant", "size", "multiplicity", "hits"},
            "histogram fields",
        )
        require(row["size"] == (2 if row["task"] == "diagnose" else 1), "mother size")
        require(
            len(row["hits"]) == len(labels)
            and all(type(i) is int and 0 <= i <= row["size"] for i in row["hits"]),
            "paired outcomes",
        )
        for index, (n, hits) in enumerate(zip(labels, row["hits"])):
            t = "direct" if matched and index >= 3 else "tools"
            counter[n, t, row["device"], row["task"]] += hits * row["multiplicity"]
    require(sum(x["multiplicity"] for x in h) == size, "mother totals")
    for r in data["cells"]:
        n, t = r["participant"], r["track"]
        if n not in labels or (matched and t == "tools") or (not matched and t == "direct"):
            continue
        require(r["success"] == counter[n, t, r["device"], r["task"]], "cell hits vs histogram")
    if matched:
        for r in data["paired"]:
            n = r["model"]
            for t, field in (("direct", "direct_only"), ("tools", "tools_only")):
                require(
                    r["both"] + r[field] == sum(counter[n, t, d, k] for d, k in CELLS),
                    "paired margins",
                )
            require(
                sum(r[k] for k in ("both", "direct_only", "tools_only", "neither")) == r["n"] == 48,
                "paired count",
            )
    require(metrics.cluster(h, matched) == data[file], "bootstrap differs")


def verify_csv(rows, file):
    """JSON objects are stored with sorted keys. Restore the declared CSV column order."""
    content = file.read_bytes().decode("utf-8")
    fields = next(csv.reader(content.splitlines()), [])
    require(
        len(fields) == len(set(fields)) and rows and all(set(r) == set(fields) for r in rows),
        f"CSV keys {file.name}",
    )
    ordered = [{k: r[k] for k in fields} for r in rows]
    require(csv_text(ordered) == content, f"CSV disagrees with JSON {file.name}")


def public(root=HERE / "results"):
    plan = read(HERE / "freeze.json")
    require(digest(plan) == PLAN and plan["sources"] == sources(), "freeze mismatch")
    old = old_science()
    for name in bank.PUBLIC:
        qs, keys = bank.load(name)
        require(qs == lines(HERE / (name + ".jsonl")), "public input mismatch")
        require(bank.audit(qs, keys) == plan["quality"][name], "public QA")
    require(
        metrics.controls(*bank.load("dev")) == read(HERE / "development.json")["controls"],
        "dev audit",
    )
    require(len(set(read(HERE / "test-index.json"))) == 384, "test commitments")
    require(
        hash_bytes((HERE / "trace-counts.csv").read_bytes())
        == "d76c22c70caadf389566667136839d6f17dfe4a07abda09a4b49d67e190d0b06",
        "trace supplement",
    )
    proof = read(root / "verification.json")
    require(
        hash_bytes((root / "verification.json").read_bytes())
        == (HERE / "receipt.sha256").read_text().strip(),
        "receipt",
    )
    require(
        proof["origin"] == dict(freeze=FREEZE, plan=PLAN) and proof["files"] == artifacts(root),
        "published artifacts",
    )
    require(
        (proof["groups"], proof["questions"], proof["models"], proof["scored"])
        == (320, 384, 1296, 2448),
        "denominators",
    )
    data = read(root / "summary.json")
    for name, rows in data.items():
        verify_csv(rows, root / (name + ".csv"))
    require(
        len(data["cells"]) == 54 and len(data["overall"]) == 9 and len(data["variants"]) == 108,
        "tables",
    )
    calls = 0
    for stage, rec in zip(plan["stages"], proof["stages"], strict=True):
        require(all(stage[k] == rec[k] for k in ("name", "track", "n", "order")), "schedule")
        n, t = stage["name"], stage["track"]

        def get(name):
            return [r for r in data[name] if (r["participant"], r["track"]) == (n, t)]

        cells = get("cells")
        (overall,) = get("overall")
        calls += overall["calls"]
        require({(c["device"], c["task"]) for c in cells} == set(CELLS), "missing cell")
        require(
            overall["n"] == stage["n"] and sum(c["n"] for c in cells) == overall["n"],
            "missing questions",
        )
        for r in [overall, *cells, *get("variants")]:
            require(
                0 <= r["success"] <= r["valid"] <= r["n"] and r["rate"] == r["success"] / r["n"],
                "rates",
            )
            require(r["actions"] == r["legal"] + r["errors"] <= 4 * r["n"], "actions")
            require(
                r["evaluations"] <= r["n"] * 60 and r["analytic"] <= 4 * r["n"], "resource limits"
            )
            require(r["calls"] <= r["n"] * (5 if t == "tools" else 1), "generations")
        for k in metrics.COUNTS:
            require(abs(sum(r[k] for r in cells) - overall[k]) <= 1e-6, "cost mismatch " + k)
        for c in cells:
            variants = [
                r for r in get("variants") if (c["device"], c["task"]) == (r["device"], r["task"])
            ]
            require(
                len(variants) == 2 and all(r["n"] == stage["n"] // 12 for r in variants),
                "variant counts",
            )
            require(sum(r["success"] for r in variants) == c["success"], "variant success")
    obs = {(r["participant"], r["device"], r["task"]): r for r in data["paths"]}
    require(len(obs) == len(data["paths"]) == 30, "execution paths")
    for c in data["cells"]:
        if c["track"] != "tools" or c["participant"] == "G":
            continue
        r = obs[c["participant"], c["device"], c["task"]]
        parts = [
            r[key]
            for key in (
                "passed",
                "no_action",
                "no_legal",
                "no_passing_proposal",
                "offered_invalid",
                "offered_wrong",
            )
        ]
        require(
            all(type(v) is int and v >= 0 for v in parts)
            and sum(parts) == r["n"] == c["n"]
            and r["passed"] == c["success"]
            and r["offered_wrong"] == c["interpretation"]
            and r["offered_invalid"] <= c["n"] - c["valid"],
            "failed path partition",
        )
    counts = proof["budget"]["counts"]
    for phase, number in counts.items():
        require(sum(proof["budget"]["states"][phase].values()) == number, "transport")
    timer = proof["budget"]["timings"]["official"]
    require(
        abs(sum(o["seconds"] for o in data["overall"]) - timer["wall_us"] / 1e6) < 1e-5, "timings"
    )
    require(
        counts["official"] == calls
        and all(counts[k] <= v for k, v in plan["caps"].items())
        and sum(counts.values()) == proof["budget"]["total"] <= plan["total"],
        "budget",
    )
    for matched in (False, True):
        verify_hist(root, data, matched)
    demo = {q["id"]: q for q in lines(HERE / "demo.jsonl")}
    examples = read(root / "examples.json")
    require(
        len(examples) == 24 and {c["question"]["id"] for c in examples} == set(demo),
        "non-demo example",
    )
    for item in examples:
        q = item["question"]
        require(q == bank_offer(demo[q["id"]]), "display input")
    print(
        f"公开核验通过。v1.0 科学文件 {old} 项与原档一致。v1.1 有 320 母组、384 题、1296 模型会话、{calls} 次正式生成。"
    )
    print(
        "已核对题单承诺、表格、成本、配对边际和两组 10000 次聚类区间。未在公开模式读取封存题与首答。"
    )


def bank_offer(q):
    from optobench.v11.core import packet

    return packet(q, "tools")
