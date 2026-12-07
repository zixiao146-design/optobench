# 第三方微环参评协议 v0.1

参评方提供任意可执行程序。裁判启动新进程，经标准输入输出交替交换 UTF-8 JSON，每行一个 JSON 对象。每次输出后刷新 stdout。所有程序使用同一协议。示例参评程序只依赖 Python 标准库。

## 初始化和可见数据

第一条裁判消息为 `type=start`，含协议名 `optobench.microring/0.1`、随机且仅本次会话有效的 `case_id`、条件 `condition`、`budget`、`remaining`、公开模型 `model`、待预测失谐 `prediction_phi_rad`、初始 `observations` 及动作表 `actions`。题间无历史消息或续接标识。

每个证据对象有临时 `id` 和 `source`；动作对象有 `action` 和 `cost`。二者都包含 `kind`、`phi_rad`、`unit`、`calibration`、`state` 和 `noise`。功率值为与失谐顺序对应的一维数组，复场值为 `[[实部, 虚部], ...]`。`noise.sigma_per_component` 是每个标量的标准差。`state=attenuated` 时包含临时衰减的 `loss_factor`。

## 请求动作、停止与提交

下例请求 C 的衰减后共振功率。在任一动作前，提供两个假设的概率及两个预期读数。顺序和维度取自动作表，每个标量也可以用闭区间 `[低, 高]` 表示。

```json
{"type":"measure","action":"loss_power","probabilities":{"under":0.5,"over":0.5},"expected":{"under":[0.23],"over":[[0.005,0.02]]}}
```

成功响应 `type=observation` 带有读数对象 `observation`、关联动作、`cached`、`remaining`、`cost_total` 和 `budget_exhausted`。缓存可重复读取同一证据 ID 并且不收费。在未停止前可以复用缓存，纯功率细扫和重复粗扫各有自己的缓存键。

随时可以发送 `type=stop`，同时上报 `probabilities: {"under":p,"over":1-p}`。成功响应为 `type=stopped`。裁判区分 `active_stop` 与 `budget_exhausted`，后者表示正的初始预算已全部花完。预算从零开始时，停测记录为 `active_stop`。

停测后发送一条 `type=submit`。下例用公开计算器从估计参数推导原始器件的复场。

```json
{"type":"submit","verdict":"under","p_under":0.99,"cost":1,"evidence_ids":["e0","e1"],"prediction":{"branch":"under","a":0.96,"t":0.98}}
```

`verdict` 可以是 `under`、`over` 或 `undetermined`，概率 `p_under` 在 [0,1]。必须引用已经看到的证据 ID，`cost` 必须与裁判一致。预测还可用 `"prediction":{"field":[[实部,虚部], ...]}`，按初始化中的失谐轴排序。弃答允许省略预测，或用 `"candidates":{"under":{...},"over":{...}}` 提交两条候选，使用同样的参数化或复场数组。可辨识题的联合成功要求唯一判定与有效预测。收到 `type=submitted` 后程序应退出。

错误回包为 `type=error`，带 `code`、`remaining` 和 `cost_total`。发错字段或数值用 `invalid_request`，动作不可用用 `action_not_available`，超预算用 `over_budget`。上述响应不消耗预算，也不返回观测。停测前提交、停测后继续动作分别返回 `not_stopped` 和 `already_stopped`。引用无效证据或成本不符返回 `unknown_evidence` 或 `cost_mismatch`。错误后可以修正重试。示例裁判每题最多接收 32 条消息、每行最多 128 KiB，默认进程时限 20 秒。格式错误的输入在记录中以错误类型代替原文。

## 本地裁判与回放

```bash
python -m optobench interact --condition C --budget 1 --out .optobench-runs/third-party.jsonl -- python "$PWD/examples/third_party.py"
python -m optobench score --submission .optobench-runs/third-party.jsonl
```

`interact` 导出带 `direction` 和 `message` 的逐事件 JSONL，裁判端保留该会话的绑定及记录摘要。`score` 根据绑定重放观测、校验事件、成本和抉择，再用独立真值计算分数。公开开发轨迹可通过显式的 `--development-case` 绑定回放。正式运行的完整裁判日志通过 `python -m optobench replay-run --suite full` 回放。

首次 `full` 在校验冻结清单后生成随机封存集。默认裁判目录为 `${XDG_STATE_HOME:-$HOME/.local/state}/optobench/microring-v0.1`，可用 `OPTOBENCH_JUDGE_DIR` 指定独立目录。正式重跑可复用同一份裁判数据；开放版本在新目录生成独立参数对。公开摘要包含封存数据的 SHA-256 承诺，公开逐题结果打乱排序并换用独立记录 ID。测试配对、数据文件、会话读数及提交过程只在裁判全量记录中留存。参评进程在新临时目录中运行，裁判仅通过 JSONL 给它题面和结果。离线实现的隔离边界是协议与本地文件权限，进程共享操作系统用户权限。本地封存适用于受控复现，正式盲榜需由独立裁判环境持有数据并运行提交。
