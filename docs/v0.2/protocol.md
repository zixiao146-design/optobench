# 微环 v0.2 参评协议与冻结规则

从仓库根目录运行 `python -m benchmarks.microring_v02 interact --out submission.jsonl -- python examples/microring_v02.py`。进程从标准输入接收一行开局对象，标准输出每行一个 JSON 对象，发送后读一行裁判响应。每题为新会话。实测和模拟使用同一协议。

- `start` 提供预算、初始功率、动作成本及测点、公开的仪器条件和仅有位置的留出轴。功率为归一化强度，场为实部和虚部， 相位为 rad。实测的内部 rad 轴仅是已声明的线性坐标，原参考频率与 MHz 变换记在裁判索引。
- `measure` 包含 `action`、`p_under`、两分支的 `expected` 数组和 `holdout_expected`。后者按 `under`、`over` 各给出按留出轴排序的 `power` 和 `phase` 数组。响应 `observation` 含读数、开销和是否缓存。不可用、超预算、维度或概率无效均返回确定性错误，裁判不给出读数。
- `stop` 区分主动停测与预算恰好耗尽。`submit` 含 `verdict`（`under`、`over` 或 `undetermined`）、`p_under`、`model`（`single_sufficient`、`mismatch` 或 `undetermined`）、`cost`、`power`、`phase`、`field`。每种预测均覆盖整个留出轴，数值应有限，复场用 `[[Re, Im], ...]`。
- 只允许测到当前题的观测。`reference` 在模拟中是独立仿真参考。在实测中是已有记录的 DUT 翼部共同锚点，假定平滑背景时只能估计相对参考。不能追加未录制干预。绝对复场缺证的实测记录只评分功率和可追溯相位。
- `score` 独立重建题面、动作结果、成本和轨迹。使用 `--published-demo` 可直接评分公开开发示例。普通提交使用裁判端本机会话绑定。输入与预测在返回读数前记录。公有封存成绩的聚类 ID 是发布标识，无法作为题目 ID 提交。
