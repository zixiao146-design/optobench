# R4 本地执行与恢复点

目标是让使用者打开自己的工程，实际设计、比较、验证、选择计算并跨工程复用方法。隔离工作树 optobench-pic-workbench-r4，分支 pic-workbench-r4。2026-12-26 15:59 CST 起。原 pic-core-r3-revision 干净，基点 903e43eca1d03008a6b47c81ae51ba9b477fe473。只向 R4 目录写入。

## G0 来源与复用

git rev-parse HEAD、git status、git worktree list，原主包及 evidence 包 shasum -a 256 -c 均 0，分别为 118b3d9831db56cb611b5748f66da63820209ca1c010b7575012e6ca3b87d7fc、3f4e7004b665886cb06fe5161eb67896cb70b7a5f90d34a5ae3e6627890954c1。隔离环境 /private/tmp/pic-r4-20261226/env 已离线安装 packages/pic_models/requirements.lock，pip check 0。M4 Max、64 GiB、macOS 26.6.2、arm64、Python 3.13.13、JAX CPU x64，单进程及 BLAS 单线程。无模型请求。下一步运行 pic-workbench capabilities 和开发工程。

- 直接复用 pic-core 1.0.1 风险判据、pic-models 3.1.0 的 guard、network 的四种 SAX 网络、check_circuit 独立 NumPy 矩阵和原子写入。仅取三份 R3 已见公开 dev 的同源卡，不重新拟合。
- 适配 cascade 的导入门禁、局部模型和端口约定。既有 gradient 绑定单卡特定端口，新增工作点 AD 与差分；不改原验证器、固定三步客户端或历史资产。
- 新增工程图、缓存、预算日志、数值研究、动作排序、方法证据、工作指南与 CLI。任意网表、器件电控、工艺标定、连续域证明和跨平台验收不在本版内。
- 参考 [OS Optics 状态](https://github.com/JunLin615/os-optics/blob/main/src/os_optics/evaluation/state.py) 与 [依据](https://github.com/JunLin615/os-optics/blob/main/src/os_optics/contracts/basis.py)，区分会话、身份、执行和未计算。参考 [Kit 设计树](https://github.com/JunLin615/os-optics-kit/blob/main/docs/en/design-tree.md) 与 [经验条件](https://github.com/JunLin615/os-optics-kit/blob/main/skills/optical-design/guides/knowledge.md)，拆开节点与方法。[SAX 文档](https://gdsfactory.github.io/sax/) 仅作接口参考，本机 sax 0.18.2。未移入外部实现。artifacts/pic_workbench_r4/references.json 列出 7 份 GitHub 文件实际 blob 与字节，另有网页工具返回约 12k 字符，不含传输开销。无新下载依赖或数据文件，预算 512 MiB。

## G1 数值最小闭环

16:09，临时环境 python -I /private/tmp/pic-r4-20261226/pilot.py 退出 0。四模板各 1 个开发点，33 点试算、两方向各两步差分、17 点扫描加局部细化、四网格独立矩阵核对。double 优化最低透射约 0.821，hybrid 约 0.689，后者未达开发目标 0.72；ring 有一次达到局部迭代上限，保留 UNRESOLVED，独立网格判定分列。默认每工程 24 次数值决策、512 正向、64 梯度、262144 点足够，保留该配置。下一步接入预算计划、可追溯模型替换及经验复用。

## G2 工作台与 B/C 开发演示

16:15，CLI demo 在新目录正常完成。开发脚本 pilotbc.py 首次在端点近并列且已经独立复算后请求执行空计划，返回 NO_ELIGIBLE_ACTION，保留试验记录。pilotbc2.py 在开局有可辨梯度时先计划，执行后段模型对照，余量增加约 0.00652，主修订未变。不同工程方法复用成立，高门槛复核后暂停。独立矩阵比较加入用户原网格，避免非嵌套漏点。工作台单元测试与静态检查通过。下一步冻结场景，再按 skill 真实操作。

原仓库回归命令和输出摘要见 regression.json，全部退出 0。独立旧包环境的 27 个测试、smoke、R1 D1/D2、公开 demo 24/24、dev 192/192、原 R3-rev1 hybrid1 级联与 verify。仅公开走查，旧正式重验未运行。

自检重点仍是实际使用。优先核对真实导入、预算失败、中断、退回原候选和重绑，不增加展示系统。

## G3 功能验收

冻结提交 7bb48363f8b33e48725ae49869e48ffb9ba77419，后续未编辑被冻结的输入、判据或实现。16:20 起 python -I tools/pic_workbench_r4/qualify.py --out "$T/qualification" 退出 0，F2/F3/F4/F7/F8 通过，26.90 秒，峰值 1700921344 字节。A、B、C、unknown、stress 实际调用存入同级 PIC-Workbench-R4-session-7bb48363/commands.jsonl。live.py --mode archive 与 --mode check 都退出 0，53 次操作中 50 次退出 0，3 次预期拒绝退出 2，累计命令墙钟 55.35 秒。高要求工程未达标，方法暂停。完整动作按序见 operations.json.gz 的 log 序列。构建使用冻结树 git archive、固定 SOURCE_DATE_EPOCH、pip wheel --no-index --find-links 指向临时离线 setuptools 缓存，产出 4.0.0 wheel。下一步从独立检出离线运行 install.py 和 replay.py。

## G4 独立安装与复演

以 958f601b5655a9961f4f8d50a3677120e9ad4e05 建立新的只读用途 detached 检出，运行前后干净。在源码目录外无 PYTHONPATH，使用 python3.13 -I tools/pic_workbench_r4/install.py --env "$B/.pic-workbench-r4-7bb48363" --wheels "$B/OptoBench-PIC-Core-R1-rev1-wheels-macos-arm64-cp313-89fd9ac29.zip"（脚本用检出绝对路径），22.62 秒退出 0。42 份 wheel 哈希、pip check、导入位置和源码比对通过。以该环境 python -I tools/pic_workbench_r4/replay.py --out "$T/freshcheck" 运行，100.67 秒退出 0。身份、4 项轻量回归、归档、五项边界、53 步操作及成本匹配。完整命令记录见 independent.json。边界双份摘要 d50e53cf822b80838e5956799c99c4963ea3a02206654f720a8fe056dc916cb1。硬件与阈值不变。

## G5 固定与交付

后续只增补交付文档、独立收据及导出设计，执行器与验收条件保持冻结。发布 ZIP 含检查清单，外层收据列最终 Git 身份、验证命令、制品摘要和退出码，避免在提交中自引用。开发环境和中断注入目录不随包发布。原发布物和原工作树保持原样。Linux、Windows 未运行。CALIBRATION_UPDATE 无新标定运行，保留阻塞；现有真实模型对照可执行。方法示范库已因压力工程的反例暂停。

当前 Mac 可从工作树根目录直接复核，使用一条命令
```sh
../.pic-workbench-r4-7bb48363/bin/python -I tools/pic_workbench_r4/replay.py --out "$(mktemp -d)/review"
```
已完成本轮，下一次按用户指定的外部工程开始。不自动发起新研究。
