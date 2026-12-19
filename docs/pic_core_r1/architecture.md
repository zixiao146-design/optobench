# 架构与公共调用

R1 只有正向能力。应用可直接导入独立 wheel。依赖方向是调用方 → pic_core → JAX，四端口电路另走 SAX。旧协议的导入只发生在外置兼容目录。数值包不读取题库、不访问网络，无裁判和模型服务依赖。

```python
from pic_core import SweepSpec, simulate

r = simulate(
    "ring",
    {"lambda0_m": 1.55e-6, "n0": 2.4, "ng0": 4.2,
     "length_m": 62e-6, "alpha_power_per_m": 1350.0, "K": 0.09},
    SweepSpec("wavelength", "nm", [1549.9, 1550, 1550.1]),
    ["through"], ["complex", "power"], mode="TE0",
)
assert r.execution == "COMPLETED"
print(r.quantities["complex"]["real"][1][0][0])
```

- `contracts.py` 注册 ModelSpec、CircuitSpec、SweepSpec 和 PortSpec。公共函数接受注册名或与注册内容一致的模型规格。simulate 不接受题号、任务、私有标识、隐藏点、目标或阈值。
- `api.py` 规范化参数和轴，校验物理范围，再进行同步计算。from_document 接收严格 JSON 对象，字段为 model、version、parameters、sweep、requested_ports、observables、mode。长度参数直接用以 _m 结尾的字段。坐标显式标单位。单通道或完整矩阵用同一轴结构。
- `physics.py` 是可组合的 JAX 表达式，供经过校验的入口与数值测试调用。底层表达式本身不执行范围校验。电路用 `circuit.py` 的四个元件实例和四条连接，固定 SAX filipsson_gunnar 后端。没有替代闭式回退。
- `SimulationResult.to_dict()` 保留 execution、model_scope、scope_basis、numerical_checks、physical_validation、quantities、provenance、diagnostics 和 cost。执行状态为 COMPLETED、INPUT_ERROR 或 BACKEND_ERROR。域外返回 OUT_OF_DOMAIN；尚未检查适用范围时标为 NOT_CHECKED。模拟入口只检查有限性。与独立参考的比较另记在验收结果。未执行的迭代标 NOT_APPLICABLE。
- 输入摘要使用规范化 JSON，包含模型版本、SI 网格与顺序、端口、参考面、参数和观测。等价的单位转换、相同 t 与 K 归一化至同一物理配置。每个进程仅复用按模型与形状编译的代码，参数与坐标每次重新传入，不缓存响应。首次编译计时含首次装配与 lowering；复用时 compile_seconds 为 null。执行计时等待设备就绪。总用时还含输入与输出转换。一次向量调用单列采样数，未测 FLOP 记 null。

## v1.1 的边界

`integrations/pic_core_v11/verify_public.py` 在导入旧协议前拒绝 demo、dev 之外的套件，设置新空目录。Git 运行取旧树 src，解压交付物运行取经哈希检查的原始 ZIP 内的旧 wheel，先解开到临时目录，再放入本进程导入路径以便旧加载器能从磁盘读取公开 config.json。它不会安装到独立核心环境。

验收侧保留键和评分资料。B1 先从 packet 选择动作，engine.act 使用 backend 参数执行 PublicAdapter.compute。适配器仅取普通参数、坐标和端口。求值期间屏蔽旧 solver.compute、field、response、judge、bank.load 并监测 pic_core.simulate。旧工具独立运行于对照侧。逐题对照返回语义、每个端口复响应、相容索引、判分与旧工作量。两次额外 check 不进入分母。新调用与采样量详见 sidecar.jsonl。

验收工具通过进程和导入边界分开旧协议与新核心。兼容程序与裁判在同一受信任进程内，调用探针不提供恶意代码沙箱。未发布独立拟合、通用逆向设计或任意电路综合 API。
