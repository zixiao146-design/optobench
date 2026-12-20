# OptoBench · PIC Core R3-rev1

本地冻结版 OB-PIC-3.1，pic-models 3.1.0，pic-core 1.0.1。研究问题是有限带噪观测还能支持哪些光学解释，以及看过设计检查后应否交付。旧 OB-PIC-3.0 单独保留。

**先看结果**　[中文报告](report.md)　[离线交互图](../../artifacts/pic_core_r3_rev1/index.html)　[变更](changes.md)　[协议](../../artifacts/pic_core_r3_rev1/protocol.md)　[恢复点](STATUS.md)

新卷 256 个独立合成母组，3,984 条含预算和重复的记录，1,239/1,242 次域内诊断定论。另有历史 42 件实测回顾和双 MZI、MZI 与环的 24 个级联规格。原始模型首答已存档。下面的所有复核命令均为离线操作，生成请求为零。

## 最短复核

在本地工作树根或已经合并解压的目录根运行。Apple Silicon Mac、Python 3.13、上级目录的原 R1 依赖 ZIP 即可。脚本从核验过的 ZIP 只取 NumPy 和 SciPy，在新的临时环境以 --no-index 安装，禁网核对两套完整记录，输出临时收据目录。

```sh
python3.13 -I tools/pic_core_r3_rev1/offline.py
```

查看一个案例可直接打开 `artifacts/pic_core_r3_rev1/index.html`。点击「拦下的两次不可行接受」展示原始意图、约束余量和保护结果。页内还可以切换主卷、96 题、低高预算、未决、已见实测和级联。图形内置，无服务器。

## 拿到 ZIP 后

保持主包、同名前缀的 `-evidence.zip`、`.sha256`、`.receipt.json` 与原 `OptoBench-PIC-Core-R1-rev1-wheels-macos-arm64-cp313-89fd9ac29.zip` 在同一目录。下列命令从包所在目录执行，只选择当前版本主 ZIP。已有多个版本时将 MAIN 直接设为对应主 ZIP 路径。解包至新目录，校验两包共同清单。只需查看报告和图时主包已足够。

```sh
MAIN=$(ls -t OptoBench-PIC-Core-R3-rev1-?????????.zip | sed -n '1p')
BASE=${MAIN%.zip}
shasum -a 256 -c "$BASE.sha256"
CHECK=$(mktemp -d)
python3.13 -I -m zipfile -e "$MAIN" "$CHECK"
python3.13 -I -m zipfile -e "$BASE-evidence.zip" "$CHECK"
DEP=OptoBench-PIC-Core-R1-rev1-wheels-macos-arm64-cp313-89fd9ac29.zip
ln -s "$PWD/$DEP" "$CHECK/$DEP"
cd "$CHECK/OptoBench-PIC-Core-R3-rev1"
shasum -a 256 -c SHA256SUMS.txt > "$CHECK/files.log"
python3.13 -I tools/pic_core_r3_rev1/offline.py
```

主包和证据包内路径互不重复。发行信息 `release.json` 指向发行提交，`SHA256SUMS.txt` 锁定源码、公开证据、旧与新 wheel、正式分片及首答。验收脚本还会另验 42 项依赖、安装位置、源码与安装文件相等。要完整复演最终发布验收，在工作树根运行下列命令。MAIN 用绝对文件路径，第二个参数必须尚不存在，原始收据不会被覆盖。

```sh
MAIN=$(ls -t "$PWD"/../OptoBench-PIC-Core-R3-rev1-?????????.zip | sed -n '1p')
python3.13 -I tools/pic_core_r3_rev1/recheck.py "$MAIN" "$(mktemp -d)/review.json"
```

## Linux 与通用纯数值回读

从工作树根或两个包共同解压的根目录，在已有 CPython 3.13、NumPy 2.3.5、SciPy 1.18.1 的环境中执行。只需要项目源码和两套证据。不依赖 Mac wheel、JAX、SAX、Ollama。Linux 本轮 `NOT_RUN`，不能把给出命令视为通过。

```sh
export PYTHONPATH="$PWD/packages/pic_models/src"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
OUT=$(mktemp -d)
python3.13 -s -B -m pic_models.rev1 all --numeric-only --out "$OUT/all"
python3.13 -I tools/pic_core_r3_rev1/analysis.py "$OUT/recount"
diff -ru artifacts/pic_core_r3_rev1/analysis "$OUT/recount"
```

`all` 同时执行 `legacy` 与 `records`，输出两份 verification.json。只回读原卷也可用 `python3.13 -s -B -m pic_models.r3 records --numeric-only --out "$OUT/old"`。须使用本修订源码。原始 3.0 发行件没有状态附录。历史种子重演只要求满足原逐项数值门槛，归档身份仍须精确。纯数值入口不负责证明当前平台安装有真实后端。

## 完整本机 wheel 与外部 JSON

从工作树根或解压根执行。安装与运行分开。使用隔离模式使导入只落在新环境。不要给 --out 指定已有目录，只有 resume 复用 sample 输出。

```sh
RUN=$(mktemp -d)
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export JAX_PLATFORMS=cpu JAX_ENABLE_X64=true PIP_NO_INDEX=1
python3.13 -I -m zipfile -e ../OptoBench-PIC-Core-R1-rev1-wheels-macos-arm64-cp313-89fd9ac29.zip "$RUN"
python3.13 -I -m venv "$RUN/env"
PY="$RUN/env/bin/python"
"$PY" -I -m pip install --no-index --require-hashes \
  --find-links "$RUN/PIC-Core-R1-rev1-wheels-macos-arm64-cp313" \
  --find-links artifacts/pic_core_r3/wheels \
  --find-links artifacts/pic_core_r3_rev1/wheels -r packages/pic_models/requirements.lock
"$PY" -I -m pip check
"$PY" -I -m pic_models.rev1 identity --out "$RUN/id"
"$PY" -I -m pic_models.rev1 sample --out "$RUN/sample"
"$PY" -I -m pic_models.rev1 resume --out "$RUN/sample"
"$PY" -I -m pic_models.rev1 inspect 3f6b5df8d1c6223cab4f0478 > "$RUN/episode.json"
"$PY" -I -m pic_models.rev1 cascade --input artifacts/pic_core_r3_rev1/specs/new/hybrid1.json --out "$RUN/trim"
"$PY" -I -m pic_models.rev1 verify --directory "$RUN/trim"
"$PY" -I -m pic_models.rev1 cascades --out "$RUN/all-trims"
"$PY" -I -m pic_models.rev1 retrospective --out "$RUN/seen"
"$PY" -I -m pic_models.r3 demo --out "$RUN/demo"
"$PY" -I -m pic_models.r3 check --out "$RUN/negative"
"$PY" -I tools/pic_core_r3/test_r3.py
"$PY" -I tools/pic_core_r3_rev1/tests.py
```

外部文件按 `specs/new/double1.json` 与 `specs/new/hybrid1.json` 的结构编写。保留已校准 cards 及 cards_sha256。spec 采用 kind=double 或 hybrid，中心 center_nm 与半宽 halfwidth_nm 单位 nm，输入 in0 或 in1，输出 out0 或 out1。minimum 与 maximum 是归一功率界，trim_rad 为首段相移合法区间。整段波长限 1520–1580 nm，相移区间须包含在 [−π,π] 内。验收另把两例中心平移 0.03 nm、下限改为 0.21，用外部文件实跑。`candidate.json.gz` 存轨迹、用量与最佳索引，`verification.json` 存独立网格和余量。运行退出 0 仅表示完成判定，交付必须检查 verdict。只有 MEETS 表示网格满足，DOMAIN 拒绝非法输入，INFEASIBLE 表示显式矛盾，UNRESOLVED 或 NUMERICAL_UNRESOLVED 均不得解释为可达证明。

## 复现边界

- `artifacts/pic_core_r3_rev1` 下的 `freeze.json`、`inputs.json`、`planned.jsonl`、`states.gz` 为新冻结输入，`formal/` 与 `results/` 为新结果。裁判侧的潜变量与首答用于公开事后回放，不能再将同一批题当成盲测。`tools/pic_core_r3_rev1/official.py` 是历史生产工具，复核不要调用它。
- `analysis.py` 为仅用标准库的补充计数脚本。独立第三步核对从原始请求文本、回复文本与裁判字段推导，物理重算仍以 records 为准。`controls.py` 的高精度开发检查另用 mpmath，已归档阈值端点，常规安装无需该包。
- `tools/pic_core_r3_rev1/build.py` 可从带有 setuptools 82.0.1 原始 wheel 的本地目录构建。直接离线安装发行 wheel 不需要重新构建。`review/` 记录本地开发与复算，包外 `.receipt.json` 记录最终从头验收。
