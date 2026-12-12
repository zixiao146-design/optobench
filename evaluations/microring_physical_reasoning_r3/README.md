# OptoBench R3｜微环物理推理

同一器件的功率出现两个谷，可能来自背散射，也可能是另一条横模。R3 让参评者分别回答看见什么、单模是否够用、还应保留哪些机制，以及方向是否有充分证据。主测量为全窗口 49 点，历史掩码、更多测点和重扫另计。

[中文报告](report.md) · [离线交互页](results/index.html) · [论文图与源表](figures/) · [预注册](preregistration.md) · [冻结清单](freeze.json) · [数据卡](data-card.md) · [模型卡](model-card.md) · [基线](numerical.md) · [评分](scoring.md) · [错误标记](error-taxonomy.md) · [复核收据](verification.json)

## 先复核，再看单题

从仓库根目录执行。下式仅需 Python 标准库，从公开逐行文件独立复算分母、提交映射、决策、配对与计费。无需模型或私有材料。

```sh
python3 -m evaluations.microring_physical_reasoning_r3.independent --out "$(mktemp -d)/independent.json"
```

双击 `results/index.html`。模拟窗口在裁判侧显示反事实与可见性，三条实测窗口只显示已有证据与历史首答。页面内嵌观测和候选，离线可用，不连接模型。用于研究的正式题、回复和派生材料禁止进入训练数据。

## 环境与公开重建

在有 Git 历史的本地工作树，使用 Python 3.13 和既有科学环境锁定版本。以下命令使用新临时目录。

```sh
T="$(mktemp -d)"
python3.13 -m venv "$T/venv"
source "$T/venv/bin/activate"
python -m pip install . -r benchmarks/microring_v02/requirements.txt
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
P=evaluations.microring_physical_reasoning_r3
D=evaluations/microring_physical_reasoning_r3
python -m unittest "$P.tests_physics" "$P.tests_numeric" "$P.tests_protocol" -v
python -m "$P.matrix" check --state "$T/check" --out "$T/smoke"
python -m "$P.participant" --index 4 --arm Q-C > "$T/development-request.json"
python -m "$P.review" --out "$T/public"
```

最后一步重算统计与 HTML 并逐件比较哈希。加 `--plots` 还会重画八幅图，要求同字体和依赖。公开核对验证已发布决策与计分列，隐藏数组及实际 HTTP 主体仍需裁判档案。开发数值可用 `python -m "$P.matrix" development --state "$T/dev" --out "$T/development"` 从零计算。用相同目录重复可断点续跑。

## 怎样参加

`participant` 默认只生成一个匿名开发请求。可用 `--arm Q-A`、`Q-B`、`Q-C`、`Q-D`、`Q-E` 或 `Qold` 切换条件，`--index 0` 至 `5` 选择器件。由外部程序按返回的 format 交付 JSON，模型端只接收 messages。D 首答额外选择 fit、residual、compare 中的一项。公共工具包和单题接口见 [baselines.py](baselines.py)、[messages.py](messages.py)、[trial.py](trial.py)。工具只计算本题公开拟合，计分端从不放入上下文。

若另行试验已安装的本地 Ollama 模型，可在开发命令中同时提供 `--live "$T/local-dev" --model "$MODEL" --digest "$DIGEST"`，指定真实本地名称和完整摘要。相同目录复用首答。替换模型不会重写正式研究。开发预试单独保存，禁止对正式题重抽或补发。

## 裁判侧私有复评与恢复

须持有冻结分片、封存种子承诺对应的私有文件、开发预试与首次回复账本。原研究工作树默认读 `.optobench-real-chips/r3`，异地检出设置 `OPTO_R3_STATE` 指向只读副本。没有原件时仅做公开复算，禁止生成替代材料。

```sh
python -m "$P.lock" verify
python -m "$P.review" --private --plots --out "$T/full-review"
```

私有复评重新构造每个物理器件和每次可见拟合，逐分片比较隐藏响应、观测与裁判，按原始计时重算所有逐题行，重新渲染请求、核对绑定、解析首答与工具结果、计算统计和网页。全程无推理。原研究先执行 `python -m "$P.lock" freeze`，在提交 `2d3fcc6dad894fd9d42d6f0723be3421c10c9e9c` 锁定日程后才启动数值和模型。以下列出实验室原始执行顺序，供已有研究断点接续。只有 run 可以发送正式本机请求，完整复评用上面的 review。

```sh
python -m "$P.matrix" sealed --workers 12
caffeinate -i python -u -m "$P.blind" run
python -m "$P.blind" score
python -m "$P.independent"
python -m "$P.analysis"
python -m "$P.diagnostics"
python -m "$P.audit"
python -m "$P.showcase"
python -m "$P.viewer"
python -m "$P.figures"
node "$D/viewer_check.cjs"
```

浏览器验收需本机 Chrome 及 Node 可解析的 Playwright。首次停止信号让进行中条目落盘。只有意图未收到正文时视作失败。模型调用明细在 `responses.jsonl.gz`，复制出的 D0、J 评分行不增加请求。仅 `costs.csv` 中 additive=1 的行能相加还原推理账单。按同一方案选择多臂重复展示的测量成本也不表示对同一器件真正重采。

## 结果导航

- [主比较](results/comparisons.json)与[桥接交叉表](results/bridge.json)给配对差及校正区间。[逐组配对](results/paired.csv.gz)可复算全部四项主差。
- [比率](results/metrics.csv)、[均值](results/means.csv)、[机制混淆](results/confusion.csv)、[风险覆盖](results/risk_coverage.csv)。scope=numeric 为 5,000 组，main 为各方案的预设前缀，比较主条件取 M1-49 和 view=all。其他方案看 [辅助配对](results/auxiliary.json)，不同方案的模型分母不尽相同。
- [事后诊断](results/diagnostics.json)、[稳健性](results/robustness.csv)、[次序](results/display.json)、[错误及重叠](results/error_rates.csv)、[无效行](results/invalid.json)、[案例索引](results/examples.json)、[推理费用](results/costs.csv)、[拟合审计](results/audit.json)。无效行可能包含工具初答与终答，唯一失败条目见[独立收据](results/independent.json)。
- [全部数值行](results/sealed-numeric.csv.gz)、[模型及联合行](results/models.csv.gz)、[首次回答](results/responses.jsonl.gz)、[账本摘要](results/ledger.json)。研究输出仅供赛后审计，第三方参评请从公开观测端开始。
