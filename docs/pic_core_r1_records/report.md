# PIC Core R1 记录核验修订 · 2026-12-19

基点 `89fd9ac29218c3a22c040cf85556f5c3cf1d98fe`。原版在 Mac 上的 D1、D2、V1–V4 验收成立。此次只改 G2 的派生摘要比较及其回归、收据与打包路径。求解器、生产适配器、原包和旧收据未改。pic-core 1.0.1 wheel 保持相同字节。

## 差异与判据

原核验要求复场重新算出的摘要与存档逐位相等。两个几乎相同的功率相减时，求模和平方的末位差可能超过差值本身的多个 ULP。在本机回读附件 Linux 记录时，旧逻辑会在 demo 7 条、dev 27 条轨迹上因功率摘要或归一化摘要不同而拒绝。最大功率误差摘要差为 2.220446049250313e−16。

[核验器](../../tools/pic_core_r1/record_checks.py) 与审计候选逐字节一致。每个实部、虚部、复场及功率仍须满足 `0 ≤ r = δ / D ≤ 1`，其中 `D = 1e−12 + 1e−10 × |reference|`。不为逐点判定追加任何余量。

仅对重算摘要，令 ε 为 binary64 的 ulp(1)。按候选的 8ε 工程余量覆盖两端求模、平方及差分的舍入。功率差预算 b = 8ε(P实际 + P参考)，从消减前幅值计算。复差预算为 8εδ，实部和虚部绝对差预算为零。复场与功率的分母预算 d = 1e−10 × 8ε × |reference|，其他项为零。归一化差预算为 `(b + r × d)/(D − d) + 8εr`，要求 D > d。最大值之差由各点差异的最大值约束。保存的最大比例仍须有限且介于 0 和 1。CSV、JSON、身份、计数、状态及哈希仍精确相符。

## 实际验收

本机为 macOS 26.6.2 arm64、CPython 3.13.13。在禁网环境下对已安装的原 wheel 执行一次 fresh，随后读取同一新目录，退出码均为 0。

|核验|结果|
|---|---|
|[fresh](../../artifacts/pic_core_r1_records/fresh/verification.json) · 17.81 秒|G0–G6 全过，demo 24/24、dev 192/192|
|[records](../../artifacts/pic_core_r1_records/records/verification.json) · 2.73 秒|G0–G6 全过，后端求值 0 次|
|[新记录变异](../../artifacts/pic_core_r1_records/mutations/probes.json)|直接检查字段，17/17 拒绝|
|[旧记录回读](../../artifacts/pic_core_r1_records/portability/portability.json)|Mac 和 Linux 两份原记录各 2,153 个端口对、8,612 项逐点比较全部通过。原 Mac 预检通过，17/17 变异拒绝|

定向例 `0401c42a912ac6ca573d` 的功率摘要预算为 1.691941036074951e−15。直接比较重算摘要时，半份预算通过，五份预算 8.459705180374755e−15 被拒绝。单边修改 CSV 半份预算同样被拒绝。把比例改为仍在 [0,1] 内的 0.01 也被拒绝。

[附件的 Linux 验证](../../artifacts/pic_core_r1_records/fixtures/audit_validation.json) 使用 CPython 3.13.5，候选 helper 回读原 Mac 记录预检成功，17 个变异及四倍预算反例均被拒绝，Linux 本地记录 24/24、192/192。此处引用独立审计，未在 Linux 重跑完整 CLI。原失败收据、候选补丁和输入指纹见[来源清单](../../artifacts/pic_core_r1_records/fixtures/origin.json)。新证据使用独立路径，保留原失败记录。

沿用 ANALYTIC、calibration=none、physical_validation=NOT_VALIDATED。无新增模型请求、私有首答或封存 test 读取。
