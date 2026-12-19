# R1 模型卡

所有模型的共同声明为 **ANALYTIC · DECLARED · calibration=none · physical_validation=NOT_VALIDATED**。版本 1.0.0。所有示例采用独立声明的无量纲场系数、SI 几何和衰减参数。进入声明域仅说明通过输入检查。

|模型名|变量与范围|输出与适用假设|
|---|---|---|
|ring_phase|a∈[0,1]，t∈[0,1)，x 为 rad|单总线、单模、无反射、实自耦，H=(t−a e⁻ⁱˣ)/(1−at e⁻ⁱˣ)|
|mzi_phase|u,v∈[0,1]，delta_rad 与 x 为 rad|单一激励，(u±v exp(i(x+δ)))/2|
|arm|公共波长参数和 length_m、alpha_power_per_m|单程传输 g=exp(−αL/2−iβL)|
|ring|臂参数与 t∈[0,1) 或 K∈(0,1]|直通 H=(t−g)/(1−tg)，排除 t=1 的退化端点，不加分母修正|
|sax_mzi|公共波长参数，length1_m、length2_m、alpha1_per_m、alpha2_per_m|固定网表，两臂共用色散。完整双向四端口 S，独立对照见[物理约定](conventions.md)|

- x、delta_rad 的工程输入界为 ±10⁵ rad。公共波段和 lambda0_m 都限 1520–1580 nm。n0∈[1,4]，ng0∈[1,6]，长度在 (0,0.01] m，功率损耗在 [0,10⁵] m⁻¹。仅考虑同偏振 TE0。波长和损耗公式见[约定](conventions.md)。
- 示例材料 n₀=2.4、ng₀=4.2、λ₀=1550 nm，均为教学数值。微环 L=62 µm、α=1350 m⁻¹、K=0.09。MZI 的两臂长分别 55 和 56.2 µm，损耗系数为 1500 和 3000 m⁻¹。
- 工具只返回声明通道和实际计算状态。极端光程、小分母的条件数没有系统测量。验收只覆盖[预设用例](validation_plan.md)。没有偏振转换、高阶色散、反射、多模、真实器件分裂、版图提取、电热调谐或工艺角模型。没有从有限采样推断连续频带、Q 或 FSR。
