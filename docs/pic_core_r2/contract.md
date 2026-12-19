# 从文件到观测的合同

## 来源和身份

[资格表](../../packages/pic_models/src/pic_models/data/eligibility.json) 与 [文件索引](../../packages/pic_models/src/pic_models/data/files.json) 按 file_refs 连接。引用范围含该来源的共同说明及配套文件。每条原件有日期、固定 URL、版本、SHA-256 和字节数。Git 文件保留 blob，归档保留取段参数和 CRC32。[网络记录](../../artifacts/pic_core_r2/downloads.json) 给出分段正文哈希，完整原件和节选分别计量。资格表是开封前判断，开封后的分母和结果见 [score.json](../../artifacts/pic_core_r2/fresh/data/measured/score.json)。共检查以下四条来源，未再扩大搜索。

|来源与实际读取深度|观测及用途|不能支持的主张|
|---|---|---|
|[openEBL](https://github.com/SiEPIC/openEBL-2024-10/tree/090cd97ceaf7805570ad756166686133b5eefe04) 的 README、[viewer](https://github.com/SiEPIC/openEBL-2024-10/blob/090cd97ceaf7805570ad756166686133b5eefe04/measurements/viewer.py#L138-L151)、GDS 与 12 份 MAT|Applied Nanotools SOI、220 nm 硅、氧化物包层。目录标记 TE 1550、25°C。波长 nm 和传输 dB 据查看器。1 份微环开发、10 份 MZIa、1 份直通参考|MAT 不给端口绝对相位、独立误差预算、实际温度记录或芯片身份。仪器通道无法直接解释为复 S|
|[Twayana 论文](https://research.chalmers.se/publication/525131/file/525131_Fulltext.pdf) 第 2 图测量与[归档](https://zenodo.org/records/5083349) 的目录、两个 README、两份处理脚本及两个 MAT|文件共 5,090,284,167 字节，只取目录和小成员。脚本使用 freq、tx 和 phi 构造 sqrt(tx) exp(+i phi)。两条各 801 点。论文的 Htot/Href 用最短通路作参考，再扣线性相位。SiN、quasi-TE|历史公开 sources.json 的 DOI、文件名、MD5 0c7f8cb6fb7a49f306ce1db49c54cda9 相同，按历史来源处理。未以同环两谱冒充新器件。未逐个比对旧 57 个窗。未重建整扫，未拟合分裂的临界例|
|[SiP-variability](https://github.com/lukasc-ubc/SiP-variability/tree/b96e26205358fef3215b9ea7316120d2fc388595) 的 README、LFS 与实际成员|6 个 ZIP 路径返回指针。对 67,677,677 字节的 chip10 归档，读取 262,144 字节尾部和 131,072 字节头部。首个真实 MAT 有 wavelengths 10000×1、power_matrix 10000×2，数值范围分别为 1.5e−6 至 1.59999e−6、−100 至 −11.244|文件名给出 A1、S3-1、chip10 和坐标。单位、路径和端口映射未充分核准，其余包未按整片读出。371 和 2074 为论文记载，均未计入本轮分母|
|[SiEPIC EBeam PDK](https://github.com/SiEPIC/SiEPIC_EBeam_PDK/blob/363fbb52eefa8669100499ab531d3fe7befc4867/Lumerical_EBeam_CML/EBeam/source_data/wg_integral_source/WaveGuideTETMStrip,w=500,h=220.txt) 与 [Simphony](https://github.com/BYUCamachoLab/simphony/blob/5a5e826fb58b2b5ce0355189b3e3b33e2bd8828c/simphony/libraries/siepic/models.py#L995-L1028)|同名 64 字节文件 SHA-256 相同。采用前者系数，对照后者 waveguide 源码的列、频率、损耗及符号，无 Simphony 运行依赖|原始拟合批次、测量或 EM 来源及精度保证未知。两份副本不构成独立验证|

分发采用各固定仓库的许可及归档许可，见 [NOTICE](../../packages/pic_models/src/pic_models/data/NOTICE.md)。四套来源不混合估参。旧真实芯片仅查公开来源说明和归档摘要，未打开封存题面、原答或私有映射。调研附件第 7–10、12–14 节及索引用作范围参考，实际单位和数值以所列文件为准。

## 固定模型

[模型卡](../../packages/pic_models/src/pic_models/data/model.json) 定义输入和能力。R2 的 pic_models.leaf 单独调用 SAX，复用原 pic_core.circuit 的理想 Hadamard 分束、连线和复矩阵转换。没有改动 R1 simulate 注册表。实测子轨复用 R1 beta 的斜率，不拿理想四端口的全部响应与单条强度谱比较。

- 单模功率归一化，b=S a。轴依次为波长、出射、入射，顺序 in0、in1、out0、out1。锁定 SAX 0.18.2 的 sax/s.py 中 _scoo_to_sdict 和 _sdense_to_sdict 均给出键 (入射,出射)。因此 S[j,i] 对应 (port_i,port_j)。非对称夹具覆盖 z,a,m → a,m,z 及往返，方向测试不增加器件。
- 固定 500×220 nm strip TE 设计。λ₀=1.55 μm，n₀=2.44553，nɡ=4.19088，D=0.000354275，末项仅按源代码的 SI 组合解释。K=2πn₀/λ₀+nɡ Δω/c−Dλ₀² Δω²/(4πc)。在正频波约定转换下，源函数的 +iKL 转到 exp(+iωt) 下的 −iKL。τ=−d arg(H)/dω=L dK/dω，等价 λ² d arg(H)/dλ /(2πc)。中心为 L nɡ/c。未对每条谱重配相位。
- 以每臂两端为参考面，假定无反射、互易。损耗 l 为工程指定的 dB/cm。α功率=100 l ln(10)/10，场因子 exp(−α功率 L/2)。独立对照直接取功率 10^(−100 l L/10) 的平方根，构造 H diag(g₁,g₂) H 并放入两个交叉块。理想混合矩阵 H 取归一化 Hadamard。只在采样点检验被动性和互易，幺正性只要求无损工况，不投影数据。
- 工程使用窗口为 1520–1580 nm、10–800 μm、0–10 dB/cm，温度、偏置不可调。只解析求值，不插值或外推。该范围限制数值计算，未获原模型全带有效性证明。空间频率偏移用 2×10⁴ m⁻¹ 保守包住，取各绝对相位项上界之和 Φ，要求 32 ulp(1)(1+Φ) 小于 1e−9。短无反馈电路的工程筛选不推广至高 Q。无对齐、无持久模型缓存。无效值在组网前拒绝。
- 只验证在固定点对第二臂长度的实功率梯度，波长、损耗、宽高导数均不作为公开能力。宽高只允许离散选定，不返回零冒充导数。六点矩阵逐点保存 real、imag、power、valid_mask，另有原始波导文件、探针文件及处理脚本哈希。
- 实测记录的 0.004 nm 是波长步进，仪器分辨率未知。归一化 NPZ 保留观测、掩码、相对读数、平滑值与谷下标。未声明本征功率、相位、Q 或绝对场。验证状态与计算有效性独立，任何没有实验阈值依据的结果均保留 UNDETERMINED。
