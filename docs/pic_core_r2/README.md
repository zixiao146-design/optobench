# OptoBench PIC Core R2 ｜ 用三件干涉仪预测另五件的条纹间隔

[离线图表](../../artifacts/pic_core_r2/index.html) · [中文报告](report.md) · [数据与模型合同](contract.md) · [预注册](preregistration.md) · [执行记录](STATUS.md)

**只支持同一设计系列的真实器件级 FSR 试验。** 固定设计臂差后，三件器件标定有效群折射率。五件留出平均绝对百分误差从 0.3037% 降到 0.0827%，预测仍全部偏低。芯片独立性、工艺精度和绝对复场没有验证。

## 从发布包离线复核

在同一父目录保留下载的 R2 主 ZIP、配套 .sha256 和原依赖 ZIP `OptoBench-PIC-Core-R1-rev1-wheels-macos-arm64-cp313-89fd9ac29.zip`。先在父目录用 `shasum -a 256 -c 文件名.sha256` 核对，再将两个 ZIP 并排解压。保留原依赖 ZIP 供 G0 核验。进入 R2 解压根目录。双击 index.html 可直接阅读。下列命令使用 macOS arm64、CPython 3.13.13，需新的环境目录和未使用过的结果目录。

```bash
shasum -a 256 -c SHA256SUMS.txt
(cd ../PIC-Core-R1-rev1-wheels-macos-arm64-cp313 && shasum -a 256 -c SHA256SUMS.txt)
python3.13 -m venv ../pic-r2-env
source ../pic-r2-env/bin/activate
python -m pip install --no-index --require-hashes --find-links ../PIC-Core-R1-rev1-wheels-macos-arm64-cp313 --find-links artifacts/pic_core_r1_1/wheels --find-links artifacts/pic_core_r2/wheels -r packages/pic_models/requirements.lock
python -m pip check
python -I -m pic_models inspect --spec examples/pic_core_r2/public_sample.json --out results/inspect
python -I -m pic_models demo --out results/demo
python -I tools/pic_core_r2/verify_r2.py --records --out results/review
python -I -m pic_models study --out results/study
```

默认 records 从公开原始字节和本轮已存逐点数组复算，使用原收据检查输入与版本，审计进程不导入 JAX、SAX 或求解器。demo 执行真实输入解析、SAX 复矩阵、导数和合成环。study 先写预测，再打开固定留出。每次重跑使用同一公开试验，不增加独立样本。

## 从头执行

```bash
python -I tools/pic_core_r2/verify_r2.py --fresh --out results/another-fresh
python -I tools/pic_core_r2/verify_r2.py --records --source results/another-fresh --out results/another-review
python -I tools/pic_core_r2/test_r2.py
python -I tools/pic_core_r2/fetch_sources.py
```

fresh 使用安装的 wheel，重新执行 R2 解析、求值、标定和评分。G6 核验本轮已重新执行的原版 R1 收据。R1 本身用 [STATUS 的独立命令](STATUS.md) 重跑。Git 模式从第一段第二条开始，工作树父目录还须保留 R1 主 ZIP 和 v1.1 ZIP。打包版自带这两份基线，后者位于 R1 的 legacy 目录。

本地输入已齐备。可选联网命令 `python -I tools/pic_core_r2/fetch_sources.py --download-to results/retrieved` 只重取固定的 20 个输入文件，限制每项大小，使用归档偏移和哈希，输出到新目录。来源链接与许可见 [NOTICE](../../packages/pic_models/src/pic_models/data/NOTICE.md)。所有结果按实测、公开模型、合成自检分目录。没有需要填写的密钥。未在 Linux 完整重跑。
