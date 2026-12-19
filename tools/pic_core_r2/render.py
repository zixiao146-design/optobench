"""Render a self-contained Chinese review page from the measured and numerical records."""

import csv
import json
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parents[2] / "artifacts/pic_core_r2"
D = OUT / "fresh/data"
M = D / "measured"
TEAL = "#007969"
GOLD = "#ab541a"
COLORS = ["#3763a1", GOLD, TEAL, "#89639b"]


def load(p):
    return json.loads(p.read_text())


def plot(x, series, ticks, lo, hi, tag, marks=()):
    """Per-bin extremes are drawn in original order, without averaging the readings."""
    x0, x1 = x[0], x[-1]

    def xp(a):
        return 64 + 800 * (a - x0) / (x1 - x0)

    def yp(a):
        return 20 + 184 * (hi - a) / (hi - lo)

    items = [
        f'<svg viewBox="0 0 900 252" role="img" aria-label="{tag}"><title>{tag}</title>'
    ]
    for n in np.linspace(lo, hi, 5):
        items.append(
            f'<path d="M64 {yp(n)}h800" stroke="#d9e1e4"/><text x="54" y="{yp(n) + 5}" text-anchor="end">{n:g}</text>'
        )
    for n in ticks:
        items.append(f'<text x="{xp(n)}" y="228" text-anchor="middle">{n:g}</text>')
    items.append('<text x="464" y="249" text-anchor="middle">波长 (nm)</text>')
    for y, col in series:
        idx = []
        for segment in np.array_split(np.arange(x.size), 800):
            idx.extend(
                sorted({segment[y[segment].argmin()], segment[y[segment].argmax()]})
            )
        line = " ".join(f"{xp(x[k]):.2f},{yp(y[k]):.2f}" for k in idx)
        items.append(
            f'<polyline fill="none" stroke="{col}" stroke-linejoin="round" stroke-width="1.25" points="{line}"/>'
        )
    for k in marks:
        items.append(
            f'<circle cx="{xp(x[k]):.2f}" cy="{yp(series[0][0][k]):.2f}" r="3.3" fill="{GOLD}"><title>{x[k]:.3f} nm</title></circle>'
        )
    return "".join(items) + "</svg>"


def comparison(rows):
    parts = [
        '<svg viewBox="0 0 900 240" role="img" aria-label="各留出器件的绝对百分误差，越小越好">'
    ]
    for n in range(6):
        x = 120 + 136 * n
        parts.append(
            f'<path d="M{x} 12v195" stroke="#dde4e6"/><text x="{x}" y="228" text-anchor="middle">{n / 10:.1f}%</text>'
        )
    for i, r in enumerate(rows):
        y = 28 + i * 39
        b, a = [r["ape_pct"][k] for k in ("B0", "A0")]
        x1 = 120 + 1360 * b
        x2 = 120 + 1360 * a
        parts.append(
            f'<text x="6" y="{y + 5}">{r["id"]}</text><path d="M{x1} {y}H{x2}" stroke="#a7babc" stroke-width="3"/>'
        )
        for x, value, color, dx, align in (
            (x1, b, TEAL, -9, "end"),
            (x2, a, GOLD, 9, "start"),
        ):
            parts.append(
                f'<circle cx="{x}" cy="{y}" r="5" fill="{color}"/><text fill="{color}" x="{x + dx}" y="{y + 5}" text-anchor="{align}">{value:.3f}%</text>'
            )
    return "".join(parts) + "</svg>"


STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f3f5f5;color:#172e3c;font:16px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1080px;margin:0 auto;padding:24px 24px 54px}a{color:#006c64;text-underline-offset:4px}nav,header,.legend,.flex{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap}
nav{padding:0 0 18px;font-size:14px}nav strong{letter-spacing:.05em;margin-right:auto}nav a{text-decoration:none}
header{background:#102e3c;color:#f3fbfb;padding:30px 36px;border-radius:14px;align-items:flex-start}
h1{font-size:clamp(26px,3.4vw,36px);line-height:1.35;margin:12px 0}h2{font-size:23px;margin:4px 0 8px;line-height:1.45}p{margin:10px 0}
header p{max-width:625px;color:#d2e1e5}small,.small{font-size:14px;color:#516673}header small{color:#91ded1;letter-spacing:.04em}
.summary{border-left:1px solid #4b6a74;padding-left:24px}.summary b{font-size:38px;line-height:1.3;color:#96f3d9;display:block}
section,article{margin-top:18px;padding:24px 34px;border-radius:12px;background:white;border:1px solid #e0e6e8}
article{display:grid;grid-template-columns:1fr 1fr 1fr;gap:20px;padding-block:18px}article p{font-size:14px;margin:5px 0 0;color:#4a6068}
.legend{justify-content:flex-start;font-size:14px}.warn{padding:12px 16px;border-left:3px solid #bc672e;background:#fdf5ec;font-size:15px}.ok{color:#007969}.nom{color:#ab541a}
.scroll{overflow:auto}svg{width:100%;min-width:680px;display:block;margin:8px 0}svg text{font-size:14px;font-family:inherit}
table{border-collapse:collapse;width:100%;white-space:nowrap;font-size:14px}td,th{text-align:right;padding:9px;border-bottom:1px solid #e7edee}th{color:#46616e;background:#f4f7f8}td:first-child,th:first-child{text-align:left}
input[type=radio]{position:absolute;opacity:0}label{display:inline-block;cursor:pointer;padding:5px 13px;margin:4px 7px 4px 0;border-radius:5px;background:#edf2f3;font-size:14px}input:checked+label{background:#007969;color:white}input:focus-visible+label{outline:2px solid #183442}.trace{display:none}
footer{margin-top:18px;font-size:14px} @media(max-width:750px){main{padding:14px}header,section,article{padding:18px}article{grid-template-columns:1fr}.summary{padding:0;border:0}nav{gap:12px}}
"""


def render():
    scores = load(M / "score.json")
    pred = load(M / "predictions.json")
    met = scores["metrics"]
    gate = load(OUT / "fresh/verification.json")["gates"]["G2"]["result"]
    n = pred["fit"]["value"]
    rows = scores["rows"]
    tabs = rules = traces = body = ""
    csv_rows = []
    for i, r in enumerate(rows):
        key = r["id"]
        a, b = [pred["predictions"][key][q] for q in ("A0", "B0")]
        ae, be = [r["ape_pct"][q] for q in ("A0", "B0")]
        f = r["target_GHz"]
        length = pred["geometry"][key]["delta_m"] * 1e6
        csv_rows.append(
            [key, length, len(r["dips_nm"]), f, a, b, a - f, b - f, ae, be, be - ae]
        )
        body += f'<tr><td>{key}</td><td>{length:.3f}</td><td>{len(r["dips_nm"])}</td><td>{f:.3f}</td><td>{a:.3f}</td><td>{b:.3f}</td><td class="ok">{b - f:+.3f}</td></tr>'
        rules += f"#g{i}:checked ~ #panel{i}{{display:block}}"
        mark = " checked" if not i else ""
        tabs += f'<input type="radio" name="device" id="g{i}"{mark}><label for="g{i}">{key}</label>'
        with np.load(M / (key + ".npz")) as data:
            s = data["smooth_db"]
            chart = plot(
                data["wavelength_nm"],
                [(s, TEAL)],
                [1522, 1536, 1550, 1564, 1578],
                int(np.floor(s.min() / 8)) * 8,
                8,
                key + " 扣参考后的相对 dB",
                data["dip_index"],
            )
        traces += f'<div class="trace" id="panel{i}"><p>{length:.3f} μm 臂差 · {len(r["dips_nm"])} 个谷 · 实测平均间隔 <b>{f:.3f} GHz</b> · B0 预测 <b>{b:.3f} GHz</b></p><div class="scroll">{chart}</div></div>'
    with (OUT / "devices.csv").open("w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(
            "device delta_um dips measured_GHz A0_GHz B0_GHz A0_error_GHz B0_error_GHz A0_APE_pct B0_APE_pct difference_pp".split()
        )
        w.writerows(csv_rows)
    with np.load(D / "instruments/observation.npz") as d:
        raw = plot(
            d["wavelength_nm"],
            list(zip(d["transmission_db"], COLORS)),
            [1500, 1520, 1540, 1560, 1580],
            -80,
            -20,
            "rmicanek_MRR01 仪器 dB",
        )
    legend = "".join(
        f'<span style="color:{v}">━ 通道 {k + 1}</span>' for k, v in enumerate(COLORS)
    )
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>OptoBench · 同一版图上的五个未拟合干涉仪</title><style>{STYLE}{rules}</style></head><body>
<main><nav><strong>OptoBench　/　PIC Core R2</strong><a href="#pair">逐件比较</a><a href="#spectra">条纹读出</a><a href="#input">真实输入</a><a href="#limits">证据边界</a></nav>
<header><div><small>OPENEBL 2024-10　 ·　 SOI　 /　 TE　 /　 1550 nm</small>
<h1>用三件器件拟合，预测另五件的条纹间隔</h1><p>在同一设计系列中，标定后五件的预测误差都减小，但预测值仍全部偏低。最短臂差的器件留下了最大的误差。</p></div>
<div class="summary"><small>留出平均绝对百分误差</small><b>{met["B0"]["mape_pct"]:.4f}%</b><span>标称 {met["A0"]["mape_pct"]:.4f}%　→　拟合后</span></div></header>
<article><div><strong>A　外部模型接入</strong><p>SiEPIC 波导进入 SAX。3 组共 288 个复元素通过独立组合检查。</p></div>
<div><strong>B　有条件可辨识</strong><p>固定版图臂差，等权标定有效群折射率 {n:.5f}。损耗和绝对相位仍未知。</p></div>
<div><strong>C　真实器件留出 5/5</strong><p>5 件均可读出。独立芯片数未证实，缺少实验精度阈值依据。</p></div></article>
<section id="pair"><div class="flex"><h2>每件器件的绝对百分误差</h2><a href="devices.csv">逐器件 CSV ↗</a></div>
<div class="legend"><span class="nom">● A0　公开标称群折射率 {pred["nominal_ng"]}</span><span class="ok">● B0　三器件拟合</span><span>越靠左，误差越小</span></div>
<div class="scroll">{comparison(rows)}
<table><thead><tr><th>设计标签</th><th>臂差 μm</th><th>谷数</th><th>实测 GHz</th><th>A0 GHz</th><th>B0 GHz</th><th>B0 偏差 GHz</th></tr></thead>
<tbody>{body}</tbody></table></div><p class="small">每件权重相同。平均绝对误差由 {met["A0"]["mae_GHz"]:.3f} 降到 {met["B0"]["mae_GHz"]:.3f} GHz。MZIa50 只有四个相邻间隔。其余四件不会因条纹更多而增加权重。</p></section>
<section id="spectra"><h2>从扫描中读出相邻谷的频率间隔</h2>
<p class="small">切换留出器件。纵轴为第 2 通道减去共同参考后、经 41 点等权窗处理的相对读数 (dB)。橙点标记按预注册规则选出的全部谷。预测只针对平均频率间隔。</p>
{tabs}{traces}<p class="small">先从设计臂差与群折射率预测 FSR = c / (nɡ ΔL)，再读留出谱。图中没有拟合相位或透射深度。</p></section>
<section id="input"><h2>开发例 · 微环功率仪实际记录了什么</h2>
<p>rmicanek_MRR01 的原始四路读数 (dB)，每路 20,000 点。颜色代表仪器通道。绘图逐箱保留极值，数值处理使用原始采样。</p>
<div class="legend">{legend}</div><div class="scroll">{raw}</div>
<p class="warn">这条开发谱不进入 MZI 标定。未提供复相位和可核对的端口参考面，不能从四路读数恢复四端口复 S。</p></section>
<section id="limits"><h2>三种证据的边界</h2>
<p><b>实测</b>　固定分组含开发 2、校准 3、留出 5。各组可能共享制造偏差和参考漂移。未确认独立芯片，也无重复计量支撑物理阈值。</p>
<p><b>电路组合</b>　把源文件中的 TE 有效折射率增加 0.0001，复场最大改变 {gate["probe_change"]:.5f}。这是外部系数实际参与计算的证据。理想分束器与完整复矩阵没有实测验证。</p>
<p><b>合成自检</b>　交换 a、t 仍得到相同的功率谱。已知共同参考时 H(0) 分别为 +0.338 和 −0.338，可区分两支。</p>
<div class="flex"><a href="fresh/verification.json">执行收据</a><a href="records/verification.json">独立复核</a><a href="fresh/semantic.json">反例</a><a href="fresh/data/measured/predictions.json">冻结预测</a><a href="fresh/data/measured/score.json">实测评分</a></div></section>
<footer>OptoBench · pic-models 2.0.0　 /　 pic-core 1.0.1　 /　 2026-12-19　 ·　 离线报告</footer></main></body></html>"""


if __name__ == "__main__":
    (OUT / "index.html").write_text(render())
