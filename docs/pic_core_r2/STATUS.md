# PIC Core R2 · 2026-12-19 本地执行

- 21:45 基线 ddd70342460626aa071301432963fcc9f65b6e27。原分支干净。核实任务书 406 行、R1 README、修订记录、合同、核验脚本及调研附件含来源索引。独立 worktree 建立，R1 主包 100/100、依赖 42/42，四个指定 SHA-256 匹配。下一条为 python -I tools/pic_core_r1/verify_r1.py --out <新目录>/fresh。
- 21:46 R1 原包解压后在新环境禁网执行一次 fresh（含 D1/D2），随后 --records --source <新目录>/fresh、probe_records.py --source <新目录>/fresh、probe_portability.py，均退出 0。结果 artifacts/pic_core_r2/r1，公开 24/24、192/192，17/17 语义拒绝。Git 继承由 R2 独立检查，原版脚本未改。下一条为 python -m pic_models inspect --spec examples/pic_core_r2/public_sample.json --out results/inspect。
- 21:46–21:50 来源。GitHub 元数据 API 403，改用无 blob 的浅层目录与固定提交原件。Zenodo 与 IME 返回 206，已核对成员 CRC 与实际数组。读取版图、单独开发与参考谱，未看校准或留出响应。已确定 2/3/5 分组，缺独立片号与重复性，限制为器件 pilot。

- 21:50–21:56 协议提交 0b59f84，preregistration.json SHA-256 a85cc7d6f2b2aea2f75f62d610a1dc47c83c19e6dcbd4bc558a7dd67e42b73b4。原始下载落盘 8790405 字节，另计 Git 目录包 266027 字节。已确认 10 个设计实例，预检仅读了两个开发器件、共同参考和资格样本。首次开发 SAX 探针及第一份安装 wheel 的 inspect/demo 退出 0。独立计算覆盖 288 个复元素，未读留出响应。隔离执行 probes.py 曾缺少同目录导入，开封前修复，13 个输入反例及 G0、回归与安装预检通过。下一条为 python -I tools/pic_core_r2/verify_r2.py --fresh --out artifacts/pic_core_r2/fresh。

- 21:56 代码与安装件冻结 e9237771026aa8770a5f37738ef7958249031f76。使用源码外新 venv 的 CPython 3.13.13 与 sandbox-exec 禁网，按上述命令正式 fresh 返回 0，6.45 秒。先保存预测 929928502abf1161dd1c888f48a93c5d0d229658907fb54557ce7eee336ccff6 再读留出。2/2 开发、3/3 校准、5/5 留出可读。下一条为 python -I tools/pic_core_r2/verify_r2.py --records --out artifacts/pic_core_r2/records。
- 21:56–21:59 records 返回 0，0.44 秒。独立重算平均误差 0.303737% 与 0.082727%，不声明跨芯片。工程 A 通过，B 只识别条件有效群折射率，C 支持本批 FSR 的连续指标比较，缺少物理达标依据。7 个范围提取成员已从接收的归档字节独立解压核对。python -I tools/pic_core_r2/fetch_sources.py 返回 0，20 个文件通过，无新下载。下一条为 python -I tools/pic_core_r2/render.py。
- 22:01–22:02 导出检查发现 CSV 草稿的 difference_pp 误减了 A0 的 GHz 列。先用 test_export 复现首行 −1430.4424 与正确 −0.22058 的矛盾，修正为两列百分误差相减。原始 score.json、预测、收据和冻结代码均未改。重新导出并执行 python -I tools/pic_core_r2/test_r2.py，8/8 通过，返回 0。WebKit 实际检查 5 个选项、35 个数据单元格、7 幅 SVG、外链资源 0。上游 pdk.license 末尾的空行按哈希原样保留。下一条为 python -I tools/pic_core_r2/package_r2.py。
- 打包后使用 python3.13 tools/pic_core_r2/recheck.py 及主 ZIP 路径，在新临时目录执行禁网解包复演。最终 Git 与 ZIP、实际耗时、命令退出状态、导入路径和文件哈希记在主包旁边的 .receipt.json。该外置记录生成后停止。

## 确切的 R1 回归方式

由核过清单的 R1 主包解压目录启动，R1 核心及 39 个依赖已在新环境按锁文件禁网安装。下方 OUT 指向新建的树外目录。本次 OUT 实际是 R2 的 artifacts/pic_core_r2/r1。首条已经执行 validate_native.py 中的 regression.produce，无须再执行第二次。

```bash
OUT=$(mktemp -d)
python -I tools/pic_core_r1/verify_r1.py --out "$OUT/fresh"
python -I tools/pic_core_r1/verify_r1.py --records --source "$OUT/fresh" --out "$OUT/records"
python -I tools/pic_core_r1/probe_records.py --source "$OUT/fresh" --out "$OUT/mutations"
python -I tools/pic_core_r1/probe_portability.py --out "$OUT/portability"
```

## 构建与成本口径

在副本中用缓存的 setuptools 82.0.1（SHA-256 a59e362652f08dcd477c78bb6e7bd9d80a7995bc73ce773050228a348ce2e5bb）和 pip 26.0.1 隔离构建。设置 SOURCE_DATE_EPOCH=1797688500，执行 python -m pip wheel --no-index --no-deps --find-links <本地构建缓存> --wheel-dir <输出> <源码副本>。运行仅需已构建 wheel 与原依赖包。包文件可用 requirements.lock 核对。构建工具不作为运行时依赖分发。

开发阶段 1 次单独 SAX 探针和 1 次 wheel demo。正式阶段 1 次 R2 fresh 与 1 次 records，另单列 R1 原版回归。发布复演按 README 运行 1 次 demo、1 次 study 及默认 records。单独 SAX 探针、每个 demo 和 R2 fresh 各 8 次 SAX、16 次叶执行、1 次 AD 和 4 个差分端点。除单独探针外，各有合成环 2 拟合、42 次残差。每个 study 和 R2 fresh 各 2 次 R1 beta 求导与 1 次真实器件参数求解。复核与字段反例不再执行求解器。复演完成与否以外置记录为准。

## 发行预演与路径核验

22:03–22:04，初版打包 6147ab3（未交付，主 ZIP 摘要 0eb69ab6d47acf85292675976854231bb9b2c2509a8559f6a2532d3efe046995）在禁网环境完成新装、demo、默认 records、study、8 个测试和逐项比对。收据脚本最后的前缀比较退出 1，详见 artifacts/pic_core_r2/logs/rehearsal-6147ab3.txt。用 samefile 验证临时目录 /var 与 /private/var 指向相同位置。改用两端严格解析后的路径并校验包名。新增合法前缀别名与环境外跳转反例。保留原记录及首轮成本。协议、核心和冻结核验程序无变化。

下一条为 python3.13 -I tools/pic_core_r2/recheck.py <最终发行 ZIP>。最终收据成功时，含开发、首次预演及最终复演，R2 合计 40 次 SAX、80 次实际叶调用、5 次 SAX 目标求导、6 次斜率求导、3 次实测解析求解、8 次合成拟合共 168 次残差。独立留出器件始终为 5。
