"""Offline, deterministic scores, reports and examples, without model requests."""

from collections import Counter, defaultdict
import csv
import io
from html import escape
from pathlib import Path

from .common import CELLS, TRACKS, digest, dumps, lines, read, require, write
from .runner import score

NAMES = {
    "ring": "微环",
    "mzi": "MZI",
    "predict": "分析预测",
    "diagnose": "诊断推断",
    "design": "目标设计",
    "direct": "直接作答",
    "tools": "工具辅助",
}
MEASURES = ["calls", "tools", "prompt_tokens", "output_tokens", "seconds", "evaluations", "solves"]
EXPLANATIONS = {
    (
        "ring",
        "predict",
    ): "场振幅先按往返相位相干叠加。取模平方才得到直通功率，保留实虚部还需注意共振符号。",
    (
        "ring",
        "diagnose",
    ): "在此有限候选表逐项核对所有读数。功率对交换 a 和 t 不变，只有相容的校准场等额外信息才能消除该歧义。",
    (
        "ring",
        "design",
    ): "凹陷和离共振的读数共同约束往返损耗。裁判同时检查参数边界、公开锚点和另外八个失谐点。",
    ("mzi", "predict"): "两臂分别相加和相减后取场或功率。两端功率和应为两臂场透射系数平方的平均值。",
    (
        "mzi",
        "diagnose",
    ): "比较每个候选与每个仪表读数的最大误差。互换臂幅对功率不可见，校准复场或额外相位点可以改变支持集。",
    (
        "mzi",
        "design",
    ): "平均功率和干涉项约束两臂损耗和相位。裁判验证额外相位上的整段响应，允许满足条件的多种参数。",
}


def csv_text(records):
    f = io.StringIO()
    writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
    return f.getvalue()


def summarize(rows):
    def mean(k):
        vs = [r[k] for r in rows if r[k] is not None]
        return sum(vs) / len(vs) if vs else None

    n = len(rows)
    success = sum(r["success"] for r in rows)
    valid = sum(r["valid"] for r in rows)
    return dict(
        n=n,
        success=success,
        rate=success / n,
        valid=valid,
        valid_rate=valid / n,
        **{k: round(sum(r[k] for r in rows), 6) for k in MEASURES},
        rmse=mean("rmse"),
        error_n=sum(r["rmse"] is not None for r in rows),
        validation_rmse=mean("validation_rmse"),
        validation_n=sum(r["validation_rmse"] is not None for r in rows),
        visible_pass=sum(r["visible_pass"] == 1 for r in rows),
        abstain=sum(r["abstain"] == 1 for r in rows),
        feasible=sum(r["feasible"] == 1 for r in rows),
        unsupported=sum(r["unsupported"] == 1 for r in rows),
        nonunique=sum(r["evidence"] in ("equivalent", "insufficient") for r in rows),
        failure_counts=dumps(dict(Counter(r["reason"] for r in rows if not r["success"]))),
    )


def tables(rows):
    units = []
    strata = []
    grouped = defaultdict(list)
    for r in rows:
        grouped[r["track"], r["participant"], r["device"], r["task"]].append(r)
    for (track, name, d, t), rr in sorted(grouped.items()):
        meta = dict(track=track, participant=name, device=d, task=t)
        units.append(dict(**meta, **summarize(rr)))
        for v in sorted({r["variant"] for r in rr}):
            vv = [r for r in rr if r["variant"] == v]
            for e in ["all"] + sorted({r["evidence"] for r in vv if r["evidence"]}):
                selected = [r for r in vv if e == "all" or r["evidence"] == e]
                strata.append(dict(**meta, variant=v, evidence=e, **summarize(selected)))
    return units, strata


def examples(folder):
    folder = Path(folder)
    rows = score(folder)
    qmap = {q["id"]: q for q in lines(folder / "questions.jsonl")}
    cases = []
    for d, t in CELLS:
        cell = [r for r in rows if r["device"] == d and r["task"] == t]
        if not cell:
            continue
        r = cell[0]
        a = read(folder / "sessions" / r["id"] / "complete.json")
        cases.append(
            dict(question=qmap[r["id"]], answer=a["final"], score=r, explanation=EXPLANATIONS[d, t])
        )
    return cases


def html(units, cases, title):
    buf = [
        """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>OptoBench · 集成光子学</title><style>
body{margin:0;background:#f1f5f7;color:#102e40;font:16px/1.65 system-ui,"PingFang SC",sans-serif}
main{max-width:1320px;margin:auto;padding:clamp(14px,4vw,48px)}
header{color:#dff7fa;background:#103148;padding:28px 32px;border-radius:14px}
h1{font-size:clamp(22px,3vw,36px);margin:8px 0}h2{margin-top:34px}
small{letter-spacing:.09em}section,details{background:#fff;margin:14px 0;border-radius:12px;padding:18px;overflow:auto}
table{font-size:14px;white-space:nowrap;border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
td,th{padding:9px 11px;text-align:right;border-bottom:1px solid #dfebef}
td:first-child,th:first-child{text-align:left}th{background:#eff5f6}tr:hover{background:#eefaf7}
.meter{position:relative;display:block;min-width:120px;background:#edf1f5;border-radius:5px}
.meter b{display:block;background:#8bd6c4;height:24px;border-radius:5px}
.meter span{position:absolute;inset:0 6px;color:#0c293b;font-weight:600}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f2f6fa;padding:14px}
summary{cursor:pointer;font-weight:600}a{color:#086959}
@media print{main{padding:0}table{font-size:9px}td,th{padding:3px}section{break-inside:avoid}}
</style></head><body><main><header><small>OPTOBENCH　/　V1.0　　集成光子学</small>""",
        f"<h1>{escape(title)}</h1><p>微环与马赫–曾德尔干涉仪（MZI） · 参数化模拟 · 成功数 / 全部题组</p></header>",
        "<p>无效和未答计入分母。两赛道各自比较。simple 和 numerical 为 CPU 参照，不参与模型排名。横向滚动可查看成本和失败类型。</p>",
    ]
    for track in TRACKS:
        data = [r for r in units if r["track"] == track]
        if not data:
            continue
        buf.append(f"<h2>{NAMES[track]}</h2>")
        for d in ("ring", "mzi"):
            if not any(r["device"] == d for r in data):
                continue
            buf.append(
                "<section><h3>"
                + NAMES[d]
                + "</h3><table><thead><tr>"
                + "".join(
                    f"<th>{n}</th>"
                    for n in [
                        "参评者",
                        "任务",
                        "成功",
                        "成功率",
                        "有效率",
                        "请求",
                        "工具",
                        "输入 / 输出 token",
                        "推理秒",
                        "计算点 / 解析逆解",
                        "失败计数",
                    ]
                )
                + "</tr></thead><tbody>"
            )
            for k, t in CELLS:
                for r in data:
                    if k != d or (k, t) != (r["device"], r["task"]):
                        continue
                    rate = 100 * r["rate"]
                    buf.append(f"""<tr><td>{escape(r["participant"])}</td><td>{NAMES[t]}</td>
<td>{r["success"]}/{r["n"]}</td><td><div class="meter"><b style="width:{rate:.2f}%"></b><span>{rate:.1f}%</span></div></td>
<td>{100 * r["valid_rate"]:.1f}%</td><td>{r["calls"]}</td><td>{r["tools"]}</td>
<td>{r["prompt_tokens"]} / {r["output_tokens"]}</td><td>{r["seconds"]:.2f}</td>
<td>{r["evaluations"]} / {r["solves"]}</td><td>{escape(r["failure_counts"])}</td></tr>""")
            buf.append("</tbody></table></section>")
    buf.append(
        "<h2>逐格示例</h2><p>以下为独立展示题的实际记录。展开查看公开观测、提交、误差或判据。</p>"
    )
    import json

    for case in cases:
        q = case["question"]
        s = case["score"]
        head = f"{NAMES[q['device']]} · {NAMES[q['task']]}　{escape(s['participant'])}　{escape(s['reason'])}"
        buf.append(f"<details><summary>{head}</summary><p>{case['explanation']}</p>")
        for k in ("question", "answer", "score"):
            buf.append("<pre>" + escape(json.dumps(case[k], ensure_ascii=False, indent=2)) + "</pre>")
        buf.append("</details>")
    return "".join(buf) + "</main></body></html>\n"


def publish(out, rows, cases, title):
    units, detailed = tables(rows)
    write(out / "summary.csv", csv_text(units))
    write(out / "summary.json", units)
    write(out / "breakdown.csv", csv_text(detailed))
    write(out / "scores.csv", csv_text(rows))
    write(out / "cases.json", cases)
    write(out / "index.html", html(units, cases, title))
    return units


def save_scores(folder, out):
    rows = score(folder)
    stable = dict(n=len(rows), scores=digest(rows), receipt=read(folder / "complete.json"))
    write(out / "scores.json", rows)
    write(out / "receipt.json", stable)
    return stable


def verify(folder, ref):
    rows = score(folder)
    require(
        read(ref / "receipt.json")
        == dict(n=len(rows), scores=digest(rows), receipt=read(folder / "complete.json"))
        and digest(rows) == digest(read(ref / "scores.json")),
        "independent score mismatch",
    )
    return len(rows)
