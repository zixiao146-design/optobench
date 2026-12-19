"""Recount the public v1 release with the standard library. Optional offline curator replay."""

import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from math import isfinite
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "benchmarks/v1"
OUT = BENCH / "results"
FREEZE = "6be8e21fce146ad41930dd87558db1ff87a23ac6"
PLAN = "6b0a2bb298dda576630fe64991a2194286ed9967bca4c029685f4e308caa3769"
RECEIPT = "277e10c74778614dd3da2ee0fac3fccaa06b348a83e1cd13a14719ceb22b0d26"
TRACKS = ("direct", "tools")
CELLS = {
    ("ring", "predict"): ("through", "field"),
    ("ring", "diagnose"): ("branch", "mechanism"),
    ("ring", "design"): ("notch", "complex_target"),
    ("mzi", "predict"): ("ports", "field"),
    ("mzi", "diagnose"): ("phase", "imbalance"),
    ("mzi", "design"): ("routing", "complex_target"),
}
# unique, identical at the measured coordinates, unresolved at finite precision
LEVELS = {v: (8, 16, 8) for v in ("branch", "phase", "imbalance")}
LEVELS["mechanism"] = (16, 0, 16)
COST = ("calls", "tools", "evaluations", "solves", "prompt_tokens", "output_tokens", "seconds")
FLAGS = ("valid", "success", "visible_pass", "abstain", "feasible", "unsupported")
FILES = {
    "summary.csv",
    "summary.json",
    "breakdown.csv",
    "cases.json",
    "scores.csv",
    "index.html",
    "overall.csv",
    "paired.csv",
}


def check(ok, label):
    if not ok:
        raise ValueError(f"核验失败 {label}")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def encoded(value):
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def digest(value):
    return sha256(encoded(value).encode()).hexdigest()


def csv_rows(name):
    with (OUT / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def frozen_inputs():
    plan = read(BENCH / "freeze.json")
    check(digest(plan) == PLAN, "冻结计划")
    for name, expected in plan["sources"].items():
        check(sha256((ROOT / name).read_bytes()).hexdigest() == expected, name)
    splits = read(BENCH / "splits.json")
    used = set()
    for suite, n in (("demo", 12), ("dev", 192)):
        q = [
            json.loads(s)
            for s in (BENCH / f"{suite}.jsonl").read_text(encoding="utf-8").splitlines()
        ]
        check(len(q) == n and digest(q) == splits["splits"][suite]["inputs"], suite)
        for row in q:
            check(row["id"] not in used, "公开组重复")
            used.add(row["id"])
    commitments = read(BENCH / "test-index.json")
    check(len(commitments) == len(set(commitments)) == 384, "封存题面摘要")
    return plan, splits, used


def check_row(r, model):
    for key in (*FLAGS, *COST, "rmse", "validation_rmse"):
        if not r[key]:
            r[key] = None
            continue
        value = float(r[key]) if key in ("seconds", "rmse", "validation_rmse") else int(r[key])
        check(isfinite(value) and value >= 0 and (key not in FLAGS or value <= 1), key)
        r[key] = value
    check(r["success"] == int(r["reason"] == "ok") <= r["valid"], "有效性与得分")
    check(r["tools"] <= (4 if r["track"] == "tools" else 0), "工具上限")
    check(r["calls"] == (1 + r["tools"] if model else 0), "生成与工具计费")
    if not r["valid"]:
        return
    if r["task"] == "predict":
        check(r["success"] == (r["rmse"] <= 0.02), "预测门槛")
    elif r["task"] == "design":
        check(
            r["success"] == (r["feasible"] and max(r["rmse"], r["validation_rmse"]) <= 0.02),
            "设计门槛",
        )
        if r["feasible"]:
            check(r["visible_pass"] == (r["rmse"] <= 0.02), "可见点门槛")


def recount(rows):
    n = len(rows)
    obj = dict(n=n)
    for k in (*FLAGS, *COST):
        obj[k] = round(sum(0 if r[k] is None else r[k] for r in rows), 6)
    obj.update(rate=obj["success"] / n, valid_rate=obj["valid"] / n)
    for key, denom in (("rmse", "error_n"), ("validation_rmse", "validation_n")):
        vals = [r[key] for r in rows if r[key] is not None]
        obj[denom] = len(vals)
        obj[key] = sum(vals) / len(vals) if vals else None
    obj["failure_counts"] = encoded(dict(Counter(r["reason"] for r in rows if not r["success"])))
    # The released rows withhold individual evidence labels. Use the frozen stratum sizes.
    counts = Counter(r["variant"] for r in rows if r["task"] == "diagnose")
    check(all(v == 32 for v in counts.values()), "诊断层题量")
    obj["nonunique"] = sum(sum(LEVELS[k][1:]) for k in counts)
    return obj


def compare(row, expected, label):
    for k, v in expected.items():
        got = row[k]
        if isinstance(v, float):
            ok = abs(float(got) - v) <= 1e-9
        else:
            ok = got == v or got == ("" if v is None else str(v))
        check(ok, f"{label} {k} {got!r} / {v!r}")


def check_units(groups, name, keys):
    table = read(OUT / name) if name.endswith(".json") else csv_rows(name)
    by_key = {tuple(row[k] for k in keys): row for row in table}
    check(len(by_key) == len(table) and groups.keys() == by_key.keys(), name)
    for key, rows in groups.items():
        compare(by_key[key], recount(rows), (name, key))


def check_strata(variants):
    table = csv_rows("breakdown.csv")
    remaining = {
        (r["participant"], r["track"], r["device"], r["task"], r["variant"], r["evidence"]): r
        for r in table
    }
    check(len(table) == len(remaining), "分层重复")
    for key, rows in variants.items():
        total = remaining.pop((*key, "all"))
        compare(total, recount(rows), key)
        if key[-2] != "diagnose":
            continue
        sub = []
        for level, n in zip(("unique", "equivalent", "insufficient"), LEVELS[key[-1]], strict=True):
            if n:
                r = remaining.pop((*key, level))
                compare(
                    r,
                    dict(
                        n=n,
                        nonunique=0 if level == "unique" else n,
                        valid_rate=int(r["valid"]) / n,
                        rate=int(r["success"]) / n,
                    ),
                    key,
                )
                sub.append(r)
        for k in (*FLAGS, *COST[:-1]):
            check(sum(int(r[k]) for r in sub) == int(total[k]), (key, k))
    check(not remaining, "多余分层")


def paired(matched):
    table = csv_rows("paired.csv")
    remaining = {(r["participant"], r["device"], r["task"]): r for r in table}
    check(len(remaining) == len(table), "重复配对")
    for (name, d, t), tracks in matched.items():
        a, b = (tracks[k] for k in TRACKS)
        check(a.keys() == b.keys(), "两赛道未对齐")
        c = Counter((a[i], b[i]) for i in a)
        compare(
            remaining.pop((name, d, t)),
            dict(
                n=len(a),
                both=c[1, 1],
                tools_only=c[0, 1],
                direct_only=c[1, 0],
                neither=c[0, 0],
                delta=(c[0, 1] - c[1, 0]) / len(a),
            ),
            (name, d, t),
        )
    check(not remaining, "多余配对")


def public():
    plan, splits, seen = frozen_inputs()
    check(sha256((OUT / "verification.json").read_bytes()).hexdigest() == RECEIPT, "正式收据")
    proof = read(OUT / "verification.json")
    check(proof["origin"] == dict(freeze=FREEZE, plan=PLAN), "首次发送前的冻结承诺")
    check(proof["seed_commitment"] == splits["seed_commitment"], "种子承诺")
    check(set(proof["artifacts"]) == FILES, "产物清单")
    for name, expected in proof["artifacts"].items():
        check(sha256((OUT / name).read_bytes()).hexdigest() == expected, name)

    models = {k: v["name"] for k, v in plan["models"].items()}
    ids = {}
    groups, units, variants = defaultdict(list), defaultdict(list), defaultdict(list)
    pairs = defaultdict(lambda: defaultdict(dict))
    rows = csv_rows("scores.csv")
    check(len(rows) == proof["sessions"] + proof["numeric_sessions"] == 3840, "正式分母")
    for r in rows:
        name, track, d, t, v, i = (
            r[k] for k in ("participant", "track", "device", "task", "variant", "id")
        )
        check(track in TRACKS and v in CELLS[d, t] and i not in seen, "题组或跨集冲突")
        check(ids.setdefault(i, (d, t, v)) == (d, t, v), "分层错位")
        check_row(r, name in models.values())
        groups[name, track].append(r)
        units[name, track, d, t].append(r)
        variants[name, track, d, t, v].append(r)
        for key in ((name, d, t), (name, "all", "all")):
            check(i not in pairs[key][track], "组内重复")
            pairs[key][track][i] = r["success"]
    check(
        len(ids) == 384 and len(variants) == 120 and all(len(v) == 32 for v in variants.values()),
        "每格两型各 32 题",
    )
    calls = 0
    for stage, got in zip(plan["scheduled"], proof["stages"], strict=True):
        key, track = stage["key"], stage["track"]
        stage_rows = groups[models.get(key, key), track]
        check(got["key"] == key and got["track"] == track, "排程")
        check(len(stage_rows) == stage["n"] == got["n"], "分母")
        check(digest([r["id"] for r in stage_rows]) == plan["order"], "同题顺序")
        check(sum(r["calls"] for r in stage_rows) == got["calls"], "请求计费")
        calls += got["calls"]
        if key in models:
            m = plan["models"][key]
            check(
                any(
                    x["digest"] == m["digest"] and x["context_length"] == plan["options"]["num_ctx"]
                    for x in got["loaded"]
                ),
                "模型驻留记录",
            )
    check(proof["sessions"] == plan["sessions"] == 2304 and len(groups) == 10, "会话数")
    check(calls == proof["requests"] <= plan["formal_ceiling"], "正式预算")
    check(calls + plan["gen_preflight"] == proof["total_calls"] <= plan["gen_limit"], "总预算")
    check_units(groups, "overall.csv", ["participant", "track"])
    for name in ("summary.csv", "summary.json"):
        check_units(units, name, ["participant", "track", "device", "task"])
    check_strata(variants)
    paired(pairs)
    cases = read(OUT / "cases.json")
    check(
        len(cases) == 6
        and {(c["question"]["device"], c["question"]["task"]) for c in cases} == CELLS.keys(),
        "演示缺格",
    )
    demo = {
        json.loads(x)["id"]: json.loads(x)
        for x in (BENCH / "demo.jsonl").read_text(encoding="utf-8").splitlines()
    }
    for case in cases:
        q = case["question"]
        check(
            q == dict(demo[q["id"]], allowed_tools=[], budget=0) and case["score"]["success"],
            "展示题来源",
        )
    print(
        f"公开核验通过　{len(ids)} 个独立测试组，{len(rows)} 行，{len(units)} 格，{calls} 次正式生成"
    )
    print("已核对冻结文件、归档摘要、同题四格表和成本。逐题真值与原始响应需裁判侧复评。")


def full():
    root = Path(os.environ.get("OPTOBENCH_V1_STUDY", ROOT / ".optobench-private/v1")).resolve()
    check(
        all((root / n).is_dir() for n in ("bank", "official", "showcase")),
        "缺少本地 bank、official 或 showcase，公开包请使用默认核验",
    )
    os.environ["OPTOBENCH_V1_STUDY"] = str(root)
    os.environ["OPTOBENCH_V1_BANK"] = str(root / "bank")
    os.chdir(ROOT)
    sys.path[:0] = [str(ROOT), str(ROOT / "src")]
    sys.dont_write_bytecode = True

    def offline(event, args):
        if event.startswith(("socket.", "urllib.")) or event == "subprocess.Popen":
            raise RuntimeError("离线复评遇到外部请求")

    sys.addaudithook(offline)
    from benchmarks.v1.study import review

    with tempfile.TemporaryDirectory(prefix="optobench-review-") as tmp:
        out = Path(tmp) / "replay"
        review(out)
        check({p.name for p in out.iterdir()} == FILES | {"verification.json"}, "复评目录")
        for f in out.iterdir():
            check(f.read_bytes() == (OUT / f.name).read_bytes(), f.name)
    print("完整复评通过　9 份产物含收据逐字节一致，未发送生成请求。")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--full", action="store_true", help="使用本地只读裁判档案复评")
    opts = p.parse_args()
    try:
        public()
        if opts.full:
            full()
    except (OSError, ValueError, KeyError, RuntimeError, TypeError) as exc:
        p.error(str(exc))
