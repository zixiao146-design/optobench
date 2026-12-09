# 用同一张表检验微环诊断

冻结的 v0.3 数值选测器决定买什么观测。本实验把同一张表分别交给 Qwen 和可以逐行复算的残差规则，分别评分耦合方向、证据是否够用、单模能否解释数据。输入均为新的模拟微环。旧实验、预算和模型权重沿用冻结版本。456 个新器件已完成盲评和独立复评。主样本 102 个实际可见分裂中，扩展表 Qwen 检出 0 个，同表数值规则检出全部 102 个。

[中文研究报告](report.md) · [逐臂指标、原始比例与区间](tables.md) · [上一轮实际发给模型的列](historical-evidence.md) · [预注册与阈值](preregistration.md) · [冻结清单](freeze.json) · [分阶段执行记录](../../STATUS.md)

## 公开复评

从仓库根目录用 Python 3.13 和 v0.3 的依赖执行。公开复算与轨迹复演在本地 CPU 运行。

```bash
python3.13 -m venv .venv-controls
source .venv-controls/bin/activate
python -m pip install . -r benchmarks/microring_v02/requirements.txt
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python -m evaluations.microring_evidence_controls smoke
python -m evaluations.microring_evidence_controls history-example
python -m evaluations.microring_evidence_controls score
python -m evaluations.microring_evidence_controls.checks.case_view split-both_wrong
python -m evaluations.microring_evidence_controls example --name dual-gain
python -m evaluations.microring_evidence_controls.checks.reader_cases replay --name qwen-only-vs-threshold
```

`score` 从匿名逐组提交复算主比较、置信区间和逐题联合判据。`example` 用公开观测、原始提示/答复及共同展开器重算实际提交；如果指定类别没有事件，返回零计数。可用的名字为 `dual`、`split`、`branch_vs_min` 搭配 `-gain`、`-regression`、`-both_wrong`。[各类例子的分母及组号](results/blind/examples/index.json)

[程序与 Qwen 逐决定重合](results/diagnostics/decision-agreement.csv) · [逐器件独过清单](results/diagnostics/discordant-devices.csv) · [规则检出分裂的收益与漏报](results/reader-cases/examples/index.json)

## 保管绑定者执行真实评测

```bash
python -m evaluations.microring_evidence_controls history
python -m evaluations.microring_evidence_controls development
python -m evaluations.microring_evidence_controls pilot
python -m evaluations.microring_evidence_controls modelcal
python -m evaluations.microring_evidence_controls design
python -m evaluations.microring_evidence_controls freeze
python -u -m evaluations.microring_evidence_controls blind
python -m evaluations.microring_evidence_controls verify --receipt /tmp/optobench-controls-receipt.json
OPTO_CONTROLS_STATE="$(mktemp -d)" python -m evaluations.microring_evidence_controls live
```

冻结后的 `freeze` 校验现有承诺。`blind` 要求已提交的清单及哈希对应的原绑定，读取既有分片或从断点继续。真实推理仅访问本机 Ollama 的 11434 端口。Ctrl-C 后当前组写完并退出 130。发送意图已落盘而回复缺失时记录首次结果未知。完整复评 `verify` 从只读的 `assignment.json` 与 `blind/<组号>` 下的真实请求、回复和轨迹重算评分。私有目录默认为仓库根下的 `.optobench-evidence-controls`，可由 `OPTO_CONTROLS_STATE` 指向只读副本。历史审计还需上次的 `.optobench-model-eval`。公开评分和公开示例可以脱离这些私有文件运行。

[逐组决定、实际场数组摘要](results/blind/groups.csv) · [配对差](results/blind/paired-groups.csv) · [区间与主检验](results/blind/comparisons.csv) · [自然计数与冻结加权估计](results/blind/performance.csv) · [校准与资源估计](results/design/plan.json)

逐组表和示例是评后的裁判输出。请求中只有题面、仪器、已购到的读数和公开拟合结果。正式器件、衍生改写、真实回复与封存录本禁止用于未来训练。定向耦合器与未来新芯片数据保留独立盲测资格。

## 干净检出复核完整交付

实际复评在结果提交 `9167cf51ab0f0931b9adcd5966e7239b337c09a0` 完成。以下从已有完整原始账本的工作根运行。示例在临时目录新建 Python 环境，输出可以与发布物核对。本机离线复验时额外设置了 PIP_NO_INDEX=1 和指向现有轮子缓存的 PIP_FIND_LINKS。

```bash
QC=$(mktemp -d)
git worktree add --detach "$QC/repo" 9167cf51ab0f0931b9adcd5966e7239b337c09a0
python3.13 -m venv "$QC/venv"
(cd "$QC/repo" && "$QC/venv/bin/python" -m pip install . -r benchmarks/microring_v02/requirements.txt)
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
mkdir "$QC/readonly"
cp .optobench-evidence-controls/assignment.json "$QC/readonly/"
cp -R .optobench-evidence-controls/blind "$QC/readonly/"
chmod -R a-w "$QC/readonly"
(cd "$QC/repo" && OPTO_CONTROLS_STATE="$QC/readonly" "$QC/venv/bin/python" -m evaluations.microring_evidence_controls verify --receipt "$QC/rescore.json")
(cd "$QC/repo" && "$QC/venv/bin/python" -m evaluations.microring_evidence_controls score)
```

需要同时核验原始请求、表、回放和一次真实独立开发请求时，在该干净工作树执行 `python -m evaluations.microring_evidence_controls.checks.clean_review --work "$QC/review" --receipt "$QC/review.json"`，并设置同一只读 OPTO_CONTROLS_STATE。最终还在交付分支核验评后补充录本。完整命令、退出码与实耗随收据发布。[干净复评收据](results/verification.json)
