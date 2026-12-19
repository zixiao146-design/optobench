"""从验收收据与逐点数字生成单文件中文页面。无网络、脚本或字体依赖。"""

from pathlib import Path
import csv
import json

ROOT = Path(__file__).resolve().parents[2]
A = ROOT / "artifacts/pic_core_r1_records"


def get(name):
    return json.loads((A / "fresh" / name).read_text())


def lines(name):
    with (A / "fresh" / name).open() as f:
        return list(csv.DictReader(f))


STYLE = """
:root{--ink:#132a3d;--muted:#4b6373;--teal:#006d63;--line:#d6e2e3;--paper:#f5f8f8;--gold:#b96122}
*{box-sizing:border-box}body{margin:0;font:16px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;background:var(--paper);color:var(--ink)}
main{max-width:1220px;margin:auto;padding:24px 40px 50px}nav,.row,.links,.title{display:flex;gap:12px 24px;flex-wrap:wrap;align-items:baseline}
nav{padding:0 0 16px;align-items:center}nav strong{margin-right:auto;font-size:21px;letter-spacing:-.4px}
a{font-weight:550;text-decoration-thickness:1px;text-underline-offset:4px;color:var(--teal);font-size:14px}nav a{text-decoration:none}
header{display:grid;grid-template-columns:1.1fr 1fr;gap:32px;align-items:center;padding:34px 38px;border-radius:15px;background:#102f43;color:white}
header p{font-size:15px;color:#d6e7ec;margin:8px 0 0}small{font-size:12px;font-weight:640;letter-spacing:.09em;color:var(--teal)}header small{color:#7aead1}
h1,h2,h3{line-height:1.32}h1{font-size:clamp(29px,3vw,38px);margin:9px 0}h2{font-size:24px;margin:0 0 12px}h3{font-size:17px;margin:0 0 10px}
p{margin:6px 0 15px}svg{display:block;width:100%;height:auto}svg text{font-size:12px;fill:var(--muted)}header svg text{fill:#effafb;font-size:13px}
.stats{display:grid;grid-template-columns:repeat(4,1fr);padding:20px 0;border-bottom:1px solid var(--line)}
.stats div{padding:0 22px;border-left:1px solid var(--line)}.stats div:first-child{padding-left:0;border:none}
.stats b{display:block;font:600 clamp(21px,2.1vw,28px)/1.45 ui-monospace,monospace;letter-spacing:-.5px}
.stats span, .note, .legend{font-size:14px;color:var(--muted)}section{padding:26px 0 22px;border-bottom:1px solid var(--line)}
.title{justify-content:space-between}.panels{display:grid;grid-template-columns:1fr 1fr;gap:18px}
figure,.panel{margin:0;background:white;border:1px solid var(--line);border-radius:12px;padding:17px;min-width:0}
figcaption{font-size:14px;font-weight:630;margin:0 0 6px}.legend{display:flex;gap:16px;flex-wrap:wrap;font-size:13px}
.legend span:before{content:"";display:inline-block;width:18px;vertical-align:middle;margin-right:6px;border-top:3px solid var(--c)}
.scroll{overflow:auto}table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:10px 14px;border-bottom:1px solid #e0e9eb}th{font-size:13px;background:#e6eff0}
td:first-child,th:first-child{text-align:left}td.l,th.l{text-align:left}tr:last-child td{border:0}.pass{font-weight:690;color:#006c56}
.matrix td{font:12px/1.5 ui-monospace,monospace;padding:10px;text-align:center;border:2px solid white;border-radius:6px}
.matrix th{text-align:center;padding:6px}.matrix th:first-child{text-align:left}
.picker input{position:absolute;opacity:0;width:1px;height:1px}.picker label{cursor:pointer;font-size:13px;padding:5px 12px;display:inline-block;border-radius:8px;color:#466576}
.picker input:checked+label{background:var(--ink);color:white}.picker input:focus-visible+label{outline:3px solid #d69455}
.grid{display:none;margin-top:14px}
.numbers{margin:10px 0 16px}.numbers div{display:flex;justify-content:space-between;gap:18px;padding:10px 0;border-bottom:1px solid var(--line);font-size:14px}
.numbers b{font-family:ui-monospace,monospace}.links{margin-top:15px}
footer{font-size:13px;color:var(--muted);margin-top:25px}code{font:14px ui-monospace,monospace;overflow-wrap:anywhere}
@media(max-width:840px){main{padding:18px}.panels,header{grid-template-columns:1fr}header{padding:24px}.stats{grid-template-columns:1fr 1fr;gap:12px}.stats div{border:0;padding:0}nav strong{width:100%}.picker label{padding:4px 8px}}
@media print{main{padding:0}.links,nav{display:none}body{background:white;font-size:12px}section,figure,table{break-inside:avoid}header{print-color-adjust:exact}}
"""

SCHEMATIC = """<svg viewBox="0 0 470 159" role="img" aria-label="两个四端口 Hadamard 元件和两条双向传播臂相连">
<g fill="none" stroke="#b5d6e0" stroke-width="2"><path d="M42 51H78M42 108H78M392 51H429M392 108H429"/>
<path stroke="#71e2c7" stroke-width="3" d="M137 51H333"/><path stroke="#ffc284" stroke-width="3" d="M137 108H333"/></g>
<g fill="#20485c" stroke="#84b2bd"><rect x="78" y="26" width="59" height="108" rx="7"/><rect x="333" y="26" width="59" height="108" rx="7"/></g>
<path d="M91 51L124 108M91 108L124 51M346 51L379 108M346 108L379 51" fill="none" stroke="#9ebfca" stroke-width="1.5"/>
<text x="4" y="55">in0</text><text x="4" y="112">in1</text><text x="435" y="55">out0</text><text x="435" y="112">out1</text>
<g text-anchor="middle"><text x="107" y="16">分束</text><text x="362" y="16">合束</text>
<text x="235" y="39">55.0 μm　·　1500 m⁻¹</text><text x="235" y="131">56.2 μm　·　3000 m⁻¹</text>
<text x="235" y="84">相干传播　TE₀</text></g></svg>"""


def plot(data, series, lo, hi):
    def x(r):
        return 53 + (float(r["wavelength_nm"]) - 1545) * 44

    def y(v):
        return 15 + 172 * (hi - float(v)) / (hi - lo)

    buf = [
        '<svg viewBox="0 0 535 234" role="img" aria-label="波长与数值响应，线为计算，圆点为参考">'
    ]
    for i in range(5):
        v = hi - (hi - lo) * i / 4
        buf.append(
            f'<path stroke="#dfe7e8" d="M53 {y(v)}H493"/><text x="44" y="{y(v) + 4}" text-anchor="end">{v:.2f}</text>'
        )
    for a in range(0, 11, 2):
        buf.append(
            f'<text x="{53 + 44 * a}" y="205" text-anchor="middle">{1545 + a}</text>'
        )
    buf.append('<text x="273" y="227" text-anchor="middle">波长 / nm</text>')
    for key, label, color in series:
        points = " ".join(f"{x(r):.3f},{y(r[key]):.4f}" for r in data)
        buf.append(
            f'<polyline fill="none" stroke="{color}" stroke-width="2.3" points="{points}"/>'
        )
        for r in data[::5]:
            buf.append(
                f'<circle cx="{x(r):.3f}" cy="{y(r["ref_" + key]):.4f}" r="2.6" stroke="{color}" fill="white" stroke-width="1.4"/>'
            )
    buf.append('</svg><div class="legend">')
    for _, label, color in series:
        buf.append(f'<span style="--c:{color}">{label}</span>')
    return "".join(buf) + "　○ 独立参考，每五点标一处</div>"


def matrix_grid():
    doc = get("native/mzi.json")
    p = doc["provenance"]["normalized"]["axes"]["outgoing"]
    field = doc["quantities"]["complex"]
    choices = []
    grids = []
    style = ""
    for i, nm in enumerate(
        get("native/mzi.json")["provenance"]["normalized"]["sweep"]["values"]
    ):
        checked = "checked" if i == 2 else ""
        choices.append(
            f'<input id="i{i}" type="radio" name="w" {checked}><label for="i{i}">{nm * 1e9:.0f} nm</label>'
        )
        style += f"#i{i}:checked~.g{i}{{display:block}}"
        s = (
            f'<div class="scroll grid g{i}"><table class="matrix"><thead><tr><th>出 ＼ 入</th>'
            + "".join(f"<th>{n}</th>" for n in p)
            + "</tr></thead><tbody>"
        )
        for j, name in enumerate(p):
            s += f"<tr><th>{name}</th>"
            for k in range(4):
                z = complex(field["real"][i][j][k], field["imag"][i][j][k])
                val = f"{z.real:+.5f}<br>{z.imag:+.5f}i" if z else "0"
                s += f'<td style="background:rgba(10,155,138,{0.04 + 0.48 * abs(z) ** 2:.3f})" title="功率 {abs(z) ** 2:.8f}">{val}</td>'
            s += "</tr>"
        grids.append(s + "</tbody></table></div>")
    return style, "".join(choices + grids)


def render():
    gates = json.loads((A / "records/verification.json").read_text())["gates"]
    probes = json.loads((A / "mutations/probes.json").read_text())
    target = get("native/targeted.json")["precision"]
    bounds = [
        target[k]["result"]["numerical_checks"]["field_accuracy"]["estimated_abs"]
        for k in ("edge_accept", "edge_reject")
    ]
    names = [
        "冻结保护",
        "独立安装",
        "公开兼容",
        "波长与物理极限",
        "完整散射矩阵",
        "可微目标",
        "错误与身份",
    ]
    data = lines("native/ring.csv")
    native = get("native/native.json")
    g3 = native["G3"]["evidence"]
    g4 = native["G4"]["evidence"]
    g5 = get("native/gradient.json")
    lossy = g4["lossy"]
    free = g4["lossless"]
    ring = plot(data, [("power", "归一化功率", "#006d63")], 0.0, 1.0)
    field = plot(
        data, [("real", "实部", "#2453a1"), ("imag", "虚部", "#bc5f19")], -1.0, 1.0
    )
    style, grid = matrix_grid()
    compat = [get(s + "/summary.json") for s in ("demo", "dev")]
    total = sum(r["passed"] for r in compat)
    mx = max(lossy["max_abs"], free["max_abs"])
    details = [
        "Git 旧文件未变，旧 ZIP 清单 140/140",
        "源码外安装，CPU 双精度，无 OptoBench 依赖",
        f"{total} 题，{sum(r['totals']['probes'] for r in compat)} 次新核调用",
        f"无损功率最大误差 {g3['lossless_power_error']:.2e}",
        f"最大复数误差 {mx:.2e}",
        f"最大相对误差 {max(r['relative_error'] for r in g5['checks']):.2e}",
        f"{native['G6']['evidence']['rejected']} 项拒绝或故障测试，端口与 JSON 往返通过",
    ]
    gate_rows = "".join(
        f'<tr><td>G{i}　{n}</td><td class="pass">{gates["G" + str(i)]["state"]}</td><td class="l">{details[i]}</td></tr>'
        for i, n in enumerate(names)
    )
    comp_rows = "".join(
        f"<tr><td>{r['suite']}</td><td>{r['passed']}/{r['n']}</td><td>{r['totals']['probes']}</td><td>{r['totals']['samples']}</td><td>{r['max_abs']['complex']:.3e}</td><td>{r['max_abs']['power']:.3e}</td></tr>"
        for r in compat
    )
    grad = "".join(
        f"<tr><td>{'第二臂长度' if r['parameter'] == 'length2_m' else '第二臂功率损耗'}</td><td>{r['step']:.0e}</td><td>{r['autodiff']:+.10f}</td><td>{r['central']:+.10f}</td><td>{r['abs_error']:.3e}</td><td>{r['relative_error']:.3e}</td></tr>"
        for r in g5["checks"]
    )
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PIC Core R1 · 记录核验修订</title><style>{STYLE}{style}</style></head><body><main>
<nav><strong>OptoBench　/　PIC Core</strong><a href="#ring">微环光谱</a><a href="#s">复矩阵</a><a href="#grad">梯度</a><a href="#compat">兼容性</a><a href="#gates">验收证据</a></nav>
<header><div><small>R1 · 1.0.1　 /　 ANALYTIC　 /　 2026.12.19</small><h1>微环复场与跨平台记录核验</h1>
<p>在 Mac 回读两地公开记录，每份 8,612 项逐点比较均通过。仅重算摘要使用舍入预算，逐点容差和保存副本核对保持不变。参数由用户声明，尚无工艺标定或实测验证。</p></div>{SCHEMATIC}</header>
<div class="stats"><div><span>工程验收</span><b>{sum(x["state"] == "PASS" for x in gates.values())} / 7</b></div><div><span>旧版公开兼容</span><b>{total} / 216</b></div><div><span>复矩阵最大误差</span><b>{mx:.2e}</b></div><div><span>新增模型请求</span><b>0</b></div></div>
<section><div class="title"><h2>1.0.1 原生回归　从单位换算到风险拒绝</h2><a href="fresh/native/targeted.json">90 / 120 位对照 ↗</a></div>
<p>四种 Decimal 设置下，1549.99 nm 恒为 1.54999 × 10⁻⁶ m，1519.9991 nm 均在后端调用前拒绝。</p>
<p>在 1550 nm 的 6.2 mm 无损微环上，t = 0.978 时估算 {bounds[0]:.4e}，允许计算。t = 0.979 时估算 {bounds[1]:.4e}，超过 1e−8 预算。两例极端长环都返回 NUMERICAL_RISK，不提供场或功率。</p>
<p class="note">这是保守的最坏相位预算，可能拒绝部分安全点。{probes["checks"]} 次记录矛盾测试均由字段检查拒绝。原历史成绩保持冻结。</p>
<div class="links"><a href="fresh/native/risk.json">数值风险 JSON</a><a href="mutations/probes.json">拒绝理由</a><a href="portability/portability.json">跨平台回读</a></div></section>
<section id="ring"><div class="title"><h2>微环　直通功率和复场</h2><a href="fresh/native/ring.csv">逐点 CSV ↗</a></div>
<p class="note">环长 62 μm，功率耦合率 0.09，功率损耗系数 1350 m⁻¹。n₀ = 2.4，nɡ₀ = 4.2。波长 1545–1555 nm，101 点。直通响应 H 不表示反射项。</p>
<div class="panels"><figure><figcaption>直通功率 |H|²</figcaption>{ring}</figure>
<figure><figcaption>复传输 H</figcaption>{field}</figure></div>
<p class="note">在样点上，解析计算与独立波数表达式的最大复数差为 {g3["max_reference"]:.3e}。在 1550 nm 检查临界设置 a = t = 0.9 时，|H| 为 {g3["critical_abs"]:.3e}。此处临界设置与上图输入分开。</p></section>
<section id="s"><div class="title"><h2>MZI　四端口复散射矩阵</h2><a href="fresh/native/netlist.json">SAX 网表 ↗</a></div>
<div class="panels"><div class="panel picker"><h3>选择有损电路的波长</h3>{grid}<p class="note">行表示出射，列表示入射。底色随 |Sᵢⱼ|² 加深。矩阵值显示至小数点后五位。</p></div>
<div class="panel"><h3>双向连接与能量核对</h3><p class="note">两只 Hadamard 等分元件，两条传播臂。独立参考用矩阵乘法求解。每个工况比较 5 × 16 项。</p>
<div class="numbers"><div>有损最大奇异值<b>{lossy["max_singular"]:.8f}</b></div><div>无损最大奇异值<b>{free["max_singular"]:.8f}</b></div><div>无损 SᴴS 与 I 最大差<b>{free["unity_residual"]:.3e}</b></div><div>有损 SᴴS 与 I 最大差<b>{lossy["unity_residual"]:.5f}</b></div><div>最大互易残差<b>{max(lossy["reciprocity"], free["reciprocity"]):.2e}</b></div></div>
<p class="note">有损模型保留衰减，只对无损模型要求幺正。</p><a href="fresh/native/scattering.csv">160 个复数对照 ↗</a></div></div></section>
<section id="grad"><div class="title"><h2>可微性　单端口的功率灵敏度</h2><a href="fresh/native/gradient.json">梯度与计时 ↗</a></div>
<p>1550 nm 的 |S[out0,in0]|² 为 {g5["value"]:.8f}。第二臂长度和功率损耗分别用 100 nm 和 10⁴ m⁻¹ 作尺度。表内两种计算沿相同 SAX 连线，导数均相对无量纲变量。</p>
<div class="scroll"><table><tr><th>变量</th><th>步长</th><th>JAX 自动微分</th><th>中央差分</th><th>绝对误差</th><th>相对误差</th></tr>{grad}</table></div></section>
<section id="compat"><h2>v1.1　公开相位题兼容</h2>
<div class="scroll"><table><tr><th>题集</th><th>B1 通过</th><th>新核调用</th><th>内部采样</th><th>最大场差</th><th>最大功率差</th></tr>{comp_rows}</table></div>
<p class="note">通过原 act 的 backend 参数接线。每个公开前向与诊断候选使用新核。设计保留 v1.1 专用锚点反演，候选再交给新核验证。两次额外 check 与预热单计。没有读取封存题面或重新评测模型。</p>
<div class="links"><a href="fresh/demo/questions.csv">24 道展示题</a><a href="fresh/dev/questions.csv">192 道开发题</a><a href="fresh/dev/summary.json">开发汇总</a></div></section>
<section id="gates"><h2>G0–G6　验收记录</h2><div class="scroll"><table><tr><th>范围</th><th>状态</th><th class="l">核验依据</th></tr>{gate_rows}</table></div>
<div class="links"><a href="fresh/verification.json">新求值收据</a><a href="records/verification.json">记录复算收据</a><a href="fresh/native/ring.json">微环 JSON</a><a href="fresh/native/mzi.json">MZI JSON</a><a href="fresh/native/rejections.json">异常清单</a><a href="../../docs/pic_core_r1_records/report.md">中文报告</a></div></section>
<footer>解析模型 · 声明参数 · calibration = none · physical_validation = NOT_VALIDATED<br>结果限于声明波段内的有限输入。未验证真实芯片、连续频带指标、制造工艺或自动设计收益。</footer></main></body></html>
"""


if __name__ == "__main__":
    (A / "index.html").write_text(render())
