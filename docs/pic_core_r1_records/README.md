# OptoBench PIC Core R1 · 记录核验修订

[中文差异说明](report.md) · [离线页面](../../artifacts/pic_core_r1_records/index.html) · [本机回读与边界测试](../../artifacts/pic_core_r1_records/portability/portability.json) · [证据清单](../../artifacts/pic_core_r1_records/evidence.sha256)

本次仅调整 G2 对重新计算的浮点摘要的比较。物理门槛与 pic-core 1.0.1 wheel 保持不变。主包使用 89fd9ac29 原有的 39 个第三方 wheel。将新主包和 `OptoBench-PIC-Core-R1-rev1-wheels-macos-arm64-cp313-89fd9ac29.zip` 在同一父目录解压，进入新主包顶层。外层 .sha256 可在父目录用 `shasum -a 256 -c 文件名.sha256` 核验。

## 默认离线复核

已验证环境为 macOS arm64、CPython 3.13.13。以下命令使用新虚拟环境和新输出目录。主包内含原 v1.1 ZIP。Git 工作树下复核时，将该 ZIP 置于工作树父目录，从第二条命令开始。

```bash
shasum -a 256 -c SHA256SUMS.txt
shasum -a 256 -c artifacts/pic_core_r1_records/evidence.sha256
(cd ../PIC-Core-R1-rev1-wheels-macos-arm64-cp313 && shasum -a 256 -c SHA256SUMS.txt)
python3.13 -m venv ../pic-r1-records-env
source ../pic-r1-records-env/bin/activate
python -m pip install --no-index --require-hashes --find-links artifacts/pic_core_r1_1/wheels --find-links ../PIC-Core-R1-rev1-wheels-macos-arm64-cp313 -r packages/pic_core/requirements.lock
python -m pip check
python -I tools/pic_core_r1/verify_r1.py --records --out results/review
python -I tools/pic_core_r1/probe_records.py --out results/mutations
python -I tools/pic_core_r1/probe_portability.py --out results/portable
```

默认 records 读取[本次 fresh](../../artifacts/pic_core_r1_records/fresh/verification.json)，核对生产输入、安装件和证据，重算 G2–G6，不执行后端求值。Git 比对只在工作树中可用。预期 G0–G6 全部通过，17 个语义反例全部拒绝。最后一条命令独立读取两地原记录，每份均含 2,153 个端口对，另检查旧 Mac 预检、17 个反例及摘要边界。使用上述环境即可单独重放此项检查。

## 按需另建 fresh

```bash
python -I tools/pic_core_r1/verify_r1.py --out results/another-fresh
python -I tools/pic_core_r1/verify_r1.py --records --source results/another-fresh --out results/another-review
python -I tools/pic_core_r1/probe_records.py --source results/another-fresh --out results/another-mutations
```

旧版收据绑定旧版执行文件。旧记录的跨平台语义复核使用 `probe_portability.py`，不重新签发旧清单。在干净 Git 工作树中可执行 `python3.13 tools/pic_core_r1/package_r1.py --dest ../r1-repack`，要求父目录中保留原 v1.1 ZIP 与原依赖 ZIP。
