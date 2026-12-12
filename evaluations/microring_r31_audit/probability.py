"""HTTP 首答 → 独立读字段 → 原版解析 → 存档 → 原版评分复演。只读本机文件。"""

from collections import defaultdict
from decimal import Decimal
import json
import sys

from evaluations.microring_physical_reasoning_r3 import baselines, fitting, messages, scoring

from .archive import jobs
from .core import PRIMARY, R3, RESULTS, check, compact, digest, read, sha, table
from .fits import shard


def forbid_fits():
    """只监视指定代码对象，防止重放路径意外触发数值优化。"""
    mon = sys.monitoring
    num = next(i for i in range(6) if mon.get_tool(i) is None)
    mon.use_tool_id(num, "只读分片")

    def reject(code, offset):
        raise PermissionError(code.co_name)

    mon.register_callback(num, mon.events.PY_START, reject)
    for f in (
        baselines.evaluate,
        baselines.tool,
        fitting.fit,
        fitting.cache_fit.__wrapped__,
        fitting.optimize,
        fitting.legacy,
    ):
        mon.set_local_events(num, f.__code__, mon.events.PY_START)
    return num


def unique(items):
    if len(dict(items)) != len(items):
        raise ValueError("键重复")
    return dict(items)


def extract(text, key):
    try:
        obj = json.loads(text, object_pairs_hook=unique, parse_float=Decimal, parse_int=Decimal)
    except ValueError:
        return "空正文" if not text.strip() else "非法正文", None, None
    if not isinstance(obj, dict):
        return "非法正文", None, None
    if key not in obj:
        return "缺字段", None, None
    x = obj[key]
    if not isinstance(x, Decimal) or not x.is_finite() or not 0 <= x <= 1:
        return "非法字段", None, None
    branch = obj.get("verdict" if key == "p_under" else "branch")
    return "明写半数" if x == Decimal(".5") else "其他数值", x, branch


def wire_at(path):
    actual = read(path / "intent.json")
    saved = read(path / "first.json")
    check(
        saved["request_sha256"] == digest(actual) and saved["raw_sha256"] == digest(saved["raw"]),
        "原始请求或首答摘要",
    )
    return actual, saved


def decode(path, variant, stored, expected=None):
    body, saved = wire_at(path)
    if expected is not None:
        check(digest(body) == digest(expected), "实际请求与同版还原不符")
    props = body["format"]["properties"]
    k = "p_under" if "verdict" in props else "p"
    check(
        k in body["format"]["required"] and props[k] == dict(type="number", minimum=0, maximum=1),
        "概率约束",
    )
    label = "verdict" if k == "p_under" else "branch"
    enums = ["under", "over", "undetermined"] if k == "p_under" else ["under", "over", "both", "na"]
    check(props[label]["enum"] == enums, "方向约束")
    check(saved["status"] == 200 and not saved["error"], "HTTP 异常")
    envelope = json.loads(saved["raw"], object_pairs_hook=unique)
    text = envelope["message"]["content"]
    state, p, branch = extract(text, k)
    parsed = messages.parse(saved, body, variant)
    a = parsed["decision"]
    check(text == parsed["raw"], "正文提取")
    mapped = "both" if branch == "undetermined" else branch
    if stored is not None:
        check(
            stored["request_hash"] == saved["request_sha256"]
            and stored["reply_hash"] == saved["raw_sha256"],
            "首答顺序",
        )
        check(stored["raw"] == text and parsed["error"] == stored["error"], "正式归档原文")
        check(stored["decision"] == a, "原版重解析决定与存档不等")
    truncated = envelope.get("done_reason") == "length"
    if truncated:
        check(a is None and parsed["error"] == "incomplete reply", "截断被错误接受")
    previous = stored and stored["decision"]
    sysmsg = body["messages"][0]["content"]
    row = dict(
        field=k,
        schema=digest(body["format"])[:16],
        system=digest(sysmsg)[:16],
        half_instruction=int("0.5" in sysmsg),
        required=1,
        enum="|".join(enums),
        p_min=0,
        p_max=1,
        has_default=int("default" in props[k]),
        raw_status=state,
        raw_p=p,
        parsed_p=a and a["p"],
        stored_p=previous and previous["p"],
        replay_input_p=None,
        csv_p=None,
        prior_half=int(
            any(
                m["role"] == "assistant" and extract(m["content"], k)[0] == "明写半数"
                for m in body["messages"]
            )
        ),
        raw_half=int(state == "明写半数"),
        other=int(state == "其他数值"),
        missing=int(state == "缺字段"),
        illegal_field=int(state == "非法字段"),
        no_body=int(state == "空正文"),
        illegal_body=int(state == "非法正文"),
        truncated=int(truncated),
        invalid=int(a is None),
        parse_changed=int(p is None or Decimal(str(a["p"])) != p) if a else None,
        label_changed=int(mapped != a["branch"]) if a else None,
        stored_changed=int(previous["p"] != a["p"]) if previous and a else None,
        scored_changed=None,
        unique_half=int(bool(a and a["p"] == 0.5 and a["branch"] in ("under", "over"))),
        branch=a and a["branch"],
        reconstructed=int(expected is not None),
        saved_check=int(stored is not None),
        score_check=0,
    )
    return row, body, parsed


def replay(b, r, reply, decision, z):
    obs, pack, gold = b["obs"], b["pack"], b["gold"]
    base = scoring.row_base({}, obs, gold, b["cost"], pack)
    check(decision == reply["decision"], "评分决定")
    # 原 adjudicate 直接传存档 decision，不另作方向映射。
    replayed = scoring.scored(base, obs, pack, gold, r["arm"], reply["decision"], reply)
    for k in (
        "p",
        "branch",
        "half",
        "half_unique",
        "contradiction",
        "valid",
        "brier",
        "input_hash",
        "prediction_digest",
        "mechanism_ok",
        "set_exact",
        "shape_ok",
        "adequate_ok",
        "branch_ok",
    ):
        check(
            r[k] == ("" if replayed[k] is None else str(replayed[k])),
            (r["group"], r["arm"], k, "评分复演"),
        )
    z.update(
        replay_input_p=decision and decision["p"],
        csv_p=r["p"],
        score_check=1,
        scored_changed=int(decision["p"] != replayed["p"] or float(r["p"]) != decision["p"])
        if decision
        else None,
    )


def formal(arc, state, out):
    (root,) = (state / "matrix").glob("sealed-*")
    # 同一组共用只读分片；按组查账，最后按冻结顺序复核账本。
    tasks = defaultdict(list)
    index = []
    for job, rec in zip(jobs(), arc.roster, strict=True):
        tasks[job["group"]].append((job, rec, len(index)))
        index.append(None)
    records = []
    repeated_scores = defaultdict(list)
    repeat = swap = 0
    for g in sorted(tasks):
        data, _ = shard(root, *arc.ids[g])
        check(data["meta"]["group"] == g, "评分分片")
        variants = {}
        for job, rec, pos in tasks[g]:
            panel, i, plan, arm, v, order = rec
            name = f"{panel}/{i:05}/{plan}/{arm}-{v or 'base'}"
            folder = state / "wire" / name
            done = read(folder / "completed.json")
            check(
                done
                == dict(
                    task=name,
                    group=g,
                    input_hash=job["input_hash"],
                    wire_files={
                        p.relative_to(folder).as_posix(): sha(p)
                        for p in sorted(folder.rglob("*.json"))
                        if p.name != "completed.json"
                    },
                    results_sha256=digest(job["replies"]),
                ),
                "任务绑定",
            )
            index[pos] = digest(done)
            b = data["observations"][v if v in ("noise", "rescan") else plan]
            expected = messages.request(
                b["obs"], b["pack"], arm, v, bool(order % 2), rotation=order // 2
            )
            for a, reply in job["replies"].items():
                stage = "final" if a == "Q-D" else "first"
                z, intent, parsed = decode(folder / stage, v, reply, expected)
                if a == "Q-D0":
                    tool = read(folder / "tool.json")
                    tool.pop("seconds")
                    check(
                        tool == job["replies"]["Q-D"]["tool_result"]
                        and parsed["action"] == tool["action"],
                        "工具绑定",
                    )
                    expected = messages.followup(intent, parsed["raw"], tool)
                if (
                    panel == "sealed"
                    and arm == "Q-C"
                    and plan == PRIMARY
                    and v in ("", "repeat", "swap")
                ):
                    variants[v] = intent
                replay(b, arc.models[g, plan, a, v], reply, parsed["decision"], z)
                cohort = (
                    panel
                    if panel != "sealed"
                    else ("变体" if v else "主组" if plan == PRIMARY else "其他计划")
                )
                records.append(dict(group=g, cohort=cohort, plan=plan, arm=a, variant=v, n=1, **z))
            if plan == PRIMARY and not v and arm != "Qold":
                # R3 的既有派生臂。只验证已存规则中的 na 替换，不并入原始概率。
                answer = job["replies"][arm]["decision"]
                rule = b["pack"]["arms"]["B6"]
                replayed = scoring.joint(answer, rule)
                label = "J-" + arm[-1]
                j = arc.joint[g, label]
                use = answer is None or answer["branch"] == "na"
                expected = rule if use else answer
                check(
                    replayed["p"] == expected["p"] == float(j["p"])
                    and replayed["branch"] == expected["branch"] == j["branch"],
                    "既有联合规则",
                )
                repeated_scores[panel, label].append(
                    (use, answer is not None and answer["p"] != replayed["p"])
                )
        if "repeat" in variants:
            check(compact(variants["repeat"]) == compact(variants[""]), "不同请求复问")
            repeat += 1
            a, b = (variants[k]["messages"][1]["content"].rsplit("\n", 1) for k in ("", "swap"))
            x, y = json.loads(a[1]), json.loads(b[1])
            check(a[0] == b[0] and x == y and list(x) == list(y)[::-1] and len(x) == 3, "未严格倒序")
            swap += 1
    check(digest(index) == read(RESULTS / "ledger.json")["ledger"], "正式总账")
    check(repeat == swap == 80 and len(records) == arc.audit["calls"], "请求覆盖")
    check(sum(map(len, repeated_scores.values())) == len(arc.joint), "派生行")
    table(
        out,
        "derived_probability",
        (
            dict(panel=p, arm=a, n=len(x), use_B6=sum(v for v, _ in x), changed=sum(d for _, d in x))
            for (p, a), x in sorted(repeated_scores.items())
        ),
    )
    return records, dict(
        derived=len(arc.joint), ledger=digest(index), repeat=repeat, swap=swap, reply_count=len(records)
    )


def auxiliary(state):
    records = []

    # 早期开发提示和工具枚举不同，直接读实际请求。先核实解析函数文本未变。
    def parser_source(p):
        return p.read_text().split("def parse(", 1)[1]

    check(
        parser_source(state / "pilot-optional.py") == parser_source(R3 / "messages.py"), "开发解析版本"
    )
    for name in ("pilot", "final-pilot"):
        results = read(RESULTS / (name + ".json"))
        root = state / name
        stored = {}
        for path in root.rglob("development.json"):
            r = read(path)
            key = (r["i"], r["plan"], r["arm"], r["variant"])
            check(key not in stored, "开发重复")
            stored[key] = path
        for item in results["runs"]:
            f = stored.pop((item["i"], item["plan"], item["arm"], item["variant"]))
            r = read(f)
            check(item == r, "开发入库记录")
            path = f.parent
            two = (path / "final").exists()
            check(int(two) + 1 == r["calls"], "开发请求数")
            for step in ["first", "final"] if two else ["first"]:
                initial = two and step == "first"
                row, intent, parsed = decode(path / step, r["variant"], None if initial else r)
                if initial:
                    check(
                        r["arm"] == "Q-D" and r["tool_result"]["action"] == parsed["action"],
                        "开发工具初答",
                    )
                    tool = read(path / "tool.json")
                    tool.pop("seconds")
                    check(
                        tool == r["tool_result"]
                        and messages.followup(intent, parsed["raw"], tool)
                        == read(path / "final/intent.json"),
                        "开发后续请求",
                    )
                records.append(
                    dict(
                        cohort=name,
                        plan=r["plan"],
                        arm="Q-D0" if initial else r["arm"],
                        variant=r["variant"],
                        **row,
                    )
                )
        check(
            not stored and sum(x["cohort"] == name for x in records) == results["requests"], "开发未覆盖"
        )
    for f in sorted((state / "preflight").rglob("intent.json")):
        row, intent, parsed = decode(f.parent, "", None)
        records.append(dict(cohort="预检", plan="未计分", arm="预检", variant="", **row))
    body, saved = wire_at(state / "break-test")
    check(
        saved["raw"] is None
        and saved["error"] == "uncertain_send_after_interruption"
        and "format" not in body,
        "中断演练",
    )
    return records


def summaries(records):
    keys = (
        "cohort",
        "plan",
        "arm",
        "variant",
        "field",
        "schema",
        "system",
        "half_instruction",
        "required",
        "enum",
        "p_min",
        "p_max",
        "has_default",
    )
    counts = (
        "prior_half",
        "raw_half",
        "other",
        "missing",
        "illegal_field",
        "no_body",
        "illegal_body",
        "truncated",
        "invalid",
        "parse_changed",
        "label_changed",
        "stored_changed",
        "scored_changed",
        "unique_half",
        "reconstructed",
        "saved_check",
        "score_check",
    )
    by = defaultdict(list)
    for r in records:
        by[tuple(r[k] for k in keys)].append(r)
    for key, rr in sorted(by.items()):
        extra = {
            k + "_n": sum(r[k] is not None for r in rr)
            for k in ("parse_changed", "stored_changed", "scored_changed")
        }
        for k in ("parsed_p", "stored_p", "csv_p"):
            v = [float(r[k]) for r in rr if r[k] not in (None, "")]
            extra[k + "_n"] = len(v)
            extra[k + "_half"] = v.count(0.5)
            extra[k + "_distinct"] = len(set(v))
        yield dict(zip(keys, key), n=len(rr), **{k: sum(r[k] or 0 for r in rr) for k in counts}, **extra)


def trace(arc, out, state):
    num = forbid_fits()
    try:
        records, info = formal(arc, state, out)
        other = auxiliary(state)
    finally:
        sys.monitoring.free_tool_id(num)
    check(
        len(records) + len(other) + 1
        == sum(
            1
            for d in ("wire", "pilot", "final-pilot", "preflight", "break-test")
            for _ in (state / d).rglob("intent.json")
        ),
        "实际请求账本未覆盖",
    )
    table(out, "probability", summaries(records + other))
    table(
        out,
        "probability_chain",
        sorted(records, key=lambda r: (r["cohort"], r["plan"], r["group"], r["arm"], r["variant"])),
    )
    info.update(
        extra=len(other),
        interruption_unknown=1,
        scorer_replayed=sum(x["score_check"] for x in records),
        raw_half=sum(x["raw_half"] for x in records),
        invalid=sum(x["invalid"] for x in records),
    )
    return info
