# R3-rev1 运行日志

- 11:58–12:00 由原任务 ZIP 解压，无覆盖，逐项核验 27 条任务材料。三份发行 ZIP、原收据、冻结祖先、旧工作树均确认。复制两份脚本到新目录运行，退出 0。旧 7331 文件、42 依赖、3984 运行、256 状态通过，九个替代解释与两个时序反例重现。副本 release_audit.py 的 Linux 文字和收据文件名检测为原脚本常量，实际平台为 Mac，原收据另按完整文件名核验。当前无可用 Linux 容器命令。下一条为 python tools/pic_core_r3_rev1/export.py。
- 12:02 D3 初验。export.py 强制从原始解包代码导入，256 个规范状态逐个绑定 3984 个原 hidden_hash 后生成修订附录。python -m pic_models.r3 records --numeric-only 完整返回 0，16.76 秒，97 谱、11 表。Mac 256 个种子重演字节相同。下步 python tools/pic_core_r3_rev1/controls.py。
