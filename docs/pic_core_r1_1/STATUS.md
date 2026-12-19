# 2026-12-19　PIC Core R1 修订记录

## 20:16–20:19　基点与预定判据

原树干净，a83b173399017b496086233bc78d9a95b4dfec70 起新 worktree，分支 pic-core-r1-revision。原 ZIP 清单 59/59、依赖 42/42、内嵌 v1.1 140/140、审计附件 77/77。验收计划提交 12ff760。用旧版独立安装环境在临时副本执行 root_decimal_reproduction.py、core_boundary_probe.py、high_precision_review.py、probe_record_gates.py，全部退出 0。复现越界放行、低精度误报、两例 0.33940677 / 0.30500407 复差和四种旧 helper 漏验。下一步执行 python -I packages/pic_core/tests/regression.py --out results/targeted。

## 20:19–20:26　修订、离线安装、定向检查

用旧依赖包和缓存的 setuptools 82.0.1 禁网构建 pic-core 1.0.1。构建环境本身无 setuptools，采用 pip 隔离构建并从本地 wheel 安装构建依赖。新 wheel 的 8 个模块与源码、安装件一致。源码外全新环境通过 --no-index --require-hashes 与 pip check，未安装 optobench。定向测试退出 0。四个上下文、十个高精度用例、风险 CLI 预期退出 4。检查 V1–V4 与执行收据，ruff check 通过。下一步执行 python -I tools/pic_core_r1/verify_r1.py --out artifacts/pic_core_r1_1/fresh，使用安装 wheel 生产新证据。
