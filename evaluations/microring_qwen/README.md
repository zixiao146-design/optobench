# 冻结 v0.3 上的本地模型评测

微环给出的同一批读数，数值终端、原 Qwen、看到两候选残差表的 Qwen、看到同格式读数复述的 Qwen 会作出怎样的判断？A–D 共享预算、动作轨迹与公开拟合器，一个物理组在主比较中只计一次。正式输入和回复均来自本机 Ollama；结果目录与 v0.3 基准独立。

[第一次看懂一道微环题](first-case.md) · [已知 21 组的逐项诊断](historical-diagnosis.md) · [确认性问题与冻结条件](preregistration.md) · [冻结清单](freeze.json) · [中文研究报告](report.md) · [分阶段结果与区间](tables.md)

## 安装与公开复演

在仓库根目录执行下列命令。公开付费/停测例、纸面候选顺序回归与已发布的推理包都能在普通克隆上复核。完整绑定只交给本地裁判。

```bash
python3.13 -m venv .venv-v03
source .venv-v03/bin/activate
python -m pip install . -r benchmarks/microring_v02/requirements.txt
python -m evaluations.microring_qwen example
python -m unittest discover -s evaluations/microring_qwen/tests -v
python -m evaluations.microring_qwen.checks.published_scores
python -m evaluations.microring_qwen.checks.decisions
python -m evaluations.microring_qwen.checks.public_trace success
python -m evaluations.microring_qwen.checks.public_trace failure
python -m evaluations.microring_qwen.checks.public_trace selection
```

公开轨迹验证从真实开局重放动作、仪器读数及费用，从原始回复重建判定与预测数组。对全部器件用隐藏留出场独立打分需要只读绑定。样本不足以满足预设轨迹条件时，入口返回实际事件数。[逐组配对与各阶段指标](results/blind) · [四臂风险–覆盖](results/blind/risk-coverage.svg)

## 裁判端复现

默认的私有目录为仓库根下的 `.optobench-model-eval`。其中 `assignment.json` 是正式绑定，`blind/<匿名组号>` 包含完整请求、原始响应或错误以及动作轨迹。`freeze.json` 只公布承诺。正式推理限定本机 11434 端口和已冻结的模型 digest。原研究人员保存的 v0.3 历史分片另由 `OPTOBENCH_V03_RUNS`、`OPTOBENCH_V03_BINDINGS` 指定。路径缺失时报错，使用原文件核对 SHA-256 即可恢复。

```bash
python -m evaluations.microring_qwen history
python -m evaluations.microring_qwen.checks.legacy_inputs
python -m evaluations.microring_qwen pilot
python -m evaluations.microring_qwen promptcheck
python -m evaluations.microring_qwen design
python -m evaluations.microring_qwen freeze
python -m evaluations.microring_qwen blind
OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python -m evaluations.microring_qwen verify --receipt /tmp/optobench-qwen-rescore.json
python -m evaluations.microring_qwen.checks.requests
python -m evaluations.microring_qwen replay --trace success
python -m evaluations.microring_qwen replay --trace failure
python -m evaluations.microring_qwen replay --trace selection
OPTO_MODEL_STATE="$(mktemp -d)" python -m evaluations.microring_qwen live
```

每个终端请求有一条持久化的发送意图。SIGINT 后当前组写完，复用相同私有目录再运行 `blind` 即可接续。已发送而未收到的请求保留失败；重新生成的文字与旧回复分开存放。`verify` 不联系模型，逐次解析原回复、重放裁判、对已发布的所有分片摘要和表逐字节核验。`live` 在独立开发组发一个真实新请求，需要新的可写状态路径。后续会话从阶段日志最后一条完成记录进入。[阶段耗时与实际复评命令](../../STATUS.md)

`results/history` 为既有 21 组，`results/design` 为样本精度、资源和中断试验，`results/blind` 为本次正式结果及脱敏轨迹。公开组表与个案是评后材料；正式组、等价改写及模型回复严禁用于日后训练。定向耦合器保留封存。
