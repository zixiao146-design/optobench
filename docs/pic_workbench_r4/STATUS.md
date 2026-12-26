# R4 本地执行与恢复点

目标是让使用者打开自己的工程，实际设计、比较、验证、选择计算并跨工程复用方法。隔离工作树 optobench-pic-workbench-r4，分支 pic-workbench-r4。2026-12-26 15:59 CST 起。原 pic-core-r3-revision 干净，基点 903e43eca1d03008a6b47c81ae51ba9b477fe473。只向 R4 目录写入。

## G0 来源与复用

git rev-parse HEAD、git status、git worktree list，原主包及 evidence 包 shasum -a 256 -c 均 0，分别为 118b3d9831db56cb611b5748f66da63820209ca1c010b7575012e6ca3b87d7fc、3f4e7004b665886cb06fe5161eb67896cb70b7a5f90d34a5ae3e6627890954c1。隔离环境 /private/tmp/pic-r4-20261226/env 已离线安装 packages/pic_models/requirements.lock，pip check 0。M4 Max、64 GiB、macOS 26.6.2、arm64、Python 3.13.13、JAX CPU x64，单进程及 BLAS 单线程。无模型请求。下一步运行 pic-workbench capabilities 和开发工程。

- 直接复用 pic-core 1.0.1 风险判据、pic-models 3.1.0 的 guard、network 的四种 SAX 网络、check_circuit 独立 NumPy 矩阵和原子写入。仅取三份 R3 已见公开 dev 的同源卡，不重新拟合。
- 适配 cascade 的导入门禁、局部模型和端口约定。既有 gradient 绑定单卡特定端口，新增工作点 AD 与差分；不改原验证器、固定三步客户端或历史资产。
- 新增工程图、缓存、预算日志、数值研究、动作排序、方法证据、工作指南与 CLI。任意网表、器件电控、工艺标定、连续域证明和跨平台验收不在本版内。
- 参考 [OS Optics 状态](https://github.com/JunLin615/os-optics/blob/main/src/os_optics/evaluation/state.py) 与 [依据](https://github.com/JunLin615/os-optics/blob/main/src/os_optics/contracts/basis.py)，区分会话、身份、执行和未计算。参考 [Kit 设计树](https://github.com/JunLin615/os-optics-kit/blob/main/docs/en/design-tree.md) 与 [经验条件](https://github.com/JunLin615/os-optics-kit/blob/main/skills/optical-design/guides/knowledge.md)，拆开节点与方法。[SAX 文档](https://gdsfactory.github.io/sax/) 仅作接口参考，本机 sax 0.18.2。未移入外部实现。artifacts/pic_workbench_r4/references.json 列出 7 份 GitHub 文件实际 blob 与字节，另有网页工具返回约 12k 字符，不含传输开销。无新下载依赖或数据文件，预算 512 MiB。
