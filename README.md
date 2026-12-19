# OptoBench v1.0

用于评测光学物理推理、器件诊断和实验选择的开放基准。v1.0 让模型或外部程序在同一批集成光子学问题上预测响应、判断哪些解释仍可能、交付可验证的设计。直接作答与工具辅助分别计分。

[离线能力报告](benchmarks/v1/results/index.html) · [中文结果与验收](docs/v1/report.md) · [六道例题](docs/v1/examples.md) · [题面、提交与评分](docs/v1/protocol.md) · [预注册](docs/v1/preregistration.md)

例如，微环在 0 和 0.07 rad 的归一化功率分别为 0.46597656、0.61613434。三组候选中，后两组互换了环内场保留系数与自耦系数，功率完全相同。应提交 `{"op":"final","values":[0,1,1]}`，保留两种解释。

|器件|分析预测 predict|诊断推断 diagnose|目标设计 design|
|---|---|---|---|
|微环 ring|直通功率、校准复场|耦合分支、谱形机制|凹陷轮廓、复场目标|
|马赫–曾德尔干涉仪 mzi|互补端口、相干复场|相位符号、两臂损耗|功率路由、复场目标|

## 第一次运行

在仓库或解压后的根目录操作。使用 Python 3.11 及以上版本，已在 macOS 的 Python 3.13 验收。安装需要构建工具。演示只用标准库，无需模型、密钥或私有档案。

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -m optobench list
python -m optobench run --suite demo --participant numerical --out results/demo
python -m optobench score --run results/demo
python -m optobench report --run results/demo
python -m optobench verify --run results/demo
```

运行后打开 `results/demo/results/index.html`。解析参考应通过 12/12。每行显示成功数和分母，向右查看成本和失败原因，页末展开例题。`score` 和 `report` 从存档重新计算，`verify` 比较已存收据和逐题得分。这三步不发送模型请求。

## 选题和接入模型

```bash
python -m optobench run --suite dev --device ring --task diagnose --limit 1 --participant numerical --out results/one
python -m optobench run --suite dev --device mzi --task design --shard 1/4 --participant simple --out results/shard
```

`--shard i/n` 从 0 编号，在筛选后的题目中每隔 n 题取一题，再应用 `--limit`。每个配置使用单独输出目录。中断后原命令原目录续跑，已有回复原样保留。已记录发送意图但缺失回复的请求标记为 `send_unknown`，不补发。用新目录可进行独立新实验。

以下一题要求本机 Ollama 在 127.0.0.1 的 11434 端口服务，已有完整标签 `llama3.2:3b`。

```bash
python -m optobench run --suite demo --device mzi --task predict --limit 1 --participant llama3.2:3b --track tools --out results/model
python -m optobench verify --run results/model
```

- `--participant` 可用 `simple`、`numerical`、本机 Ollama 标签或 `openai:模型名`。最后一种需自行设置 `OPTOBENCH_OPENAI_BASE` 至含 `/v1` 的兼容服务地址，按需设置 `OPTOBENCH_API_KEY`。本次用模拟传输测试兼容接口，正式模型均用本机 Ollama。
- 默认 `direct` 一次终答。`tools` 最多四次调用，第五次回复必须终答。工具按题提供正向计算、拟合或可见锚点验证，不能查询设计留出点。费用分列生成、token、时间、工具、计算点和解析逆解。
- `demo` 有 12 道展示题，`dev` 有 192 个独立开发组。公开 JSONL 在 [benchmarks/v1](benchmarks/v1/)。`v1-test` 有 384 个独立组，运行端需持有与[划分摘要](benchmarks/v1/splits.json)匹配的裁判档案，可用 `OPTOBENCH_V1_BANK` 指定。普通参评者只通过题面和允许工具接触本题。

## 独立参评

[最小客户端](examples/v1_client.py)只读公开 JSONL，使用标准库计算 MZI 输出。每行提交原题 id 和原样终答字符串。只导入完整信封，缺题按未答计入。以下步骤在首次演示之后执行，导出文件需用新路径。

```bash
python -m optobench export --suite demo --device mzi --task predict --out results/questions.jsonl
python -I examples/v1_client.py < results/questions.jsonl > results/answers.jsonl
python -m optobench submit --suite demo --device mzi --task predict --answers results/answers.jsonl --out results/client
python -m optobench score --run results/client
python -m optobench verify --run results/client
```

## 读成绩和复核

预测按场或功率分量 RMSE ≤ 0.02。诊断须准确给出所有相容候选。设计要求参数合规、公开锚点和另八个验证点的 RMSE 各 ≤ 0.02。无效答复留在分母。每格 64 个测试组，两种题型各 32 个。六格等权，每个赛道单独比较。

```bash
python scripts/verify_v1.py
python -m unittest discover -s tests -v
```

公开核验检查冻结摘要，从匿名分数复核分母、成功率、成本和同题得失。裁判机保留原题和首答时可执行 `python scripts/verify_v1.py --full` 再从原档逐题评分。详见[本地验收与资料边界](docs/v1/report.md)。公开包不含权重、私有测试题、设计真值或原始模型账本。

## 历史研究

本轮成绩来自参数化模拟。实测材料及微环主动选测独立保存。完整仓库中，v0.1 至 v0.3 见 `benchmarks/microring*` 和 `docs/v0.2`、`docs/v0.3`。真实芯片卷、R2、R3、R3.1 分别见 `evaluations/microring_real_chips`、`microring_observability_r2`、`microring_physical_reasoning_r3`、`microring_r31_audit`。旧题仅供回归或历史解读。旧版完整冻结重放使用原版本检出，历史说明保存在提交 `4739e27` 的 README。v1.0 发布包聚焦本版可运行材料。

[MIT 许可证及署名](LICENSE) · [一页总纲](docs/v1/overview.md) · [本地记录](STATUS.md)
