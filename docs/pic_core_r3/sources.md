# 数据卡与来源到实现的对应表

原始研究资料可通过以下链接定位。归档内的 catalog/roles.json 逐项给出路径、角色、器件键、条件性几何和对应版本或成员偏移，real/*/registry.json 补上真实读取状态、原文件 SHA-256、字段与扫描身份。共同键为 id。URL 中的提交是数据版本。文件索引与操作账分别在 catalog 和 costs.jsonl。各阶段相对路径从 artifacts/pic_core_r3 开始。R2 旧身份见 seen_data.json，其原有分组在本版整体视为已见。

## 来源与决策

|实际查阅|转化成的判断|落点与限制|
|---|---|---|
|[SAX](https://gdsfactory.github.io/sax/) 与安装件 0.18.2 的 backends/filipsson_gunnar.py、forward_only.py，[gplugins 示例](https://gdsfactory.github.io/gplugins/notebooks/sax_01_sax/)|前馈消元不适用于环。使用端口互连分母，显式接回环路。S 字典转换为输出行输入列。|network.assemble 与 check_circuit.ref。只验证列明拓扑。|
|[SiEPIC EBeam 固定版](https://github.com/SiEPIC/SiEPIC_EBeam_PDK/tree/363fbb52eefa8669100499ab531d3fe7befc4867) 与 [Simphony 源文件](https://github.com/BYUCamachoLab/simphony/blob/5a5e826fb58b2b5ce0355189b3e3b33e2bd8828c/simphony/libraries/siepic/models.py#L1004-L1022)|TE 500×220 nm 的群指数和二阶频率系数。以 μm 输入时转换成 m，损耗 dB/cm 乘 100 再乘 ln(10)/10 得功率 Np/m，场衰减指数再除 2。|原始系数见 pic_models/data/pdk。R3 在同一频偏展开中替换可辨斜率，臂的公共相位不从功率反推。IME 用独立标定。|
|[PhotonForge 高 Q 环](https://docs.flexcompute.com/projects/photonforge/en/latest/examples/High_Q_Ring_DirectionalCouplerCircuitModel.html) 与 [DataModel](https://docs.flexcompute.com/projects/photonforge/en/latest/guides/Data_Model.html)|分开局部模型、频率约定和快速组合。不能把已选耦合支或任意相位插值当真值。|model.make、network.section。没有借用 780 nm SiN 的物理参数，没有运行其 FDTD 或云服务。|
|[多器件工艺变化提取](https://arxiv.org/html/2301.01689v1)|结构长度约束与跨位置的共享量、局部项分开。|real.calibrate 的中心趋势与逐器件局部拟合。没有由拟合准确倒推未知膜厚。|
|[Lu 等，Optics Express 2017，图 3、8](https://doi.org/10.1364/OE.25.009712) 与[实际读取的 PDF](https://github.com/lukasc-ubc/SiP-variability/blob/b96e26205358fef3215b9ea7316120d2fc388595/publications/OE2017-Zeqin-MC/2017_OE_MonteCarlo.pdf)|单总线跑道环直通，名义半径 12 μm、间隙 200 nm、直段 4.5 μm，回路长 2πR+2Lc。论文的标称 t 和 a 不能用作各个实物标签。|A4 中逐成员核对 device、coord_file_line、gds 坐标、TE、die、时间。支持相对电平回放，未取得本批合并 GDS、实测相位或截面。|
|[Twayana 数据](https://doi.org/10.5281/zenodo.5083349) 与[作者全文](https://research.chalmers.se/publication/525131/file/525131_Fulltext.pdf)|作者局部脚本用 √tx exp(iφ)，参考处理包括扣除线性相位。|review/sin.json.gz。两个 801 点历史窗同属一个 SiN 环，按作者坐标复数化，物理模型不参与反推。|

## A · openEBL

[2024-10 固定树](https://github.com/SiEPIC/openEBL-2024-10/tree/090cd97ceaf7805570ad756166686133b5eefe04)。历史缓存是无 blob 的 Git 提交和完整树。重新导出 git ls-tree -r 并逐字节比对，2,020 个路径，catalog/census.csv 包含 1,755 个 MAT 路径。没有 Contents 截断。下载文件逐个比 Git blob，保留仓库 MIT。Applied Nanotools SOI、220 nm、TE、25°C 按目录及仓库设计说明，未核实际温度波动。testResult.header.wavelength 为 nm，rows.channel_1..4 为仪器 dB，单位依据 viewer.py 的 R2 索引。

- 6 件 AdanW、8 件 EnricoRenzi、18 件 ArminTabesh523，另有 7 份参考。EnricoRenzi_MZI1 名义等臂，保留记录，零延迟不定义 FSR。共 31 件非零臂差。双 Y 或 Y 与 2×2 组合按仪器观测的有效两路干涉建模，未辨识各分束元件。Armin 的三张图均查，初版含 60/160 μm，v2 含 80/100/120/140 μm，v3 为 Michelson。每种三实例。提交图中的 Spice_param 和器件标签支持候选映射，两组共用参考 1 和 4。端口映射未证实，因此只用通道 2，不能宣称已去嵌的 S。
- [合并脚本](https://github.com/SiEPIC/openEBL-2024-10/blob/090cd97ceaf7805570ad756166686133b5eefe04/merge/EBeam_merge.py) 遍历提交文件。官方 [Actions 工件](https://github.com/SiEPIC/openEBL-2024-10/actions/runs/11804448351/artifacts/2178301598) 页面返回 404，API 返回 403。无法确认最终写版与工艺实测长度，条件性几何与制造验证分开。无独立片号，18 件的共参考和同运行相关性不能忽略。
- MRR01 已见。MRR02–09 有光路拆分、端接和多个耦合结构，真实 MAT 均导入，但未强行当作单总线环。其余拓扑未注册者在 census.csv 标明，不以文件名当成合格样本。

## B · IME

[固定树与日期说明](https://github.com/lukasc-ubc/SiP-variability/tree/b96e26205358fef3215b9ea7316120d2fc388595/datasets)。41 项 Git 树，MIT，LFS 指针与四次 HTTP 206 中央目录分开保存。chip10、chip13 两份、A4 全档声明大小分别为 67,677,677、668,990,682、45,268,060、489,125,014 B。实际分别解析 371、367、369、2,321 个非资源分支 MAT。对入选压缩成员按偏移获取，ZipFile 读出时检查 CRC，再计算原始 MAT 的 SHA-256。没有下载或核对四个完整 ZIP 的内容哈希。chip10 的原坐标从历史清单核对。Chip13 的 065 文件在两档分别为 2014.01.28 和 2014.03.09 标记，均四通道，70,001 与 7,001 点，文件名日期、说明日期不一致，未建立独立芯片或端口映射，只保留元数据。两份探索文件含仪器设置，不随包再发，索引可重取。

A4 第一批 34 个 die 目录 2,077 条，含 die2 额外三条。第二批 244 条，不等同于新增芯片。die3 缺对应首批目录。按角色固定 8 个 die，每个 6 个版位，48 件和 18 对复扫。scandata.wavelength 按 m 转 nm，power 按负的相对 dB 电平建模，原文件没有绝对参考功率与温度证明。首扫间隔 10 pm，复扫 1 pm，采样步长不能充当仪器分辨率。仅给出档案身份意义下的跨 die 描述，缺制造 GDS、实际测长、独立波长溯源与绝对场。

## C、D 与最终分母

[2024-05](https://github.com/SiEPIC/openEBL-2024-05) 和 [2024-02](https://github.com/SiEPIC/openEBL-2024-02) 的 README 与许可可读。05 的外部测量服务器 TLS 握手失败，curl 35。未绕过 TLS，均未纳入。D 复用已核对的原始成员，保留 CC BY 4.0 署名，未额外获取 5 GB 全档。上游许可随 catalog 与 pic_models/data/NOTICE.md 一起保存。

115 个新增注册记录包括 97 条用于频谱拟合的记录、7 条参考、8 条复杂网络、1 条零臂差与 2 条仅作档案核验的成员。按器件键折叠得到 79 个响应器件，其中开发 18、选择 19、最终留出 42。条件性几何 79，已核最终制造图 0，按 A4 目录支持跨 die 比较的留出 24，具备绝对复场或计量级工艺验收资格 0。已见 R2 资料均不进入这些新分母。
