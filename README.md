# OptoBench

用于评测光学物理推理、器件诊断和实验选择的开放基准。当前任务族为集成光子学微环。给定一条直通功率谱和仪器价格表，参评者选择测量或停测、提交欠/过耦合概率，并预测未揭示的复传输。例如，已知相位参考时，2 个成本单位可以买近相位；标量相位有未知整圆偏置时，另付 1 单位的同扫参考才可能消歧。

[微环诊断卷定稿](docs/microring-exam/README.md) · [真实芯片外部验证](evaluations/microring_real_chips/README.md) · [同表微环诊断对照](evaluations/microring_evidence_controls/README.md) · [冻结 v0.3 后的第一次本地 Qwen 评测](evaluations/microring_qwen/README.md) · [第一次看懂一道微环题](evaluations/microring_qwen/first-case.md)

## R3 微环物理推理

给同一器件换一组测点，能否改变终端对单模失效的判断？用新模拟器件配对比较本机 Qwen、物理公式、候选拟合、工具与数值规则。三条历史实测仅作回放。[中文研究报告](evaluations/microring_physical_reasoning_r3/report.md) · [交互诊断页](evaluations/microring_physical_reasoning_r3/results/index.html) · [参评与独立复核](evaluations/microring_physical_reasoning_r3/README.md)

## R2 微环观测信息与可辨识性

在 R1 的 88 个密谱双谷窗中，历史开局保留 32 个，全窗均匀 49 点保留 67 个。实测回顾与 5,000 组独立模拟的结论分开报告。[八问报告](evaluations/microring_observability_r2/report.md) · [本地交互页](evaluations/microring_observability_r2/results/index.html) · [运行与复核](evaluations/microring_observability_r2/README.md)

## 从真实芯片的一道题开始

在仓库根目录运行以下命令，仅用 Python 标准库即可从 1,595 份公开提交重算两项主要统计，并检查概率平局时各方法给出了多少次唯一方向。

```bash
python3 -m evaluations.microring_real_chips.checks.public_statistics --out /tmp/optobench-chip-public
python3 -m evaluations.microring_real_chips.checks.verdict_consistency
```

要查看一个真实共振的测点、两支候选与 Qwen 的首次回答，可以按[公开示例与 R1 验收说明](evaluations/microring_real_chips/README.md)安装科学计算依赖。已发布的 319 条真实轨迹中，两项主检验的入组数均为 0；下一批芯片可先运行独立证据入组检查。

## v0.3 微环主动测量与可辨识性

开发、校准及正式基线均在本机离线运行。推荐 Python 3.13。下面命令从仓库根目录执行。

```bash
python3.13 -m venv .venv-v03
source .venv-v03/bin/activate
python -m pip install . -r benchmarks/microring_v02/requirements.txt
python -m unittest discover -s benchmarks/microring_v03/tests -v
python -m benchmarks.microring_v03 smoke
python -m benchmarks.microring_v03 development --workers 8
python -m benchmarks.microring_v03 freeze
python -m benchmarks.microring_v03 interact --fixture paid --budget 2 --out /tmp/optobench-paid.jsonl -- "$VIRTUAL_ENV/bin/python" "$PWD/examples/microring_v03.py"
python -m benchmarks.microring_v03 score --fixture paid --submission /tmp/optobench-paid.jsonl
python -m benchmarks.microring_v03 interact --fixture stop --budget 2 --out /tmp/optobench-stop.jsonl -- "$VIRTUAL_ENV/bin/python" "$PWD/examples/microring_v03.py"
python -m benchmarks.microring_v03 score --fixture stop --submission /tmp/optobench-stop.jsonl
```

输出文件须为新路径。也可直接用 score 读回 [付费示例](benchmarks/microring_v03/results/demo/paid.jsonl) 或 [停测示例](benchmarks/microring_v03/results/demo/stop.jsonl)。自己的客户端遵循 [JSONL 协议](docs/v0.3/protocol.md)。正式矩阵和第三方盲评由持有冻结绑定的裁判执行。实测需要同一套已核验的 v0.2 A/B 缓存，首次获取见下方 download 命令。

```bash
OPTOBENCH_V03_RESULTS=/tmp/optobench-v03-history python -m benchmarks.microring_v03 history
python -m benchmarks.microring_v03 sealed --workers 8
python -m benchmarks.microring_v03 measured
python -m benchmarks.microring_v03 external
python -m benchmarks.microring_v03 verify --workers 8
python -m benchmarks.microring_v03 resume-test
python -m benchmarks.microring_v03 plots
```

冻结提交中的 freeze 命令校验现有清单。公开克隆可运行 smoke、开发矩阵、实测和开发示例；复评已发布的正式封存分数还需本地私有绑定和原始会话分片。环境变量 OPTOBENCH_V03_BINDINGS、OPTOBENCH_V03_RUNS、OPTOBENCH_V02_STATE 分别指向绑定、v0.3 裁判分片、v0.2 原档缓存。verify 在独立目录生成结果并逐文件核对。可选的 external 只调用本机已安装的冻结 Ollama 模型。默认 CI 保留轻量回归。

[中文研究报告](docs/v0.3/report.md) · [预注册](docs/v0.3/preregistration.md) · [实测数据卡](docs/v0.3/data-card.md) · [开发选优](benchmarks/microring_v03/results/design) · [正式结果](benchmarks/microring_v03/results/sealed) · [阶段和退出码](STATUS.md)

## v0.2 实测回放与模拟压力测试

v0.2 使用独立的 Python 3.13 环境和入口。代码、数据许可、评分角色与安装细节见 [v0.2 研究报告](docs/v0.2/report.md) 和 [数据卡](docs/v0.2/data-card.md)。

```bash
python3.13 -m venv .venv-v02
source .venv-v02/bin/activate
python -m pip install -r benchmarks/microring_v02/requirements.txt
python -m benchmarks.microring_v02 run --suite smoke
python -m benchmarks.microring_v02 download --source both --raw-b
python -m benchmarks.microring_v02 plots --examples-only
python -m benchmarks.microring_v02 run --suite development --workers 4
python -m benchmarks.microring_v02 run --suite sealed --workers 4
python -m benchmarks.microring_v02 measured --raw-b
python -m benchmarks.microring_v02 score --submission benchmarks/microring_v02/results/third_party.jsonl --published-demo
python -m benchmarks.microring_v02 verify --suite sealed --workers 4
python -m benchmarks.microring_v02 plots
```

开发、封存、实测和可导出图件位于 [v0.2 结果目录](benchmarks/microring_v02/results/)。下载的校验缓存与裁判分片默认位于 `.optobench-v02/`，可通过 `OPTOBENCH_V02_STATE` 指定。新本地裁判首次运行封存矩阵时生成自己的密封参数组。 本机已有配置中指定 digest 的 Ollama 模型时，可运行 `python -m benchmarks.microring_v02 external-model`。单独冻结的上下文复测入口为 `python -m examples.microring_v02_ollama_retest`。

## v0.1 冻结基准

用于评测光学物理推理、器件诊断和实验选择的开放基准。v0.1 首个任务族是**集成光子学微环主动诊断**。

一题给出未知单总线微环的粗直通功率谱、噪声与校准信息，以及带价格的可选测量。参评者在预算 0、1、2 下分别决定测什么、何时停测，以及能否区分欠耦合与过耦合。有两种解释时可保留两条候选，可辨识时还需预测原器件在留出失谐处的复场。

例如 C 题的一个读数是 `φ=0 rad, T≈0.114, σ=0.002`。预算为 1 时，可选择模拟的环内衰减干预，读取新共振功率。提交中包含判定、欠耦合概率、累计成本、证据 ID 与复场预测。

## 安装和运行

从仓库根目录使用 Python 3.11 或更新版本。安装需要构建工具，评测和评分均在本地离线完成，无运行时第三方依赖或 API key。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python benchmarks/microring/run.py --suite smoke
python benchmarks/microring/run.py --suite full
```

`smoke` 采用开发集子集，默认 CI 运行轻量单元测试和 smoke。正式 `full` 跑五种实际对照及所有条件与预算，生成 `.optobench-runs/full/`。首次运行会校验 [冻结清单](benchmarks/microring/freeze.json) 并在裁判目录生成随机封存集。可审阅 [v0.1 汇总表](benchmarks/microring/results/v0.1/summary.md)、[逐题 JSONL](benchmarks/microring/results/v0.1/cases.jsonl) 和 [验收记录](docs/acceptance.md)。

## 提交答案

参评程序通过 stdin/stdout 交换 JSONL。每次选测前提交两分支的概率和预期读数，停测后提交最终答案。以下示例的拟合、选测和预测仅使用 Python 标准库。

```bash
python -m optobench interact --condition C --budget 1 --out .optobench-runs/third-party.jsonl -- python "$PWD/examples/third_party.py"
python -m optobench score --submission .optobench-runs/third-party.jsonl
python -m optobench replay-run --suite full
```

详见 [任务规范](docs/microring.md) 和 [第三方协议与裁判边界](docs/protocol.md)。v0.1 的观测和成绩均来自模拟。真实芯片的公开回放见[独立实测卷](evaluations/microring_real_chips/README.md)。
