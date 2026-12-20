# PIC Core R3 本地状态

- 10:47–10:49 核实 AGENTS、STATUS 与两代发布说明，git merge-base --is-ancestor、三份 shasum -c 与两个 wheel 均符合。原树干净。新工作树 pic-core-r3。首次日志路径拼接失败，未执行计算，改 basename 保留错误。隔离复演中。两仓缓存 Git 全树重导出 cmp 返回 0，2020/41 项。无新增谱读取。下一条为 python tools/pic_core_r3/collect.py metadata。
- 10:50 两代独立 ZIP 安装，总 110.15 秒，原记录、新 fresh 与新 records 退出 0。R1 24/24、192/192，R2 9/9 测试。首个环境同时传了不存在的 R2 搜索目录，pip 已忽略，两个依赖检查均返回 0。见 history/execution.log。四份 ZIP 目录 206；合并版图 403/404，05 外链超时。冻结分组，下一条为 python tools/pic_core_r3/collect.py dev。
- 10:55 8132a41 后执行 collect.py dev 与 selection，62 个成员含参考、归档和网络，preflight 耗时 40.33 s，49 个带非零几何的谱含复扫，拟合成功与否均留。真实零样本 48 条预测 SHA-256 60a35f900836f7cffb53a249f347c23bd3a5be09a3caab3b818d67136dd546f5。四拓扑三点预检可执行。下一条为 python tools/pic_core_r3/collect.py holdout。
