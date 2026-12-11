# OptoBench 微环诊断卷（定稿）

给定一只集成光子学微环的匿名直通谱，答卷分别判断欠/过耦合方向、可否唯一归因、单模是否适用，并预测留出点。已知参考面、线性、单总线和无背散射时，场为 (t−a exp(−iφ))/(1−at exp(−iφ))。a<t 为欠耦合。互换 a、t 的整个功率谱相同，共振复场反号。存在分裂时可以同时答出方向和单模失配。

开局给预算、归一化功率、失谐 rad、掩码、仪器的噪声/精度/参考关系、可买的动作和预测轴。以每题的菜单为准，细功率和参考成本各 1，近相位和翼相位各 2。重复已购帧免费。发送预期的两支数值后才能读新观测，允许随时停测。开局不能看到器件参数、配对、分裂标签或未来读数。仪器功率参考、DUT 翼部与独立相位端口物理含义各异。[完整协议](../v0.3/protocol.md)

交卷包含 under/over/undetermined、欠耦合概率、single_sufficient/mismatch/undetermined、累计成本与证据 ID。共同展开器从公开拟合候选给出留出功率、相位及复场，双解可附两支并提名主预测。模拟裁判用原器件复场，容差为 0.25 × max(两支场 RMS 距离, 0.05, √(2σ功率))。临界或低幅度的相位按冻结掩码处理。公布的 A/B 只有测得的强度或相对相位时，分别计算留出功率 RMSE、圆周相位 RMSE。[模拟与实测数据卡](../v0.3/data-card.md)

|指标|分母与事件|
|---|---|
|合法提交、主提名场误差、Brier、成本|全体相应任务。Brier 为 (p欠−y欠)²。非法另报。|
|联合通过|预算内开局可解，方向正确且留出复场达容差。实际证据不足后弃答仍占分母。|
|正确双解 / 无依据唯一|本次证据不足者中答双解 / 唯一。|
|同覆盖风险|两臂各按置信取同一母集权重的 50%，判反或在证据不足时给唯一方向记错。|
|分裂召回 / 真单模误报|预算内可检与实际轨迹可检分开；后者只用实际可见的已证实分裂。真单模另计误报与待定。|
|成功题成本|仅联合通过者，按独立器件组汇总。|

**模拟参照。** 408 个主组、48 个压力组。主样本 Qold 相对 Rold 在 50% 覆盖的风险差为 **+6.20 个百分点**，97.5% 配对区间 [+3.36,+8.93]。实际轨迹可见分裂时 Qextra 检出 0/102，Rextra 检出 102/102。Rextra 对主样本真单模误报 2/300，对压力样本误报 3/24。Min 强制选较小残差，仅作刻度。读者对应的请求、规则、权重及原报告可以逐组查阅。[原研究](../../evaluations/microring_evidence_controls/report.md)

**两道已公开的模拟题。** `23253e0a7d4e41ad1e` 购买共享参考与近相位，成本 3，裁判分支距离 3.011 低于 3.29。扩展表 Qwen 正确保留双解。`038164a77d7ebc6d28` 开局有 45 个可见点，成本 0，两支单模 RMS 均约 2.40 个噪声单位。扩展表 Qwen 判对过耦合却漏报失配，扩展规则检出。第一道检验对证据充分性的判断，第二道分开检查方向与适用性。

在仓库根目录安装 README 的 Python 3.13 环境，然后运行：

```sh
python -m benchmarks.microring_v03 smoke
python -m evaluations.microring_evidence_controls smoke
python -m evaluations.microring_evidence_controls score
python -m evaluations.microring_evidence_controls example --name dual-gain
python -m evaluations.microring_evidence_controls.checks.case_view split-both_wrong
# 裁判持有只读 OPTO_CONTROLS_STATE 时
python -m evaluations.microring_evidence_controls verify --receipt /tmp/microring-exam-review.json
```

公开复算检验 5,640 条得分与分母。裁判私有复评另读 4,440 份原始文件，核对 456 个器件、1,992 个模型调用和 21 个正式输出。绑定冻结为 `1a07e11f53490e84650a30679902913db14b875d`，正式结果为 `9167cf51ab0f0931b9adcd5966e7239b337c09a0`。[版本及逐文件 SHA-256](freeze.json) · [本次复评收据](review.json)
