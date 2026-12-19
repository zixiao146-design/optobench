# PIC Core R1 修订版 1.0.1　变更与验收

2026-12-19 · [离线页面](../../artifacts/pic_core_r1_1/index.html) · [重放命令](README.md) · [先行计划](plan.md) · [原包复现对照](../../artifacts/pic_core_r1_1/baseline_comparison.json)

**结论**　新 wheel 在 macOS arm64 上执行 fresh 和 records，G0–G6 均通过。原有 216 题所有旧列与 a83b173 的实测值逐行相同，微环、传播臂及两组完整矩阵的 quantities 与原包逐值相同。原常规验收结论保留。修订覆盖数值使用范围、调用方环境隔离和证据核验。模型仍为 ANALYTIC，参数 DECLARED，calibration=none，physical_validation=NOT_VALIDATED。

## 原反例、修复与实测

|项|原版复现|修订及新判据|本机结果|
|---|---|---|---|
|D1 单位|低精度将 1549.99 nm 变成 1550 nm，场差 0.08081569。陷阱开启时报 BACKEND_ERROR。1519.9991 nm 可误入域|精确移动最短十进制表示的指数，不做 Decimal 乘法。输入校验和后端异常分开捕获|4 种上下文 × 3 种单位，12/12 返回 1.54999e−6 m、同一摘要和复场。域外 4/4 拒绝，后端 0 次。4 次注入异常均为 BACKEND_ERROR。标志和陷阱保持不变|
|D2 微环|长环 t=0.999999999999 时，无损和近临界复场差 0.33940677、0.30500407|在两个微环入口执行最坏相位预检。绝对复场预算 1e−8，无法满足则整批拒绝|两例均为 NUMERICAL_RISK。只要功率或扫频中只有一点超限也拒绝。十个定向案例中四项正常、六项风险|
|V1 公开记录|把同一题四项最大差和汇总同步改成 1.0 仍被旧 helper 接受|保存逐端口实际及参考复数，重算四类绝对差和逐点混合容差比，要求有限且在 [0,1]|异常全部拒绝。正常 demo 最大比 5.92735e−5，dev 为 3.50800e−4|
|V2 梯度|两处顶层同时写入零梯度、目标 123 和波长 99|按 1550 nm 的命名端口锁定目标，绑定梯度顺序、参数尺度、两步长、端点、差分、误差、CSV 与求值数。独立重算解析导数|拒绝原反例及分项矛盾。正常值 0.718369245997，两导数 +0.333781946624、−0.196525240526|
|V3 结果|功率首项改成 100 而场不变|核对轴、形状、SI 网格、状态、有效性、有限数与功率，模平方关系绝对差 ≤1e−14|G3、G6 均拒绝原反例，另拒绝错误 valid 和缺失样点|
|V4 失败状态|unit 改成 BACKEND_ERROR / IN_DOMAIN|逐一绑定执行状态、域、空 quantities、诊断和后端调用|应为 INPUT_ERROR / NOT_CHECKED。原 19 项和新增 7 项均核对通过，改错则拒绝|

复核使用提供的独立审计材料，在 Mac 临时副本上重放原脚本。原四个记录反例针对直接调用的 helper，原文件清单仍可检测改动。新 [17 个反例检查](../../artifacts/pic_core_r1_1/mutations/probes.json) 也直接调用 helper，不经过 manifest。先核对未改记录，再逐个创建临时副本。V3 在两个门分别计次。

## 何时可以使用复场

保留[原相位与端口约定](../pic_core_r1/conventions.md)。软件版本升到 1.0.1，模型输入版本保留 1.0.0。环的物理输入域和数值准许分别判断。按[计划中的推导](plan.md)，在传播相位尺度及衰减形成误差上留双精度余量 e，求分母模的保守下界 d。若 d≤e，无法在该模型下给出有限保证，估计值为 null。否则用 2e/(d−e)+32u 筛查，其中 u=2⁻⁵³。这是双精度工程预算，采用最坏相位，可能拒绝某些实际安全的非共振点。极端 t 的已舍入相位对照也被拒绝。没有宣称全域浮点误差的形式证明。

6.2 mm、1550 nm、无损环的边界对照中，t=0.978 时预算估计 9.74091e−9，实际对 120 位参考的复差 6.16254e−10。t=0.979 时预算估计 1.02048e−8，拒绝求值。常规 t=0.9 的长环复差 1.30230e−10。参考沿用审计 high_precision_review.py 的独立 reference 函数，把规范化后的浮点输入当成精确 binary64，以不同 β 表达式在 90/120 位计算，不手动对齐共振。两次参考的最大差 4.395e−76。详见[定向记录](../../artifacts/pic_core_r1_1/fresh/native/targeted.json)。

下列字段取自[无损近退化案例](../../artifacts/pic_core_r1_1/fresh/native/risk.json)，CLI 实际退出 4。estimated_abs 为 null 表示分母余量不足。调用方仅可使用 COMPLETED 且对应 valid 为 true 的值。

```json
{
  "execution": "NUMERICAL_RISK",
  "model_scope": "IN_DOMAIN",
  "numerical_checks": {
    "finite": "NOT_CHECKED",
    "field_accuracy": {
      "status": "REJECT",
      "target_abs": 1e-8,
      "estimated_abs": null,
      "denominator_floor": 9.999778782798785e-13,
      "perturbation": 1.0714998479408427e-10
    }
  },
  "quantities": {},
  "cost": {"backend_evaluations": 0}
}
```

输入不合法时退出 2，实际后端异常退出 3，两类结果也无可用输出。G6 新增 decimal_below、long_lossless_near_t1、long_critical_near_t1、phase_of_rounded_long_wavelength、edge_reject、power_only、mixed_sweep。完整清单见 [26 项状态](../../artifacts/pic_core_r1_1/fresh/native/rejections.json)。

## 运行与证据范围

- [fresh 收据](../../artifacts/pic_core_r1_1/fresh/verification.json) 记录 22.589 s。原生进程 18.258 s，demo 0.770 s，dev 0.825 s，均退出 0。原生 101 点环最大复差 1.31535e−13。两种状态共 160 个 SAX 元素最大差 1.08165e−13，互易残差 0，无损幺正残差 4.441e−16。真实 SAX 路径梯度与中央差分的最大绝对差 5.2642e−8、最大相对差 1.5771e−7，9 次电路求值，编译 2.637 s、执行 0.0533 s。
- demo 24/24，dev 192/192。正式分母内探针 540 次，1626 个相位采样，2136 个端口复场对照，协议计量 1446。另有 12 次预热和 2 次 check 的 4 个探针。保留 72 次原锚点专用反演。最大复差 1.26585e−15、功率差 1.44329e−15。单点门槛仍为 1e−12 + 1e−10 × |参考|。
- [records 收据](../../artifacts/pic_core_r1_1/records/verification.json) 记录 2.714 s。绑定 28 个输入及 21 份原始输出，重算逐点混合容差、关键物理关系、状态和高精度参考，另执行旧公开核验及导入检查。没有重跑新核或重新判定最终答案。公开 sidecar 允许复算已保存的端口值差异，未保存完整交互及裁判答案。单位变体、色散及极限的部分检查保留 fresh 摘要。源文件、安装件及 wheel 另行逐项核对。model_sha256 仍表示规格。
- 原 R1 主包、旧依赖包及 v1.1 ZIP 分别核验 59、42、140 项，原有 v1.1 资产未变。未访问封存 test、私有首答或模型服务。未新建工艺或真实芯片证据，未评价 Agent 收益。未扩展公共梯度接口、失败请求身份或模型实现哈希。
