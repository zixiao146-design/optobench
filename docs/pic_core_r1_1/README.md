# PIC Core R1 修订版 · pic-core 1.0.1

[中文变更说明](report.md) · [离线 HTML](../../artifacts/pic_core_r1_1/index.html) · [验收计划](plan.md) · [执行记录](STATUS.md) · [模型与端口约定](../pic_core_r1/conventions.md)

本次修订隔离 Decimal 上下文，拦截微环的数值风险，补充逐点证据及独立记录核验。使用原模型输入版本 1.0.0 和新版软件包 1.0.1。参数为 DECLARED，校准为 none，物理层级为 ANALYTIC，未做芯片验证。

## 两包离线复核

在同一个父目录解开两个 rev1 ZIP。进入主包目录，确保旁边有 PIC-Core-R1-rev1-wheels-macos-arm64-cp313。主包的 legacy 目录保留原 v1.1 ZIP，无需手工解压。使用 macOS arm64 的 CPython 3.13.13 和新建虚拟环境。下面的九条命令从主包顶层执行，安装使用新 wheel 和 39 个既有依赖，不需联网。请使用尚不存在的输出目录。

```bash
shasum -a 256 -c SHA256SUMS.txt
(cd ../PIC-Core-R1-rev1-wheels-macos-arm64-cp313 && shasum -a 256 -c SHA256SUMS.txt)
python3.13 -m venv ../pic-r1-rev1-env
source ../pic-r1-rev1-env/bin/activate
python -m pip install --no-index --require-hashes --find-links artifacts/pic_core_r1_1/wheels --find-links ../PIC-Core-R1-rev1-wheels-macos-arm64-cp313 -r packages/pic_core/requirements.lock
python -m pip check
python -I tools/pic_core_r1/verify_r1.py --records --out results/review
python -I packages/pic_core/tests/regression.py --out results/targeted
python -I tools/pic_core_r1/probe_records.py --out results/mutations
```

预期 G0–G6 都 PASS，4 种上下文、10 个精度用例和 17 次语义拒绝通过。定向测试会启动一次风险 CLI 并检查其退出码为 4，定向测试本身成功退出 0。mpmath 1.3.0 已包含在原依赖中，仅用于高精度核验，核心运行代码不导入它。依赖版本及许可证位置见 [wheels.csv](../../packages/pic_core/wheels.csv)。

## 查看机器拒绝结果

```bash
python -m pic_core simulate --spec examples/pic_core_r1/risk.json --out results/risk.json
```

该命令按设计退出 4。输出 NUMERICAL_RISK、IN_DOMAIN、空 quantities，禁止当作设计数据。正常微环和 MZI 可用 `python -m pic_core demo --out results/demo` 独立运行。输入错误退出 2，后端异常退出 3。

## 重新生成一份完整的本地证据

如需用已安装的新 wheel实际运行原生测试、SAX、梯度和 216 题公开回归，使用以下命令。程序在临时空目录运行子进程。第二条命令只核验第一条命令指定的新记录。

```bash
python -I tools/pic_core_r1/verify_r1.py --out results/another-fresh
python -I tools/pic_core_r1/verify_r1.py --records --source results/another-fresh --out results/another-review
```

不指定 --source 时，--records 读取 [本轮 fresh](../../artifacts/pic_core_r1_1/fresh/verification.json) 和同目录的 manifest.sha256。它不调用新核求值，重算实际及参考复场的逐点差、功率、矩阵、梯度及拒绝状态，并执行旧版公开核验和兼容导入检查。Git 比对仅在 Git 工作树执行，解包版 G0 明示该项不可用。程序不从公开记录重新判定终答。每次结果在所选 --out 的 verification.json，区分 producer_command、audit_command、production 与 audit_processes。失败或缺依赖时请检查 FAIL 或 BLOCKED，不能以历史收据代替。

Git 开发者应在工作树的父目录保留原 OptoBench-v1.1-82dbbf718.zip 和解开的修订版依赖目录。Git 模式从创建虚拟环境的命令开始。内层清单仅覆盖生产输入与证据，发布 ZIP 的 SHA256SUMS.txt 另覆盖说明和入口。外层 SHA-256 与解包复核收据和两个 ZIP 并列。
