# PIC Core R2 · 2026-12-19 本地执行

- 21:45 基线 ddd70342460626aa071301432963fcc9f65b6e27。原分支干净。核实任务书 406 行、R1 README、修订记录、合同、核验脚本及调研附件含来源索引。独立 worktree 建立，R1 主包 100/100、依赖 42/42，四个指定 SHA-256 匹配。下一条为 python -I tools/pic_core_r1/verify_r1.py --out <新目录>/fresh。
- 21:46 R1 原包解压后在新环境禁网执行一次 fresh（含 D1/D2），随后 --records --source <新目录>/fresh、probe_records.py --source <新目录>/fresh、probe_portability.py，均退出 0。结果 artifacts/pic_core_r2/r1，公开 24/24、192/192，17/17 语义拒绝。Git 继承由 R2 独立检查，原版脚本未改。下一条为 python -m pic_models inspect --spec examples/pic_core_r2/public_sample.json --out results/inspect。
- 21:46–21:50 来源。GitHub 元数据 API 403，改用无 blob 的浅层目录与固定提交原件。Zenodo 与 IME 返回 206，已核对成员 CRC 与实际数组。读取版图、单独开发与参考谱，未看校准或留出响应。已确定 2/3/5 分组，缺独立片号与重复性，限制为器件 pilot。
