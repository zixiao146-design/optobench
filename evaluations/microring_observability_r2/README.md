# OptoBench R2 · 微环观测信息与可辨识性

在相同 49 点预算下，诊断中有多少证据被连续留出块遮住？R1 的 88 个密谱双谷窗中，历史开局保留 32 个，全窗均匀保留 67 个。独立模拟的 1,676 个可配准目标中，两者各命中 25 个和 1,356 个。实测统计外观，模拟具有分裂真值。

[八问研究报告](report.md) · [离线实测谱交互页](results/index.html) · [逐来源回顾](real-results.md) · [八幅图及图注](figures.md) · [数据卡](data-card.md) · [预注册](preregistration.md) · [冻结清单](freeze.json) · [复评收据](results/verification.json)

## 在仓库根目录复核

使用完整 Git 历史，以下第一条只需 Python 标准库。它核验历史目录、预注册、开发和封存分母、每组 32 种结果、所有配对差、实际删点路径、主判据和交付摘要。图件和网页建议在本地打开。

```sh
python3 -m evaluations.microring_observability_r2.review
open evaluations/microring_observability_r2/results/index.html
```

便携页单文件涵盖 524 窗。先选 Wang-049，对照 M0、M1、M7，再选 Ulanov-00-004 查看两个谷为何都落入留出块。可切换方案和点数、放大、查读数、检查单点翻转、导出 CSV。M6 需要独立且经配准的复扫，现有真实记录均不满足。仅本机生成的完整版含 3,598 窗，须保留旁边的 `all-windows.data/`。定位点、归一化监测点和诊断点的计费区别见数据卡。

```sh
open .optobench-real-chips/r2/all-windows.html
python3 -m evaluations.microring_observability_r2.viewer_verify --all-windows
```

## 复算公开表与图

本机优先使用已有环境。其他机器可用 Python 3.13 创建虚拟环境，运行 `python -m pip install . -r benchmarks/microring_v02/requirements.txt`。以下命令每次使用新输出目录，不覆盖交付结果。

```sh
source ../optobench-microring-real-chips-r1/.venv-real/bin/activate
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
P=evaluations.microring_observability_r2
D=evaluations/microring_observability_r2/results
T="$(mktemp -d)"
python -m unittest "$P.tests" "$P.realtests"
python -m "$P.viewer_verify"
python -m "$P.realstats" --out "$T/real_statistics.json"
cmp "$D/real_statistics.json" "$T/real_statistics.json"
for split in development sealed
do
  python -m "$P.analysis" "$split" --out "$T"
  cmp "$D/$split-summary.json" "$T/$split-summary.json"
  cmp "$D/$split-paired.csv" "$T/$split-paired.csv"
done
python -m "$P.diagnostics" --out "$T"
cmp "$D/full-status.csv" "$T/full-status.csv"
cmp "$D/cross-tabs.json" "$T/cross-tabs.json"
python -m "$P.figures" --only 2 3 4 5 6 7 8 --out "$T/figures"
```

图 1 需原档。去掉 `--only` 和图号可重画全部。浏览器复核另需 Chrome 及能解析 Playwright 的 Node，命令为 `node evaluations/microring_observability_r2/viewer_check.cjs --all-windows`，运行环境见 [浏览器收据](results/viewer-check.json)。

## 使用本机缓存从头重建

沿用上面的环境变量。在 R2 工作树中从三个历史目录读取缓存。需要 macOS 自带的 bsdtar，脚本不下载原档。私有模拟种子文件只在最初执行 R2 的工作树中，SHA-256 与 `freeze.json` 核对。没有该文件仍可复算公开表、重新运行开发实验。禁止用新种子替代原封存集。

```sh
export OPTO_REAL_STATE="$PWD/../optobench-microring-real-chips/.optobench-real-chips"
export OPTO_FEAS_STATE="$PWD/../optobench-real-chip-feasibility/.optobench-real-chips/feasibility"
export OPTOBENCH_V02_STATE="$PWD/../optical-spec-agent/.optobench-v02"
SEED="$PWD/.optobench-real-chips/r2/sealed.seed"
T="$(mktemp -d)"
git worktree add --detach "$T/check" HEAD
(
  cd "$T/check" || exit 1
  python -m "$P.rebuild" --out "$T/new" --seedfile "$SEED" --workers 12 &&
  python -m "$P.review" --source "$T/new" &&
  python -m "$P.diagnostics" --source "$T/new" --out "$T/new" &&
  cmp "$D/full-status.csv" "$T/new/full-status.csv" &&
  cmp "$D/cross-tabs.json" "$T/new/cross-tabs.json" &&
  python -m "$P.figures" --out "$T/figures" &&
  diff -qr "$D/figures" "$T/figures"
)
git worktree remove "$T/check"
```

`rebuild` 先在独立目录从零生成封存和开发实验，再读取实测原件，核对 20 个产物。计时与摘要保存在新目录的 `receipt.json`。单独实测流程见[实测复核](real-results.md)。只运行模拟或恢复某个分片时使用同一 `--state` 和 `--out`。中断发生在单个分片内时，仅重算未落盘分片，损坏的已有分片会报错。初次研究曾在开发后执行 `python -m evaluations.microring_observability_r2.matrix freeze` 并先提交，现有冻结无需重新执行。

```sh
T="$(mktemp -d)"
python -m "$P.matrix" development --workers 12 --limit 4 --state "$T/state" --out "$T"
python -m "$P.matrix" development --workers 12 --state "$T/state" --out "$T"
python -m "$P.matrix" sealed --workers 12 --seedfile "$SEED" --state "$T/state" --out "$T"
python -m "$P.mask" sealed --seedfile "$SEED" --source "$T" --out "$T"
python -m "$P.viewer" --archive .optobench-real-chips/r2/real-view.json.gz --out "$T/index.html"
python -m "$P.viewer" --all-windows --workers 4
```

## 数据文件

|问题|对应产物|
|---|---|
|哪个来源、窗口、通道，缺哪些测量|[原档审计](results/real/audit.json) · [窗口索引](results/real/inventory.csv)|
|实测误差、点数、敏感性|[逐方案](results/real/metrics.csv) · [汇总](results/real/summary.csv) · [逐点](results/real/loocv.csv) · [压力试验](results/real/sensitivity.csv)|
|测试块和保护带|[实测删点](results/real_removal.csv) · [模拟删点](results/sealed-removal.csv) · [实测分层区间](results/real_statistics.json)|
|模拟正式结果|[开发](results/development.csv.gz) · [封存](results/sealed.csv.gz) · [每组差值](results/sealed-paired.csv) · [正式推断](results/sealed-summary.json)|
|物理对称与密谱仍漏检|[分组登记](results/full-status.csv) · [事后交叉表](results/cross-tabs.json)|

压缩 CSV 是计分后的研究表，禁止将其直接给未来参评者。每个 group 的 M0 行另含裁判侧模拟参数、首扫摘要、方向孪生与 Rold 结果。morph 表示盲检，visible 表示命中裁判的同一对谷，eligible 为可配准分母。alarm、corrected_alarm 分别为原拟合与探索复拟合的分裂模型选择。缺测留空，待定为 −1。M6 额外验证读数在 validation_cost 列，所有方案公共的 97 点验证仅用于评分。实测表的空值与 short、insufficient_wings 需一并读取。
