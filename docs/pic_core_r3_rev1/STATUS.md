# R3-rev1 运行日志

- 11:58–12:00 由原任务 ZIP 解压，无覆盖，逐项核验 27 条任务材料。三份发行 ZIP、原收据、冻结祖先、旧工作树均确认。复制两份脚本到新目录运行，退出 0。旧 7331 文件、42 依赖、3984 运行、256 状态通过，九个替代解释与两个时序反例重现。副本 release_audit.py 的 Linux 文字和收据文件名检测为原脚本常量，实际平台为 Mac，原收据另按完整文件名核验。当前无可用 Linux 容器命令。下一条为 python tools/pic_core_r3_rev1/export.py。
- 12:02 D3 初验。export.py 强制从原始解包代码导入，256 个规范状态逐个绑定 3984 个原 hidden_hash 后生成修订附录。python -m pic_models.r3 records --numeric-only 完整返回 0，16.76 秒，97 谱、11 表。Mac 256 个种子重演字节相同。下步 python tools/pic_core_r3_rev1/controls.py。
- 12:04 D1。controls.py 开发期小上限 32769 有 1/64 未决，改 262145 后正式前开发验收 64/64，12 个强 IQ 单解、16 个 S2 多解、9/9 已见补偿。另检验 64 个阈值、3072 个区间像、空读数/模型族不足/未决。退出 0，1.17 s。下一条为 python -m pic_models.rev1 run dev --out artifacts/pic_core_r3_rev1/dev。
- 12:07–12:10 D2 开发 480 个确定性运行和 24 会话（72 次请求，最长提示 2721 token），总 82.12 s，结果均归档。D4 开发 18×5 预检 2.98 s。D5 两拓扑原八目标实际优化后独立验算 8/8。三者退出 0。inputs.json 锁定实测配置、隐藏见证和 16 个新规格。下一条为 python tools/pic_core_r3_rev1/studies.py。
