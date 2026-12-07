# OptoBench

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

详见 [任务规范](docs/microring.md) 和 [第三方协议与裁判边界](docs/protocol.md)。v0.1 的观测和成绩均来自模拟。真实芯片的公开测量回放留待下一阶段。
