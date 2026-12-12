"""Build a retrospective casebook from immutable measurements and first replies.

No live model path. Only completed, verified wire records are replayed. Group
selection uses the original draw order, never response time, p or error magnitude.
The display subset is descriptive and must not replace any study denominator.
"""

import argparse
from collections import defaultdict
import gzip
import io
import json
from pathlib import Path

from . import matrix, physics, schedule, trial
from .common import (
    BRIDGE,
    PRIMARY,
    PLANS,
    RESULTS,
    STATE,
    compact,
    digest,
    read,
    require,
    sha,
    write,
)
from .scoring import scored

PILOT_SEED = 6381904
GOLD = (
    "kind",
    "shape",
    "visible",
    "eligible",
    "support",
    "adequate",
    "evidence",
    "direction",
    "sufficient",
    "width",
    "center",
    "extra",
)
SCORES = (
    "valid",
    "shape_ok",
    "adequate_ok",
    "mechanism_ok",
    "branch_ok",
    "rmse",
    "field_rmse",
    "alarm",
    "contradiction",
    "half_unique",
    "unsupported",
    "unsupported_mechanism",
    "joint_conflict",
    "logical_conflict",
    "prediction_digest",
    "set_exact",
)


def present(data, panel, plan, replies, code):
    """Whitelist reader-facing arrays and post-hoc judgments. Omit all test readouts."""
    block = data["observations"][plan]
    obs, pack, gold = block["obs"], block["pack"], block["gold"]
    base = matrix.base_for(data, panel, plan)
    results = []

    def add(label, decision, info=None):
        r = scored(base, obs, pack, gold, label, decision, info)
        arm = dict(
            name=label,
            raw=None,
            decision=decision,
            scores={k: r[k] for k in SCORES},
            failures=r["flags"].split("|") if r["flags"] else [],
            seconds=None,
        )
        if info:
            arm.update(
                raw=info["raw"],
                seconds=r["seconds"],
                tokens=[r["prompt_tokens"], r["output_tokens"]],
                action=info["action"],
                tool_result=info.get("tool_result"),
                error=info["error"],
                calls=r["calls"],
                tools=r["tools"],
                tool_seconds=r["tool_seconds"],
                request_hash=info["request_hash"],
                reply_hash=info["reply_hash"],
            )
        results.append(arm)

    for name, decision in pack["arms"].items():
        add(name, decision)
    if plan == "M7-1025":
        add("B7", pack["arms"]["B6"])
    for name, reply in replies.items():
        add(name, reply["decision"], reply)
    require(len(set(x["name"] for x in results)) == len(results), "duplicate terminal")
    return dict(
        group=base["group"],
        panel=panel,
        plan=plan,
        stage="development" if panel == "final-pilot" else "sealed",
        purpose="仅开发错误分析，排除于正式分母"
        if panel == "final-pilot"
        else "封存后复核，禁止用于训练",
        public=obs,
        cost=block["cost"],
        candidates=pack["evidence"],
        legacy=pack["legacy"],
        order=code,
        input_hash=base["input_hash"],
        judge={k: gold[k] for k in GOLD},
        arms=results,
    )


def pilot():
    """Replay the pilot.py development sessions only, verifying the request and final record."""
    receipt = read(RESULTS / "final-pilot.json")
    records = {
        (r["i"], r["plan"], r["arm"]): r for r in receipt["runs"] if not r["variant"]
    }
    require(len(records) == 6 * 7, "incomplete final-pilot")
    for i in range(6):
        frame = physics.generate(PILOT_SEED, i)
        for plan in (BRIDGE, PRIMARY):
            b, _ = matrix.capture(frame, plan)
            replies = {}
            for arm in ("Qold",) if plan == BRIDGE else schedule.CORE:
                folder = STATE / "final-pilot" / f"{i:03}" / plan / arm
                saved = records[i, plan, arm]
                answers = trial.run(
                    folder, b["obs"], b["pack"], arm, order=i % 6, review=True
                )
                replay = dict(
                    i=i,
                    plan=plan,
                    arm=arm,
                    variant="",
                    input=digest(b["obs"]),
                    **answers[arm],
                )
                require(
                    replay == saved == read(folder / "development.json"),
                    "pilot binding changed",
                )
                replies.update(answers)
            data = {"meta": frame.metadata, "observations": {plan: b}}
            yield present(data, "final-pilot", plan, replies, i % 6)


def load_plan(root, tasks):
    """Use blind.job's read-only ledger verification, never the batch runner."""
    from .blind import job

    replies = {}
    first = None
    for rec in tasks:
        panel, _, scheme, _, variant, code = rec
        require(not variant, "unregistered display variant")
        answers, data, name, _, done = job(rec, root, review=True)
        require(name == scheme, "plan changed")
        binding = (panel, done["group"], scheme, done["input_hash"], code)
        if first is None:
            first = binding
        require(first == binding, "unpaired measurement")
        require(not replies.keys() & answers.keys(), "same arm appears twice")
        replies.update(answers)
    return present(data, panel, scheme, replies, code)


def anchor(row, first, second):
    return dict(
        group=row["group"],
        panel=row["panel"],
        plan=row["plan"],
        left=first,
        right=second,
        href=f"index.html#sim/{row['group']}/{row['plan']}/{first}/{second}",
    )


def record(index, code, label, row, names, scope, valid, matched):
    """Count events even when their first example was already selected elsewhere."""
    item = index.setdefault(code, dict(label=label, n=0, valid=0, k=0, first=None))
    if scope:
        item["n"] += 1
        item["valid"] += int(valid)
        if valid and matched:
            item["k"] += 1
            if item["first"] is None:
                item["first"] = anchor(row, *names)
                return True
    return False


def events(index, old, new):
    """Count over every core group; each category can contribute only its first case."""
    require(old["group"] == new["group"], "unmatched M0/M1")
    a, b = old["judge"], new["judge"]
    require(
        (a["eligible"], a["kind"]) == (b["eligible"], b["kind"]), "inconsistent group"
    )
    v0 = {r["name"]: r["scores"] for r in old["arms"]}
    v1 = {r["name"]: r["scores"] for r in new["arms"]}
    q0, q1 = v0["Qold"], v1["Qold"]
    r0, r1 = v0["B2"], v1["B2"]
    q_valid = q0["valid"] and q1["valid"]
    paired = q_valid and r0["valid"] and r1["valid"]
    recovered = not q0["alarm"] and q1["alarm"]
    rule = not r0["alarm"] and r1["alarm"]
    lost = q0["alarm"] and not q1["alarm"]
    eligible = b["eligible"]
    negative = b["kind"] == "single"
    selected = []

    def add(code, label, scope, valid, hit, names=("Qold", "B2")):
        if record(index, code, label, new, names, scope, valid, hit):
            selected.append(code)

    add(
        "qold_recovered",
        "可配准分裂，Qold 从未报警到报警",
        eligible,
        q_valid,
        recovered,
    )
    add(
        "newly_visible_recovered",
        "M0 不可见、M1 可见且 Qold 恢复",
        eligible and not a["visible"] and b["visible"],
        q_valid,
        recovered,
    )
    add(
        "both_improved",
        "可配准分裂，Qold 与 B2 均恢复",
        eligible,
        paired,
        recovered and rule,
    )
    add(
        "rule_only",
        "可配准分裂，仅 B2 恢复，Qold 持续漏报",
        eligible,
        paired,
        rule and not q0["alarm"] and not q1["alarm"],
    )
    add("qold_new_miss", "可配准分裂，Qold 新增漏报", eligible, q_valid, lost)
    add("qold_new_false_alarm", "真单模，Qold 新增误报", negative, q_valid, recovered)
    add(
        "qold_new_error",
        "Qold 新增漏报或真单模误报",
        eligible or negative,
        q_valid,
        (eligible and lost) or (negative and recovered),
    )
    add(
        "both_visible_missed",
        "两次均可见，Qold 两次均漏报",
        eligible and a["visible"] and b["visible"],
        q_valid,
        not q0["alarm"] and not q1["alarm"],
    )
    add(
        "qold_conflict",
        "M1 旧式接口的概率与方向冲突",
        True,
        q1["valid"],
        q1["contradiction"],
    )
    c, e, d, rule6 = (v1[k] for k in ("Q-C", "Q-E", "Q-D", "B6"))
    add(
        "probability_conflict",
        "Q-C 的概率与方向冲突",
        True,
        c["valid"],
        c["contradiction"],
        ("Q-C", "B6"),
    )
    add(
        "mechanism_error",
        "Q-C 的机制判断未通过",
        True,
        c["valid"],
        not c["mechanism_ok"],
        ("Q-C", "B6"),
    )
    add(
        "mechanisms_preserved",
        "Q-C 正确保留多解",
        len(b["support"]) > 1,
        c["valid"],
        c["set_exact"],
        ("Q-C", "B6"),
    )
    add(
        "c_only_over_e",
        "机制判断，Q-C 通过且 Q-E 未通过",
        True,
        c["valid"] and e["valid"],
        c["mechanism_ok"] and not e["mechanism_ok"],
        ("Q-C", "Q-E"),
    )
    add(
        "d_only_over_b6",
        "机制判断，Q-D 通过且 B6 未通过",
        True,
        d["valid"] and rule6["valid"],
        d["mechanism_ok"] and not rule6["mechanism_ok"],
        ("Q-D", "B6"),
    )
    add(
        "b6_only_over_d",
        "机制判断，B6 通过且 Q-D 未通过",
        True,
        d["valid"] and rule6["valid"],
        rule6["mechanism_ok"] and not d["mechanism_ok"],
        ("Q-D", "B6"),
    )
    return selected


def sealed(index):
    from .lock import config

    root = matrix.location(STATE, "sealed", matrix.key("sealed"))
    n = config()["main"]
    tasks = defaultdict(list)
    # A showcase is a post-evaluation artifact. Do not publish a mid-run sample.
    for job in schedule.roster(n):
        require(
            (STATE / "wire" / schedule.key(job) / "completed.json").is_file(),
            "incomplete study",
        )
        if not job[4]:
            tasks[job[:3]].append(job)

    def get(panel, i, plan):
        records = sorted(
            tasks[panel, i, plan], key=lambda item: schedule.CORE.index(item[3])
        )
        require(records, f"missing scheduled arm for {panel}/{plan}")
        return load_plan(root, records)

    index["main_groups"] = n
    for i in range(n):
        old = get("sealed", i, BRIDGE)
        new = get("sealed", i, PRIMARY)
        chosen = events(index["events"], old, new)
        if i < 40 or chosen:
            for row in (old, new):
                row["examples"] = chosen
                yield row
        if i < 4:
            for scheme in PLANS:
                if scheme not in (BRIDGE, PRIMARY):
                    yield get("sealed", i, scheme)
    for panel in matrix.OOD:
        for i in range(2):
            yield get(panel, i, PRIMARY)


def development(index):
    """Intentionally separate all six development groups; no training on sealed cases."""
    for row in pilot():
        row["examples"] = []
        by_flag = {}
        for arm in row["arms"]:
            if arm["name"].startswith("Q") and arm["name"] != "Q-D0":
                for code in arm["failures"]:
                    by_flag.setdefault(code, arm["name"])
        if row["plan"] == PRIMARY:
            for i in range(1, 11):
                code = f"F{i}"
                if record(
                    index["pilot_errors"],
                    code,
                    "开发 M1 组内至少一个模型终答出现 " + code,
                    row,
                    (by_flag.get(code), "B6"),
                    True,
                    True,
                    code in by_flag,
                ):
                    row["examples"].append(code)
        yield row


def put(path, content):
    if path.exists():
        require(
            path.read_bytes() == content,
            "disagreement with existing publication " + str(path),
        )
    else:
        write(path, content)


def build(out, development_only=False):
    if development_only:
        require(
            out.resolve() != RESULTS.resolve(),
            "choose a separate --out directory for the development check",
        )
    index = dict(
        version="R3/showcase-1",
        main_groups=0,
        scope="仅开发组验收"
        if development_only
        else "主组最初 40 组的 M0 与 M1，最初 4 组所有观测方案，各压力域最初 2 组，事件首例的 M0 与 M1，另列开发 6 组。",
        population="按原始组序取首例。事件 k 只计所涉终答均合法的命中，n 为筛选条件分母，valid 为其中合法可比较组数。事件可重叠，不代替全矩阵推断。",
        bridge="仅以单模不足作为报警。可配准按 R2 密谱定义，真单模另计误报。两法均按同一组的 M0 与 M1 变化配对。",
        diagnosis="除名称注明外，机制与置信度事件使用主组 M1。机制通过按 mechanism_ok。独过同时要求另一端合法且未通过。",
        development="final-pilot 的 6 组 M1，按终答错误类型取并集，同组同类型仅计一次，不计主动申请工具时的初答和额外推理模式。",
        restriction="封存题仅限研究复核，禁止用作训练。",
        events={},
        pilot_errors={},
    )
    buffer = io.BytesIO()
    seen = set()
    groups = set()
    with gzip.GzipFile(
        fileobj=buffer, filename="", mode="wb", mtime=0, compresslevel=6
    ) as stream:
        for collection in [development] if development_only else [sealed, development]:
            for row in collection(index):
                key = (row["group"], row["plan"])
                require(key not in seen, "duplicate display case")
                seen.add(key)
                groups.add(row["group"])
                stream.write((compact(row) + "\n").encode())
    path = out / "showcase.jsonl.gz"
    put(path, buffer.getvalue())
    index.update(groups=len(groups), rows=len(seen), showcase_sha256=sha(path))
    readable = json.dumps(index, ensure_ascii=False, allow_nan=False, indent=2)
    put(out / "examples.json", (readable + "\n").encode())
    print(
        compact(
            {k: index[k] for k in ("groups", "rows", "main_groups", "showcase_sha256")}
        )
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=RESULTS)
    cli.add_argument("--development-only", action="store_true")
    args = cli.parse_args()
    build(args.out, args.development_only)
