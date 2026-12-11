# 微环诊断的真实芯片外部验证

这份外部卷比较冻结的 Qwen 与确定性规则如何解读同一份真实微环直通谱。319 条匿名轨迹来自 9 项公开研究。一个端点需要独立的耦合方向和证据充分性，另一个需要有独立物理依据、并能在当前测点辨出的自然模式分裂。论文作者的解释、目标模式的独立证据和终端实际看到的读数逐项登记。[中文研究报告](report.md) · [正式诊断卷](../../docs/microring-exam/README.md) · [数据卡](data-card.md)

## 离线查看一例并复算统计

从 OptoBench 仓库根目录使用 Python 3.13。三例已附作者出处、真实开局与留出、原始请求和本机回复。R1 的公开回放核验存档，并检查本机重新生成的数值和判定。公开统计复算只用 Python 标准库，按芯片、器件和窗口分层重建风险与召回。

```sh
python3.13 -m venv .venv-real
source .venv-real/bin/activate
python -m pip install . -r benchmarks/microring_v02/requirements.txt
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
python -m evaluations.microring_real_chips smoke
python -m evaluations.microring_real_chips.checks.portable_example --name coherent
python -m evaluations.microring_real_chips.checks.portable_example --name published
python -m evaluations.microring_real_chips.checks.portable_example --name engineered
python -m evaluations.microring_real_chips.checks.public_statistics --out /tmp/optobench-chip-public
python -m evaluations.microring_real_chips.checks.verdict_consistency
```

公开输出包括 [每题五个终端的决定与留出误差](results/sessions.csv)、[逐芯片/观测条件成绩](results/chips.csv)、[终端不一致明细](results/discordant.csv)、[同覆盖选择及含边界的精确权重](results/diagnostics/direction-at-half.csv) 和 [两端点及质量门槛](results/summary.json)。三个例题分别取自独立 DUT 干涉方向证据、发表的双峰、工程化扰动。研究结论的有效分母见报告首页。

便携回放先按[冻结收据](results/verification.json)校验整个示例的 SHA-256，再核对请求与首答的绑定。本机重新拟合时，连续光学预测允许绝对误差 `1e-6`，扩展表中折外 χ² 和 RMS 两个数值允许绝对误差 `5e-5`，两项相对容差均为零。原始测点、候选顺序、分支决定、分裂判断和 `p_under` 均须一致。需要在原参考环境复验逐字节的重新生成结果时，可使用 `python -m evaluations.microring_real_chips example --name coherent`。

### R1 补充行为统计

以下统计覆盖每种方法看到的同一组固定功率窗口。概率平局定义为 `p_under = 0.5`，唯一方向读取原生 `verdict` 栏。此指标可以在没有独立方向真值的窗口计算。

| 终端 | 合法窗口 | 唯一方向 | 其中概率平局 |
| --- | ---: | ---: | ---: |
| 原表 Qwen | 304 | 90 | 75 |
| 原表阈值规则 | 304 | 0 | 0 |
| 扩展表 Qwen | 304 | 195 | 188 |
| 扩展表阈值规则 | 304 | 0 | 0 |

### R1 的两个方向分数

独立仪器若确认某环过耦合，但该题实际给定的测点已有独立证据证明不足以消歧，强制选择“过”在 **direction_only** 中方向错误记 0，在 **E1** 中无依据归因记 1。只有方向标签的题进入方向统计；仅有独立不足证据的题也可进入 E1。仍使用原预注册的 50% 覆盖、概率并列规则和芯片权重。以下命令用新口径复算历史公开表，得到 57 个方向已知窗口以及两个为零的主分母。

```sh
python -m evaluations.microring_real_chips.checks.public_statistics_r1 --out /tmp/optobench-chip-r1-recount
python -m unittest discover -s evaluations/microring_real_chips/tests -v
```

新入组数据的独立复算收据同时列出 `direction_half_risks` 和 `e1_half_risks`。两栏均按芯片等权选满 50% 的质量，各自的端点没有合资格窗口时记为 `null`。

在 Apple M4 Max 上的回放、评分反例、模拟入组与冻结原档复评均已实跑。[R1 本地验收记录](r1-acceptance/README.md)

### 下一批芯片如何入组

先用四个**合成格式样例**试运行。以下命令生成一份可参照的清单、测量 CSV、裁判凭据和入组收据，全程可离线。

```sh
study_dir=$(mktemp -d)
python -m evaluations.microring_real_chips.checks.intake_demo --out "$study_dir/packet"
python -m evaluations.microring_real_chips.checks.intake --manifest "$study_dir/packet/manifest.json" --input-hashes
python -m evaluations.microring_real_chips.checks.intake --manifest "$study_dir/packet/manifest.json" \
  --out "$study_dir/bound" > "$study_dir/intake-receipt.json"
cat "$study_dir/intake-receipt.json"
```

四个样例中三例入组，分别提供分支、可见分裂和单模阴性证据，第四例缺少独立标签。收据按端点列出窗口、独立芯片、团队和来源数。同一个窗口可以计入不同端点。详细排除原因在裁判目录的 `bound/intake-report.json`。

正式清单使用 `purpose="prospective"`。每个窗口登记芯片的全局身份、器件、模式、工况、原始频率坐标与功率 CSV 的文件指纹。独立证据写明复核人、物理依据、采集批次、通道和文件指纹。`--input-hashes` 给出实际呈现给参评者的轨迹指纹，供裁判在登记“证据充分或不足”时引用。程序检查这些绑定、重复样本、通道重用和自然分裂在开局点上的可见性。独立凭据的物理解释由具名复核人承担。历史芯片和工程正例保留在原卷。当前入组使用冻结的最多 49 个开局测点。[清单字段与证据格式](checks/intake-format.md)

正式数据入组后封存收据，参评端只接收 `bound/inputs/` 中的观测。在装有冻结 Ollama 模型的机器上，将下列 `study_dir` 指向该批**真实新芯片**的目录。运行器对每道题收集两份 Qwen 首答和同表规则的决定，重启时沿用已经落盘的记录。对运行器登记的批次，评分器用首条请求前保存的 `binding_sha256` 复核当前公开观测、裁判凭据及首发请求和首答，再输出逐窗分数、两项方向风险和可信阴性的片级误报计数。

```sh
binding_sha=$(python -c 'import json, sys; print(json.load(open(sys.argv[1]))["binding_sha256"])' "$study_dir/intake-receipt.json")
python -m evaluations.microring_real_chips.checks.run_r1 --bound "$study_dir/bound" \
  --expected-binding "$binding_sha" --runs "$study_dir/runs"
python -m evaluations.microring_real_chips.checks.scoring_r1 --bound "$study_dir/bound" \
  --expected-binding "$binding_sha" --runs "$study_dir/runs" --out "$study_dir/scores"
python -m evaluations.microring_real_chips.checks.public_statistics_r1 \
  --results "$study_dir/scores" --out "$study_dir/recount"
```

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
