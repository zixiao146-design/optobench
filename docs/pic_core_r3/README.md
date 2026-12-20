# OptoBench PIC Core R3 · 从真实谱到受约束决策

打开 `artifacts/pic_core_r3/index.html` 浏览 97 条测量谱与 3,984 条正式记录。研究结论、数据卡、执行日志分别在 `docs/pic_core_r3/report.md`、`sources.md` 和 `STATUS.md`。另见 `artifacts/pic_core_r3/protocol.md`。本版 pic-models 3.0.0，pic-core 1.0.1 保持原样。仅在 macOS arm64、CPython 3.13.13 做了完整 fresh。

## 从原交付 Git 工作树直接核验

在仓库根执行下一条命令。仅用本地 Python 3.13 与上级目录的 R1 依赖 ZIP，临时环境禁网，核对所有记录、重算 11 张表，模型生成 0。解包版请按下方说明把依赖 ZIP 放在解压目录的上级。尚未解压证据包时只能阅读报告、交互图与结果表。

```bash
python3.13 -I tools/pic_core_r3/offline.py
```

## 三份文件与手工安装

同一父目录中放主包、同版本 -evidence.zip、外置 .sha256 和复用的 R1 依赖 ZIP。主包包含源码、两份运行 wheel、报告、协议、摘要与图。完整复核要把证据包叠加解压到同一目录，两包无重名文件。以下从包所在目录执行，只选择本版本的 .sha256。

```bash
set -e
list=$(ls -t OptoBench-PIC-Core-R3-*.sha256 | head -1)
shasum -a 256 -c "$list"
unzip -q "${list%.sha256}.zip"
unzip -q "${list%.sha256}-evidence.zip"
unzip -q OptoBench-PIC-Core-R1-rev1-wheels-macos-arm64-cp313-89fd9ac29.zip
cd OptoBench-PIC-Core-R3
shasum -a 256 -c SHA256SUMS.txt
(cd ../PIC-Core-R1-rev1-wheels-macos-arm64-cp313 && shasum -a 256 -c SHA256SUMS.txt)
python3.13 -m venv ../pic-r3-env
source ../pic-r3-env/bin/activate
export JAX_ENABLE_X64=true JAX_PLATFORMS=cpu OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -I -m pip install --no-index --require-hashes --find-links ../PIC-Core-R1-rev1-wheels-macos-arm64-cp313 --find-links artifacts/pic_core_r3/wheels -r packages/pic_models/requirements.lock
python -I -m pip check
```

## 复演

以下从工作树或合并解压后的根目录执行。输出目录需新建，只有 resume 使用已有目录。包含实测原始谱、合成参数及首次回复，勿当作未来秘密题。

```bash
OUT=$(mktemp -d)
python -I -m pic_models.r3 qualify --out "$OUT/inputs"
python -I -m pic_models.r3 demo --out "$OUT/demo"
python -I -m pic_models.r3 check --out "$OUT/errors"
python -I tools/pic_core_r3/test_r3.py
python -I -m pic_models.r3 run sample --out "$OUT/sample"
python -I -m pic_models.r3 resume sample --out "$OUT/sample"
python -I -m pic_models.r3 records --out "$OUT/records"
python -I -m pic_models.r3 inspect a8d5d0e87aa87484be379b7e
```

demo 从 18 条开发谱拟合两张卡，再回放两件留出器件 256 点、SAX 预测、双解/条件解释、相移优化与独立矩阵，另含 8 个级联规格。check 跑直接反例、导数与 SiN 历史相对场。sample 是每层首个母组的 F1 三任务，共 24 题。inspect 给出一次双解导致的设计弃答及裁判可达见证。需要复跑正式四数值方法、开发或选择及批量实测时执行以下命令。mzi / ring 都在同一命令中。没有请求 LLM 的 CLI 默认路径。

```bash
python -I -m pic_models.r3 run dev --out "$OUT/dev"
python -I -m pic_models.r3 run select --out "$OUT/select"
python -I -m pic_models.r3 run matrix --out "$OUT/matrix"
python -I -m pic_models.r3 resume matrix --out "$OUT/matrix"
python -I -m pic_models.r3 study preflight --out "$OUT/development"
python -I -m pic_models.r3 study holdout --out "$OUT/held"
```

study holdout 总是使用归档的开发卡。Chip13 两个探索成员只提供摘要，重跑 preflight 时它们会显示 MISSING，不影响任何拟合。需要这两份档案元数据可看原 registry。更换系统后如果只装了 NumPy 和 SciPy，可执行 `PYTHONPATH=packages/pic_models/src python -m pic_models.r3 records --numeric-only --out "$OUT/portable"`，仅做记录数值关系复核，不验证安装件，不启动 JAX/SAX，也不要求 Mac wheel。原始哈希和平台检查另列。跨平台未做 fresh 承诺。

## 发布重验

从完整工作树或合并解压目录，选择外层主 ZIP 路径执行。用新收据路径，脚本会拒绝覆盖已存在的文件。所有验收子命令用 sandbox-exec 禁网。解压后全量复算不会重新生成首答。

```bash
MAIN=$(ls -t ../OptoBench-PIC-Core-R3-?????????.zip | head -1)
python3.13 -I tools/pic_core_r3/recheck.py "$MAIN" "$OUT/rechecked.json"
```

重建 wheel 时为 tools/pic_core_r3/build.py 传入存放 setuptools 82.0.1 wheel 的目录。脚本检查构建工具哈希、安装包中每一份源文件，以及现有产物是否同字节。证据原始模型输入存于 formal/requests，收据明列模型身份。请用 records 审核，不要向该目录发新请求。
