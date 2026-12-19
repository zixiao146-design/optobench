"""Static reports. Public study pages only receive aggregate tables and demo traces."""

from html import escape
import json
from ..v1.report import html as v1_html, csv_text
from ..v1.common import lines, read, write, digest, require
from .core import CELLS
from .metrics import table

LABEL = {
    "qwen": "Qwen",
    "gemma": "Gemma 3",
    "llama": "Llama 3.2",
    "B0": "B0 默认",
    "B1": "B1 确定性",
    "G": "G 裁判参考",
    "predict": "预测",
    "diagnose": "诊断",
    "design": "设计",
    "mzi": "MZI",
    "ring": "微环",
    "tools": "工具",
    "direct": "直接",
}


def name(v):
    return escape(LABEL.get(v, v))


def capture(folder, rows, public=False):
    if public:
        require(read(folder / "run.json")["suite"] == "demo", "demo required")
    cases = []
    for q, r in zip(lines(folder / "questions.jsonl"), rows, strict=True):
        require(q["id"] == r["id"], "order")
        z = read(folder / "sessions" / q["id"] / "first.json")
        steps = [
            dict(call=s["text"], result=s.get("response")) for s in z["steps"] if "response" in s
        ]
        cases.append(
            dict(
                question=q,
                steps=steps,
                answer=z["final"],
                status=z["failure"] or r["reason"],
                score={
                    k: r[k]
                    for k in (
                        "participant",
                        "track",
                        "valid",
                        "success",
                        "reason",
                        "rmse",
                        "held",
                        "level",
                        "feasible",
                    )
                },
            )
        )
    return cases


def html(units, totals, cases, title, pairs=(), private=False):
    base = v1_html([], [], "").split("<style>")[1].split("</style>")[0]
    buf = [
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>OptoBench 1.1 · 求解器</title><style>',
        base,
        """header{background:#113347} h2{margin:28px 0 10px} h1{line-height:1.3}p{max-width:90ch}section{padding:12px}
    td,th{font-size:14px}th{text-align:center}.map td{text-align:center}.map th:first-child,.map td:first-child{text-align:left}
    .map td strong{font-size:18px;display:block}.map td span{font-size:13px}small{letter-spacing:.04em}
    details{padding:14px 18px}.path{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(280px,100%),1fr));gap:12px}.path div{min-width:0}
    pre{font:13px/1.5 ui-monospace,monospace;white-space:pre-wrap}.notice{background:#fdf3df;padding:12px}.map .ref{border-top:2px solid #95abb5}
    </style></head><body><main><header><small>OPTOBENCH 1.1　／　集成光子学　／　参数化模拟</small>""",
        f"<h1>{escape(title)}</h1><p>微环与马赫–曾德尔干涉仪 · 每格显示成功数和题面数。配对诊断的两次读数共享一个母组。所有错误均保留。</p></header>",
    ]
    if private:
        buf.append('<p class="notice">裁判专用 · 含题面与提交，禁止分发</p>')
    for track in ("tools", "direct"):
        names = sorted(
            [v for v in totals if v["track"] == track],
            key=lambda x: (x["participant"] == "G", -x["rate"], x["participant"]),
        )
        if not names:
            continue
        buf.append(f"<h2>{name(track)}赛道</h2>")
        if pairs and track == "direct":
            buf.append("<p>直接对照仅用预定的 48 题。请用下方同题表比较两种作答方式。</p>")
        buf.append(
            '<section><table class="map"><thead><tr><th>参评者</th>'
            + "".join(f"<th>{name(d)} · {name(t)}</th>" for d, t in CELLS)
            + "<th>通过</th><th>合法终答</th></tr></thead><tbody>"
        )
        for r in names:
            n = r["participant"]
            buf.append(('<tr class="ref">' if n == "G" else "<tr>") + f"<td>{name(n)}</td>")
            for d, t in CELLS:
                cell = next(
                    (
                        u
                        for u in units
                        if (u["device"], u["task"], u["participant"], u["track"])
                        == (d, t, n, track)
                    ),
                    None,
                )
                if cell:
                    buf.append(
                        f'<td style="background:rgba(31,172,146,{0.47 * cell["rate"]:.4f})"><strong>{cell["rate"]:.1%}</strong><span>{cell["success"]}/{cell["n"]}</span></td>'
                    )
                else:
                    buf.append("<td>—</td>")
            buf.append(
                f"<td><strong>{r['rate']:.1%}</strong>{r['success']}/{r['n']}</td><td>{r['valid']}/{r['n']}</td></tr>"
            )
        buf.append("</tbody></table></section>")
    if pairs:
        buf.append(
            "<h2>限定 48 题的同题比较</h2><section><table><tr><th>模型</th><th>同对</th><th>仅工具</th><th>仅直接</th><th>同错</th><th>净变化</th></tr>"
        )
        for r in pairs:
            buf.append(
                f"<tr><td>{name(r['model'])}</td><td>{r['both']}</td><td>{r['tools_only']}</td><td>{r['direct_only']}</td><td>{r['neither']}</td><td>{(r['tools_only'] - r['direct_only']) / r['n']:+.1%}</td></tr>"
            )
        buf.append(
            "</table></section><p>B0 使用固定默认值，B1 按题配置相同工具。G 可以读取设计见证，单列校验。详细区间见 intervals.csv 和 matched-intervals.csv。</p>"
        )
    buf.append(
        "<h2>执行记录</h2><p>配置偏离和取得合格建议后仍答错的标记可以重叠。求值以候选和坐标为单位。推理时间含本机服务等待。</p><section><table><tr><th>参评者</th><th>赛道</th><th>合法调用 / 动作</th><th>配置偏离</th><th>工具执行错误</th><th>有合格建议仍答错</th><th>请求</th><th>输入 / 输出 token</th><th>求值 / 解析</th><th>推理秒</th><th>失败计数</th></tr>"
    )
    for r in totals:
        buf.append(
            f"<tr><td>{name(r['participant'])}</td><td>{name(r['track'])}</td><td>{str(r['legal']) + '/' + str(r['actions']) if r['actions'] else '—'}</td><td>{r['config_error']}</td><td>{r['execution_error']}</td><td>{r['interpretation']}</td><td>{r['calls']}</td><td>{r['prompt']} / {r['output']}</td><td>{r['evaluations']} / {r['analytic']}</td><td>{r['seconds']:.2f}</td><td>{escape(r['failures'])}</td></tr>"
        )
    buf.append("</table></section><h2>题面、调用、返回、终答和裁判</h2>")
    if pairs:
        buf.append("<p>以下仅为公开展示题的 B1 实际轨迹，和正式榜单分开。诊断配对的读数不同。</p>")

    def card(title, x):
        return (
            "<div><b>"
            + title
            + "</b><pre>"
            + escape(json.dumps(x, ensure_ascii=False, indent=2))
            + "</pre></div>"
        )

    for c in sorted(
        cases,
        key=lambda c: (
            c["question"]["device"],
            c["question"]["task"],
            c["question"]["variant"],
            str(c["question"].get("candidates")),
        ),
    ):
        q = c["question"]
        buf.append(
            f'<details><summary>{name(q["device"])} · {name(q["task"])} · {escape(q["variant"])}　{escape(q["id"])}　{escape(c["status"])}</summary><div class="path">'
            + card("题面", q)
        )
        for s in c["steps"]:
            buf.append(card("调用", s["call"]) + card("返回", s["result"]))
        buf.append(card("终答", c["answer"]) + card("裁判", c["score"]) + "</div></details>")
    return "".join(buf) + "</main></body></html>\n"


def local(folder, rows, mode):
    out = folder / "results"
    receipt = dict(first=read(folder / "complete.json"), scores=digest(rows), n=len(rows))
    if mode == "verify":
        require(
            receipt == read(out / "receipt.json")
            and digest(read(out / "scores.json")) == receipt["scores"],
            "score mismatch",
        )
    else:
        write(out / "scores.json", rows)
        write(out / "receipt.json", receipt)
        if mode != "score":
            units = table(rows, ["track", "participant", "device", "task"])
            totals = table(rows, ["track", "participant"])
            write(out / "cells.csv", csv_text(units))
            write(out / "scores.csv", csv_text(rows))
            write(
                out / "index.html",
                html(
                    units,
                    totals,
                    capture(folder, rows),
                    "可靠使用光学求解器",
                    private=read(folder / "run.json")["suite"] == "test",
                ),
            )
    print(mode, sum(r["success"] for r in rows), "/", len(rows), receipt["scores"])
