# OptoBench PIC Core R1

先看 [R1 离线 HTML](../../artifacts/pic_core_r1/index.html) 或 [中文报告](report.md)。这里提供解析模型、公开兼容回归和独立数值核验。旧版 ZIP 仅供验源和读取其公开协议，保持压缩状态。

## 从两个 ZIP 离线运行

在同一父目录解开主包和依赖包，进入主包顶层，保留旁边的 `PIC-Core-R1-wheels-macos-arm64-cp313` 目录。macOS 26.6.2 arm64、CPython 3.13.13 为本机实测组合。先备好带 venv 的 Python。以下命令从主包顶层执行。

```bash
shasum -a 256 -c SHA256SUMS.txt
(cd ../PIC-Core-R1-wheels-macos-arm64-cp313 && shasum -a 256 -c SHA256SUMS.txt)
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install --no-index --require-hashes --find-links artifacts/pic_core_r1/wheels --find-links ../PIC-Core-R1-wheels-macos-arm64-cp313 -r packages/pic_core/requirements.lock
python -m pip check
python -m pic_core demo --out results/pic-demo
python -m pic_core simulate --spec examples/pic_core_r1/ring.json --out results/ring.json
python tools/pic_core_r1/verify_r1.py --records --out results/pic-core-r1
```

demo 输出 ring、mzi、outside 三个 JSON。最后一项是故意输入的域外波长。单独运行 `simulate --spec examples/pic_core_r1/outside.json` 时仍需给 --out，预期退出码 2。命令返回值 0 表示完成，失败状态和数据有效性各自记录。核心可在任意目录使用。Python 调用见[接口](architecture.md)。

`--records` 校验 wheel、原包和证据摘要，另在隔离进程检查解包后的旧协议导入，逐行复核题数与调用探针，从公开数值重算关键误差和矩阵、梯度检查，收据为 results/pic-core-r1/verification.json。它保留原数值记录并重跑旧公开核验。去掉此选项并给新的 --out 目录将重新执行原生验收和两组公开兼容回归。失败和环境缺项用 FAIL 与 BLOCKED 表示。不要把旧 optobench 装入新核环境。

## 单独重跑公开兼容或原生检查

```bash
python integrations/pic_core_v11/verify_public.py --suite demo --out results/r1-demo
python integrations/pic_core_v11/verify_public.py --suite dev --out results/r1-dev
python -I packages/pic_core/tests/validate_native.py --inputs examples/pic_core_r1 --out results/r1-native
```

兼容程序只接受 demo/dev，均使用原 B1 和新核。Git 中使用旧 src，解包版在临时目录解开并导入旧 ZIP 的 wheel。开发者在 Git 根目录复核时，在工作树旁保留原 OptoBench-v1.1-82dbbf718.zip 和解压的依赖目录，从 venv 创建步骤开始执行。Git 比对只在工作树中执行。发布物已保存该次比对结果。

[物理约定](conventions.md) · [模型卡](model_cards.md) · [预定计划](validation_plan.md) · [验收明细](validation.md) · [运行记录](STATUS.md) · [可复算证据](../../artifacts/pic_core_r1/verification.json)

## 重新打包

只在干净的 R1 Git 工作树中执行，目标目录不应有同名发布物。构建脚本从 Git 读取六处经审核的文件，另附原 v1.1 ZIP，按 wheels.csv 取第三方 wheel。无须再下载或构建依赖。

```bash
python3.13 tools/pic_core_r1/package_r1.py --wheelhouse ../PIC-Core-R1-wheels-macos-arm64-cp313 --dest ../r1-repack
```

每个包内的 SHA256SUMS.txt 排除清单自身。主包 BUILD.json 记录最终 Git SHA，两个包的 SHA-256 写在包外同名前缀的 .sha256 文件中。
