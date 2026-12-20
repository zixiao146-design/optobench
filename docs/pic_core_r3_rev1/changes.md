# 从 OB-PIC-3.0 到 OB-PIC-3.1

原发布 97afa3bd4 和 pic-models 3.0.0 保留。新安装件 pic-models 3.1.0，SHA-256 为 `10b335ca28da78093edf0fd974594940569799e3ee368ffd5d1d40444c5f5526`，依赖继续使用 pic-core 1.0.1。结果路径从 `artifacts/pic_core_r3` 分到 `artifacts/pic_core_r3_rev1`。源码主要在 `packages/pic_models/src/pic_models/rev1`，执行工具在 `tools/pic_core_r3_rev1`。

|工作包|旧问题和修订|查验|
|---|---|---|
|D1|原裁判固定潜在参数。新裁判用带噪已购观测，逐候选验证连续参数见证和全域排除下界，覆盖不完保留未决|`certificate.py`、`verify.py`、`controls/`。旧九例均有合法补偿。正式 3 个未决见 `analysis/unknown.csv`|
|D2|原模型早于设计检查提交接受。新接口将选测、选集合和检查后终答分开，保留意图与公共保护|`public.py`、`client.py`、`engine.py`。两例原始时序回归，新 96 题保护前后 53 对 57。`analysis/guard.csv`|
|D3|种子重演的最后一位曾阻断 DEVICE。新增状态附录按原摘要锁定，归档身份和重演精度分别核对|`legacy.py`、`r3/records.py`、`r3/__main__.py`。旧规范状态附录摘要 `12bf7206080489e8a32a78672b0b898073ea35aece9a732f695a2b6c06772839`。Mac 实跑，Linux 未运行|
|D4|原有迁移结果缺少同点插值及本件对照。新五法沿用历史掩码与揭示索引|`retrospective.py`。42 件 210 条，4 条迭代到限，保留全部预测。没有新增盲测|
|D5|原 1/8 为固定配置。新外部 JSON 接口真正调用 SAX 搜索单相移，独立公式复演搜索轨迹与加密网格|`cascade.py`。八例回归及十六个新规格，域拒绝和显式矛盾不调用后端|

初步试验、独立复算、发行安装的适用范围见[报告](report.md)与[复核说明](README.md)。历史辅助工具指向原发布，按本版 README 的新入口操作。解包时务必同时保留包外收据文件。
