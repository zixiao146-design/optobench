# PIC Core R2 · 2026-12-19 本地执行

- 21:45 基线 ddd70342460626aa071301432963fcc9f65b6e27。原分支干净。核实任务书 406 行、R1 README、修订记录、合同、核验脚本及调研附件含来源索引。独立 worktree 建立，R1 主包 100/100、依赖 42/42，四个指定 SHA-256 匹配。下一条为 python -I tools/pic_core_r1/verify_r1.py --out <新目录>/fresh。
- 21:46 R1 原包解压后在新环境禁网执行一次 fresh（含 D1/D2），随后 --records --source <新目录>/fresh、probe_records.py --source <新目录>/fresh、probe_portability.py，均退出 0。结果 artifacts/pic_core_r2/r1，公开 24/24、192/192，17/17 语义拒绝。Git 继承由 R2 独立检查，原版脚本未改。下一条为 python -m pic_models inspect --spec examples/pic_core_r2/public_sample.json --out results/inspect。
- 21:46–21:50 来源。GitHub 元数据 API 403，改用无 blob 的浅层目录与固定提交原件。Zenodo 与 IME 返回 206，已核对成员 CRC 与实际数组。读取版图、单独开发与参考谱，未看校准或留出响应。已确定 2/3/5 分组，缺独立片号与重复性，限制为器件 pilot。

- 21:50–21:56 协议提交 0b59f84，preregistration.json SHA-256 a85cc7d6f2b2aea2f75f62d610a1dc47c83c19e6dcbd4bc558a7dd67e42b73b4。原始下载落盘 8790405 字节，另计 Git 目录包 266027 字节。已确认 10 个设计实例，预检仅读了两个开发器件、共同参考和资格样本。首次开发 SAX 探针及第一份安装 wheel 的 inspect/demo 退出 0。独立计算覆盖 288 个复元素，未读留出响应。隔离执行 probes.py 曾缺少同目录导入，开封前修复，13 个输入反例及 G0、回归与安装预检通过。下一条为 python -I tools/pic_core_r2/verify_r2.py --fresh --out artifacts/pic_core_r2/fresh。
