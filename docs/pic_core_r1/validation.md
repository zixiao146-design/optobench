# G0–G6 实测记录

2026-12-19，基于先行提交 `f887fd2` 的[固定计划](validation_plan.md)，输入、阈值均未调整。完整收据见 [verification.json](../../artifacts/pic_core_r1/verification.json)。这里的 PASS 表示所列程序与数值检查通过。所有物理验证字段仍为 NOT_VALIDATED。

## G0　两份基线分别核验　PASS

- 旧冻结 561c2056873157456b76f397e7494386c447ce0d 是最终基点 82dbbf718ac5308122a4d491b5593cfa25e564b0 的祖先。Git 比对该基点的 719 个旧文件，无修改、删除或改名。新增内容限六个 R1 目录。旧科学源文件集合与正式产物由原公开核验程序再检。
- 原包 OptoBench-v1.1-82dbbf718.zip 的 SHA-256 为 `3746d8a35b66638c7e558e491ad289459b6caebf22a54840e1f4855258022fbb`。独立解包后文件集与 SHA256SUMS.txt 的 140/140 一致，清单自身另计。旧打包脚本另生成 wheel、HTML 和清单并截短 STATUS，两种来源各自保留。
- 在快照和 Git 分别运行 `python scripts/verify_v11.py` 返回 0。旧 v1.1 专项 8/8，原仓全部 27/27 测试和微环 smoke 通过。首次只在外层给 PYTHONPATH 导致两个旧 CLI 子进程找不到包，改用原发布 wheel 的独立环境通过，旧测试中出现未关闭 SQLite 连接的 ResourceWarning，未修改历史实现。核验输出的 3909 次正式生成属于 v1.1 历史。
- 发布物不带 .git。包内复核会重验原 ZIP 和旧测试，标出 Git 不在包内。Git 对比的实测证据保存在原收据中。

## G1　安装、隔离与材料　PASS

Apple M4 Max，macOS 26.6.2 arm64，CPython 3.13.13，pip 26.0.1。pic-core 1.0.0 使用 JAX 和 jaxlib 0.8.2、SAX 0.18.2、NumPy 2.3.5，CPU x64 已开启，使用 float64 / complex128。新环境禁网，用本地 wheel、--no-index 和 --require-hashes 安装，pip check 通过。源码外用 -I 运行原生案例，导入自 site-packages，未安装 optobench。API 文档中的 1550 nm 示例实部为 −0.059587381864480246。

构建用 setuptools 82.0.1。发布的是已构建 wheel 与运行依赖，未包含 Python 解释器和构建环境。新 wheel 的 SHA-256 为 `cee19c78aa793a4c5baa30c2ac9cbff1a7da02804c4d8cd437640befb854cda8`。见[版本及哈希](../../packages/pic_core/requirements.lock)与[全部 40 个 wheel 的文件、来源许可和声明位置](../../packages/pic_core/wheels.csv)。保留 39 个第三方 wheel 原件和各自许可，含 klujax 的 LGPL-2.0-only。另附 [scikit-rf 许可](licenses/scikit-rf-1.13.0.txt)，取自[同版上游](https://github.com/scikit-rf/scikit-rf/blob/v1.13.0/LICENSE.txt)。

依赖选择查阅 [SAX 0.18.2 元数据](https://pypi.org/project/sax/0.18.2/)及[仓库](https://github.com/gdsfactory/sax)，组件连接参照 [SAX Quick Start](https://gdsfactory.github.io/sax/nbs/examples/01_quick_start/)。按 [JAX 精度设置](https://docs.jax.dev/en/latest/101/default_dtypes.html)和[计时说明](https://docs.jax.dev/en/latest/benchmarking.html)启用 64 位与同步计时。具体单位、相位和参考面采用[本轮约定](conventions.md)。这些网页只供查证，离线执行不依赖它们。

## G2　公开 B1 逐题验收　PASS

|公开套件|通过|新核调用|旧协议计量|内核采样|端口复数对照|旧专用反演|最大复场绝对差|功率绝对差|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|[demo](../../artifacts/pic_core_r1/demo/questions.csv)|24/24|60|158|178|232|8|9.93014e−16|1.11022e−15|
|[dev](../../artifacts/pic_core_r1/dev/questions.csv)|192/192|480|1288|1448|1904|64|1.26585e−15|1.44329e−15|

两个进程各预热六种公开尺寸，耗时 0.131262 和 0.129822 s。随后含对照和评分的循环为 0.007845 和 0.058808 s。最长工具调用 0.0008185 s，沿用 2 s 限时。各 72 例前向、候选诊断、专用设计。额外两次 check 对应四次新核调用、11 个相位点，不进入 216 题。统计逐笔见 [demo](../../artifacts/pic_core_r1/demo/sidecar.jsonl) 和 [dev](../../artifacts/pic_core_r1/dev/sidecar.jsonl)。

适配器执行时禁止调用旧计算器、旧场、加载器和裁判，探针逐题观察到 pic_core.simulate。独立旧实现只在外部用于比对。实部、虚部最大绝对差 9.99201e−16 和 1.22125e−15。逐点容差为 1e−12 + 1e−10 × |参考|。端口、兼容集合、预算、合法与成功标记全同，连续评分量按数值容差比较。原题 0.02 阈值只用于判原任务。非唯一解检验响应与约束，无逐参数相等假设。仅执行一次修复后的完整公开套件，首次 demo 失败与发布包专用导入修复见 [STATUS](STATUS.md)。

## G3　色散、单位与极限　PASS

[微环 101 点](../../artifacts/pic_core_r1/native/ring.csv)分别对独立展开式和同传播相位的相位域模型，最大复差均为 1.315352e−13，功率差 7.260859e−14。臂单独的复场差 2.180657e−13。m、um、nm 等价输入与 K 转 t 差值均为 0。功率损耗换算误差 3.33e−16。由差分恢复 ng=4.199999999985147，β 斜率相对误差 4.741e−11。ng 改到 4.0，复场最大变化 0.0247825。非奇异无损环功率偏差 4.44e−16。第 96 阶共振、a=t=0.9 时直通场模 1.114e−13。t=1 明确排除。

## G4　SAX 组件连接　PASS

[网表](../../artifacts/pic_core_r1/native/netlist.json)实际使用 filipsson_gunnar。每种状态 5 个波长各 16 个复元素，共 [160 项逐元素对照](../../artifacts/pic_core_r1/native/scattering.csv)。独立参考以 NumPy 做矩阵乘法。非对称数据经字典和矩阵往返，方向相符。移除已知公共相位后旧 MZI 正相位输出最大差 1.404e−13。

|状态|最大复差|最大奇异值|互易残差|幺正残差|
|---|---:|---:|---:|---:|
|有损|1.01670e−13|0.9595892026574728|0|0.11717089，记录且保留损耗|
|无损|1.08165e−13|1.0000000000000002|0|4.441e−16|

## G5　同一电路求导　PASS

1550 nm 的端口功率为 0.718369245997。长度和衰减分别按 1e−7 m 和 1e4 m⁻¹ 缩放。自动微分和中央差分共享 SAX 路径。[四项对照](../../artifacts/pic_core_r1/native/gradient.csv)均满足预定门槛。最大相对误差 1.57714e−7。

|参数|无量纲导数|h=1e−3 绝对差|h=1e−4 绝对差|
|---|---:|---:|---:|
|第二臂长度|+0.333781946624|5.26420e−8|4.39403e−10|
|第二臂功率衰减|−0.196525240526|7.27274e−9|7.27796e−11|

一次梯度请求和八个差分点共九次电路求值。梯度核验编译用时 2.25314 s，执行 0.05190 s。微环首次编译及执行分别为 0.03774 和 0.000218 s，MZI 为 0.20293 和 0.000333 s。计时包含本机环境影响，不用于资源排名。

## G6　状态和证据　PASS

[19 项检查](../../artifacts/pic_core_r1/native/rejections.json)包括 18 个输入拒绝和一次主动注入的后端故障。1600 nm 请求返回 INPUT_ERROR、OUT_OF_DOMAIN，quantities 为空，CLI 退出 2。注入故障返回 BACKEND_ERROR。JSON 往返与端口重排通过。参数、采样或顺序、模型版本及端口变化可由摘要区分。只报告实际检查的有限性和独立比较，无迭代收敛或实测标记。
