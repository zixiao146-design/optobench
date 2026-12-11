# 微环诊断的真实芯片外部验证

这份外部卷比较冻结的 Qwen 与确定性规则如何解读同一份真实微环直通谱。319 条匿名轨迹来自 9 项公开研究。一个端点需要独立的耦合方向和证据充分性，另一个需要有独立物理依据、并能在当前测点辨出的自然模式分裂。论文作者的解释、目标模式的独立证据和终端实际看到的读数逐项登记。[中文研究报告](report.md) · [正式诊断卷](../../docs/microring-exam/README.md) · [数据卡](data-card.md)

## 离线查看一例并复算统计

从 OptoBench 仓库根目录使用 Python 3.13。三例已附作者出处、真实开局与留出、原始请求和本机回复。运行示例会重新生成证据表，用存档回复完成解码、规则判定和预测数组核对。公开复算用匿名逐题 CSV，按芯片、器件和窗口分层重建风险与召回。

```sh
python3.13 -m venv .venv-real
source .venv-real/bin/activate
python -m pip install . -r benchmarks/microring_v02/requirements.txt
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
python -m evaluations.microring_real_chips smoke
python -m evaluations.microring_real_chips example --name coherent
python -m evaluations.microring_real_chips example --name published
python -m evaluations.microring_real_chips example --name engineered
python -m evaluations.microring_real_chips.checks.public_statistics --out /tmp/optobench-chip-public
```

公开输出包括 [每题五个终端的决定与留出误差](results/sessions.csv)、[逐芯片/观测条件成绩](results/chips.csv)、[终端不一致明细](results/discordant.csv)、[同覆盖选择及含边界的精确权重](results/diagnostics/direction-at-half.csv) 和 [两端点及质量门槛](results/summary.json)。三个例题分别取自独立 DUT 干涉方向证据、发表的双峰、工程化扰动。研究结论的有效分母见报告首页。

## 取得数据与核验

默认缓存为仓库根目录下的 `.optobench-real-chips`。也可把 `OPTO_REAL_STATE` 设为绝对路径。首次取得需要网络，后续的清点、回放、复评可离线运行。8 个完整 ZIP 合计 6,678,060,745 字节。另两个 ZIP 按成员取得 18 份文件，解压总量 1,203,999,040 字节。续传分片、索引和原始账本也会占用空间。

```sh
python -m evaluations.microring_real_chips download
python -m evaluations.microring_real_chips verify-download
python -m evaluations.microring_real_chips inventory
```

`sources.json` 记录完整归档的 DOI、作者、下载 URL 与校验和，`members.json` 记录选择性下载的成员。两个大 ZIP 的供方整档 MD5 保留作目录证据，其本机核验单位为 18 个实际下载的成员。历史 A/B 原档、同研究不同归档版与重复窗口单独去重。[作者及档内路径](sources.md) · [测量系列到原生成员](results/diagnostics/acquisitions.csv) · [检索回执](search-receipt.json)

## 裁判恢复和完整独立复评

本地交付的裁判缓存含原始文件、`binding-key.bin`、`blind/` 和 `runs/`。密钥用于匹配此前登记的匿名顺序。持有原密钥与已校验原档时，可重建丢失的 `blind/`。全部真实回复恢复后，`review` 从只读输入重建观测、四项标签、规则与两套模型分数，并逐文件比较正式输出。复评的输出目录须为空或尚未创建。

```sh
python -m evaluations.microring_real_chips.checks.reconstruct
python -m evaluations.microring_real_chips freeze
python -m evaluations.microring_real_chips run
python -m evaluations.microring_real_chips score
python -m evaluations.microring_real_chips review --out /tmp/optobench-chip-review
python -m evaluations.microring_real_chips.checks.evidence --out /tmp/optobench-chip-evidence
python -m evaluations.microring_real_chips.checks.requests --out /tmp/optobench-chip-wire
python -m evaluations.microring_real_chips.checks.visibility_figure --out /tmp/optobench-chip-figure
```

`run` 核对本机 Ollama 中量化模型的完整 digest，在已有账本上只执行尚未提交的组。每次请求先保存 intent，再保存首个回复或错误。一次正式的 SIGTERM/恢复试验及其指纹随独立复评记录交付。以下命令单独向本机 Ollama 发送一个模拟开发例，检测当前生成服务。它与读取已存回复得到相同分数是两种不同的检验。

```sh
python -m evaluations.microring_real_chips dev-probe
```

[初始搜集登记](search-plan.md) · [两端点预注册](preregistration.md) · [冻结观测与筛选设计](design.md) · [原档、代码、模型及绑定指纹](freeze.json) · [独立复评收据](results/verification.json) · [阶段日志](../../STATUS.md)

在本地归档中嵌入最终提交的完整 SHA，可在仓库根目录导出本次交付。归档内的报告保留相对链接。

```sh
mkdir -p .optobench-real-chips/delivery
git archive optobench-microring-real-chips STATUS.md docs/microring-exam evaluations/microring_real_chips | tar -x -C .optobench-real-chips/delivery
```
