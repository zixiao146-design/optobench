# 2026-12-19　PIC Core R1 修订记录

## 20:16–20:19　基点与预定判据

原树干净，a83b173399017b496086233bc78d9a95b4dfec70 起新 worktree，分支 pic-core-r1-revision。原 ZIP 清单 59/59、依赖 42/42、内嵌 v1.1 140/140、审计附件 77/77。验收计划提交 12ff760。用旧版独立安装环境在临时副本执行 root_decimal_reproduction.py、core_boundary_probe.py、high_precision_review.py、probe_record_gates.py，全部退出 0。复现越界放行、低精度误报、两例 0.33940677 / 0.30500407 复差和四种旧 helper 漏验。下一步执行 python -I packages/pic_core/tests/regression.py --out results/targeted。

## 20:19–20:26　修订、离线安装、定向检查

用旧依赖包和缓存的 setuptools 82.0.1 禁网构建 pic-core 1.0.1。构建环境本身无 setuptools，采用 pip 隔离构建并从本地 wheel 安装构建依赖。新 wheel 的 8 个模块与源码、安装件一致。源码外全新环境通过 --no-index --require-hashes 与 pip check，未安装 optobench。定向测试退出 0。四个上下文、十个高精度用例、风险 CLI 预期退出 4。检查 V1–V4 与执行收据，ruff check 通过。下一步执行 python -I tools/pic_core_r1/verify_r1.py --out artifacts/pic_core_r1_1/fresh，使用安装 wheel 生产新证据。

## 20:26–20:27　新 wheel 的完整运行

代码检查点 c9f0f2b。macOS 26.6.2 arm64，Apple M4 Max，Python 3.13.13。使用独立解释器，在源码外通过绝对路径执行。macOS sandbox-exec 禁用网络和私有目录，OPTOBENCH_V11_HOME 指向新空目录。以下路径按工作树根目录简写。

- `python -I tools/pic_core_r1/verify_r1.py --out artifacts/pic_core_r1_1/fresh` 返回 0，22.589 s，G0–G6 通过。包含原公开 verifier、8 个旧版测试、实际原生及新核心兼容 24/24 和 192/192。
- `python -I tools/pic_core_r1/verify_r1.py --records --out artifacts/pic_core_r1_1/records` 返回 0，2.714 s。没有执行生产进程。记录中的生产命令供追溯。
- `python -I tools/pic_core_r1/probe_records.py --out artifacts/pic_core_r1_1/mutations` 返回 0。先验正常记录，再用副本直接调用 helper，17/17 次矛盾按预期拒绝。
- 原始量与全部 216 道的既有列相比无差异。见 baseline_comparison.json。无未解决阻塞。下一条命令为 python tools/pic_core_r1/render.py。

## 20:27 起　离线交付

页面、变更报告和锁文件已生成。新的发行文件清单排除原 R1 结果目录。v1.1 ZIP 按原字节随包。重用原 39 项 wheel 内容，更新依赖目录名和盘点表。打包命令为 `python3.13 tools/pic_core_r1/package_r1.py --wheelhouse ../PIC-Core-R1-rev1-wheels-macos-arm64-cp313 --dest ../r1-repack`，首次构建从原依赖包的解压目录取件。解包后按 README 首段命令在全新目录断网运行。最终本地提交号、包哈希和解包验收记录在主包 BUILD.json 与同名前缀的外部 .sha256 / .receipt.json 中，以避免自引用。
