# OptoBench v1.1 · 可靠使用光学求解器

给定器件参数、读数和计算预算，参评系统能否选对光学量和工作条件，调用求解器，判断结果并提交合格答案？主赛道允许每题最多 4 次动作，一次高层调用正确解决问题即可满分。参评者可以是程序或本机模型。

[离线能力报告](benchmarks/v11/results/index.html) · [研究结论与验收](docs/v1.1/report.md) · [六类例题](docs/v1.1/examples.md) · [工具协议](docs/v1.1/protocol.md) · [预注册](docs/v1.1/preregistration.md)

|器件|预测 predict|诊断 diagnose|设计 design|
|---|---|---|---|
|微环 ring|直通功率、复场网格|分支、有限谱形候选|功率轮廓、限参和场要求|
|MZI mzi|指定端口功率、相干场|相位正负、臂损耗|端口路由、双通道要求|

例如，给微环三个候选，在同样的测点采两组合法功率读数。发送 `{"op":"test"}`。一题返回相容编号 1、2，应答 `{"op":"final","values":[1,1,0]}`。另一题只有 3 符合，应答 `[0,0,1]`。两题共用一个母组。

## 安装

下面的命令从仓库或解压后的根目录执行。支持 macOS 和 Linux，Python 3.11 或更高版本。实测环境为 macOS 和 Python 3.13。公开压缩包内已有纯 Python wheel，以下安装可全程断网。

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install --no-index optobench-1.1.0-py3-none-any.whl
```

从 Git 源码安装时，前两行相同，最后一行改用 `python -m pip install .`。构建依赖见 [pyproject.toml](pyproject.toml)，运行时无第三方库依赖。

## 三个入口

**1　数值体验**　不需要模型、私有题库或凭据。

```bash
python -m optobench.v11 list
python -m optobench.v11 run --suite demo --participant B1 --out results/v11-demo
python -m optobench.v11 score --run results/v11-demo
python -m optobench.v11 report --run results/v11-demo
python -m optobench.v11 verify --run results/v11-demo
```

应通过 24/24。打开 `results/v11-demo/results/index.html`，展开逐题题面、调用、返回、终答及裁判。B0 用默认配置，B1 按工程要求配置相同工具。开发题可选 `--suite dev`，用 `--device`、`--task`、`--limit` 或从 0 编号的 `--shard 1/4` 筛选。

**2　本机模型单题**　需要本机 11434 端口上的 Ollama 及已安装的 llama3.2:3b。此命令实际发送生成请求，最多 5 次。

```bash
python -m optobench.v11 run --suite dev --device mzi --task predict --limit 1 --participant llama3.2:3b --track tools --out results/v11-model
python -m optobench.v11 verify --run results/v11-model
```

单题显示的是物理通过数。本轮开发抽查得到 0/1，命令运行及重放成功，详情见[失败轨迹](docs/v1.1/report.md)。可用本机完整标签或 qwen、gemma、llama。直接作答用 `--track direct`。同一目录按原配置恢复，未知发送不补发。模型 CLI 体验共用本地检查阶段的 12 次额度，所有发送都有持久账本。正式排程已完成。score、report、verify 不重新请求模型。

**3　公开复核**　只用 Python 标准库。复算匿名母组统计、同题边际、区间与资源账。

```bash
python scripts/verify_v11.py
```

## 接入第三方程序

[最小客户端](examples/v11_client.py)只按公开协议工作。每道题一个进程，读题后调用一次光学工具，再提交终答。只在本地运行可信客户端。

```bash
python -m optobench.v11 interact --suite demo --client examples/v11_client.py --out results/v11-client
python -m optobench.v11 score --run results/v11-client
python -m optobench.v11 verify --run results/v11-client
```

也支持导出与离线提交，信封格式和预算见[协议](docs/v1.1/protocol.md)。每次新试验用独立目录。脚本或权重摘要变化时不能续写旧试验。

## 裁判机完整复评

```bash
python scripts/verify_v11.py --full
```

默认读取 `.optobench-private/v11/archive/`，另存的只读快照可由 `OPTOBENCH_V11_HOME` 指定。必须有原题、随机键、设计见证、首次回复数据库和完整会话轨迹。公开包缺这些资料时命令会明确失败。见[档案与数据说明](docs/v1.1/data.md)。

## 版本和证据

当前入口为 `python -m optobench.v11`。原 `python -m optobench` 保持 v1.0 的协议。旧版全源码验收用独立检出 `6dcc4f6`。[v1.0 报告](docs/v1/report.md)和历史微环材料按原版保存。v1.1 评测两个紧凑物理模型，全部为模拟。真实芯片 E1、E2 主结论仍未验证。

[任务蓝图](docs/v1.1/spec.md) · [阶段记录](STATUS.md) · [MIT 署名与许可](LICENSE)
