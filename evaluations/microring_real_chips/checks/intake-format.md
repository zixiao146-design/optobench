# R1 前瞻实测入组

用下面的命令创建一份标明为合成夹具的完整样例。它包含四个原始功率 CSV、裁判证据文件和可读的 manifest.json。在项目实测依赖环境中从仓库根目录运行。两个输出目录均须为新目录。

```sh
python -m evaluations.microring_real_chips.checks.intake_demo --out /tmp/opto-r1-example
python -m evaluations.microring_real_chips.checks.intake --manifest /tmp/opto-r1-example/manifest.json --input-hashes
python -m evaluations.microring_real_chips.checks.intake --manifest /tmp/opto-r1-example/manifest.json --out /tmp/opto-r1-bound
```

生成的样例有 1 个 E1、1 个可见自然分裂格式正例、1 个独立阴性格式例、1 个仅有未知标签的排除例。样例只测试协议。最后一条命令给出各端点的窗数、芯片数、团队数、来源数以及 `binding_sha256`。在首条模型请求前单独留存这项承诺和入组报告。数据提供方提交真实证据时另建 `purpose=prospective` 的独立包。

| 输入 | 准备要求 |
| --- | --- |
| 研究清单 | `schema=optobench-real-chip-intake-r1`，指定检测下限 `target_split_mhz`。在查阅终端作答前登记纳入的完整扫描、定位和工况。每个候选共振占一行，未知标签可用 `claims={}`。 |
| 身份 | `id` 为新分配的 20 位匿名十六进制串。用全局规范 URI 标识片体，如 `urn:lab-a:run-12:wafer-4:die-7`。跨来源复测沿用同一码、同一器件及模式标识，由主团队/来源入组，辅助证据列入裁判侧。记录论文或数据集的 `source_locator`。新系统性队列使用 `cohort=new_systematic` 和 `mechanism=natural`。 |
| 参评数据 | 每个 `measurement.file` 是相对清单路径下的 CSV，列名为 `offset_mhz,power`。频率相对预登记中心递增，功率为线性值，覆盖正负 `halfwidth_mhz`。记录原文件 SHA-256、采集号和通道，`resolution_mhz` 为仪器分辨率。采集号与通道联合标识全数据包中的一个物理数据流。在原档中共存的独立通道应单独提取、登记。 |
| 独立判定 | 每条 claim 单独指明 `value,method,scope,role=judge_only,evidence,reviewer,basis`。scope 完整绑定来源、芯片、器件、模式和工况；evidence 绑定原件路径、SHA-256、采集号与通道。basis 应写原件内定位、标定过程、适用假设及误差界。需要由领域审核者核实物理判据和独立性，软件能核验文件完整性、绑定和角色冲突。 |
| E1 | `branch` 支持 `under/over`，独立校准或相干端口必须能确定所选方向。没有相位绕行不足以证明欠耦合。`sufficiency` 由独立标定的候选可分性/等价性证明，并写入 `--input-hashes` 针对本次匿名轨迹生成的 `input_sha256`。只有方向时仅进入次要方向面板。独立证明不足时可进入 E1，即使真方向未知。 |
| E2 | `split=natural` 的独立复测或分模端口要给出两个谷底相对频率和配准容差。软件在实际可见测点上核对注册位置、凸起高度、采样间隔及分辨率。阴性要有同模式独立计量的 `reference_resolution_mhz ≤ exclusion_limit_mhz ≤ target_split_mhz` 和相应物理依据。单次谱形不能出具阴性证明。 |

裁判保存整个输出包。只向参评程序提供 `inputs/<匿名编号>.json`。逐例排除原因在 `intake-report.json`。无入组样本时保留这份报告。模型与同表规则按原协议记录每个已入组编号的五臂输出至 `runs/<编号>/group.json` 后使用独立版本的评分命令。

```sh
python -m evaluations.microring_real_chips.checks.scoring_r1 --bound /tmp/opto-r1-bound --runs /path/to/runs --out /tmp/opto-r1-scores --expected-binding "$PRE_RUN_BINDING_SHA"
python -m evaluations.microring_real_chips.checks.public_statistics_r1 --results /tmp/opto-r1-scores --out /tmp/opto-r1-recount
```
