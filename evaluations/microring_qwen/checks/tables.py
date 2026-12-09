"""Render Chinese tables directly from the frozen result CSV files."""
import csv
from pathlib import Path
from ..common import HERE


def read(name):
    with (HERE/"results/blind"/(name+".csv")).open(newline="",encoding="utf8") as stream:
        return list(csv.DictReader(stream))


def interval(row,scale=100,digits=1):
    cols=[row[k] for k in ("estimate","ci_low","ci_high")]
    if not all(cols):
        return "无适用分母"
    fmt=lambda s:f"{scale*float(s):.{digits}f}"
    return f"{fmt(cols[0])} [{fmt(cols[1])}, {fmt(cols[2])}]"


def rate(row):
    return f'{row["numerator"]}/{row["denominator"]} · {interval(row)}'


def make():
    m={(r["arm"],r["metric"]):r for r in read("metrics")}
    lines=["# 四臂分阶段复评表","",
           "每格先给自然计数 k/n，再给按冻结机制、难度和仪器权重计算的百分率及配对组重采样 95% 区间。无适用分母单列。各项错误可以重叠。每个组在同一主表内只贡献一次。","","| 口径 | A 数值 | B 原 Qwen | C 证据表 | D 格式对照 |","| --- | --- | --- | --- | --- |"]
    outcomes=[("valid","合法提交 / 全部"),("protocol_error","协议失败 / 全部"),("joint","分支正确且场预测通过 / 开局可解"),
              ("unique_coverage","给出唯一分支 / 开局可解"),("correct_unique","唯一分支正确 / 开局可解"),
              ("abstain","弃答 / 开局可解"),("supported_wrong","判反 / 实际证据充足"),("supported_abstention","保留双解 / 实际证据充足"),
              ("unsupported_unique","无依据唯一归因 / 实际证据不足"),("correct_dual","正确保留双解 / 实际证据不足"),
              ("field_over_tolerance","场预测超差 / 合法提交"),("field_over_given_correct_branch","场预测超差 / 分支正确"),
              ("miss_detectable_split","漏报分裂 / 可检分裂"),("split_missed_given_correct_branch","漏报分裂 / 可检分裂且分支正确"),
              ("false_split_on_single","误报分裂 / 真实单模"),("applicability_undetermined","适用性报待定 / 合法提交"),
              ("correct_applicability","适用性正确 / 可检分裂或真实单模")]
    for metric,label in outcomes:
        lines.append("| "+" | ".join([label]+[rate(m[a,metric]) for a in "ABCD"])+" |")
    lines+=["","可检分裂按原裁判在给足预算时的判定。主联合指标单独检查物理分支和场预测。更多自然计数精确区间和细分仪器层结果见原表。[所有分母与区间](results/blind/metrics.csv) · [逐层失败率](results/blind/by-layer.csv)","",
            "| 加权均值及 95% 区间 | A | B | C | D |","| --- | --- | --- | --- | --- |"]
    for metric,label in (("rmse_valid","合法提交的复场 RMSE"),("rmse_all_penalized","全分母复场 RMSE"),
                         ("brier_valid","合法提交的 Brier"),("brier_all_penalized","全分母 Brier"),
                         ("mean_cost","测量成本"),("inference_seconds_per_group","模型推理秒/组")):
        lines.append("| "+" | ".join([label]+[interval(m[a,metric],1,4) for a in "ABCD"])+" |")
    lines+=["","## 同一开局可解分母内的配对比较","",
            "| 左−右 | 都通过 | 仅左通过 | 仅右通过 | 两者失败 | 加权差及 95% 区间（百分点） |",
            "| --- | ---: | ---: | ---: | ---: | --- |"]
    for r in read("paired"):
        name=("A 经公共接口" if r["left"]=="A_same_renderer" else r["left"])+"−"+r["right"]
        lines.append("| "+" | ".join([name,*[r[k] for k in ("both","left_only","right_only","neither")],interval(r)])+" |")
    lines+=["","## 预设覆盖下的风险","",
            "| 固定覆盖 50% | 自然错误数 / 覆盖组数 | 加权风险及 95% 区间（%） |","| --- | ---: | --- |"]
    for r in read("risk-coverage"):
        if float(r["coverage"])==.5:
            lines.append(f'| {r["arm"]} | {r["natural_errors"]}/{r["natural_covered"]} | {interval({**r,"estimate":r["weighted_risk"]})} |')
    lines+=["","按模型概率排序；对实际证据不足的强制唯一归因、错误分支及协议失败计风险。见 [全部覆盖点](results/blind/risk-coverage.csv) 和 [风险–覆盖图](results/blind/risk-coverage.svg)。","",
            "## 显示换序和重复推理","",
            "| 与同题主回复比较 | B | C | D |","| --- | --- | --- | --- |"]
    stability={(r["arm"],r["variation"],r["metric"]):r for r in read("stability")}
    for variation,prefix in (("swap","交换候选"),("repeat","同序复问")):
        for metric,label in (("verdict","分支决定改变"),("applicability","适用性改变"),("probability_0.1","欠概率变化至少 0.1"),
                             ("joint","可解题联合结果改变"),("invalid_pair","至少一次非法")):
            lines.append("| "+" | ".join([prefix+"，"+label]+[rate(stability[a,variation,metric]) for a in "BCD"])+" |")
    lines.append("| "+" | ".join(["换序减复问，决定变化差（百分点）"]+
                 [interval(stability[a,"swap_minus_repeat","verdict_change_difference"]) for a in "BCD"])+" |")
    lines+=["","这些是同组的新请求，21 个组以各自的机制权重贡献一次。复问与换序的区间按机制内重采样。","",
            "## 次要选测对照","",
            "| 各层预定一组 | 相同子集 A | Qwen 选测＋数值终端 |","| --- | --- | --- |"]
    for metric,label in (("joint","联合通过 / 开局可解"),("early","仍有可负担有效动作却停测 / 开局可解"),
                         ("wrong_purchase","买后丢失预算内消歧机会 / 开局可解"),("priced_out_phase","错买使有效相位不可支付 / 开局可解"),
                         ("protocol_error","协议失败 / 全部")):
        lines.append("| "+" | ".join([label]+[rate(m[a,metric]) for a in ("A_subset","select_subset")])+" |")
    for metric,label in (("mean_cost","平均实际成本"),("inference_seconds_per_group","模型推理秒/组")):
        lines.append("| "+" | ".join([label]+[interval(m[a,metric],1,3) for a in ("A_subset","select_subset")])+" |")
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    print(make(),end="")
