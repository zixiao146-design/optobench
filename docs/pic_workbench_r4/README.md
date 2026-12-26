# OptoBench · PIC Workbench R4

本机工程工具。用外部 JSON 打开双 MZI 或混合级联，查看最紧约束，调首段理想相移，比较候选并用第二套矩阵计算验证。也支持单 MZI 和单环。只评估 TE、1520–1580 nm 内的归一化功率。每个工作目录可持续操作，退出终端后仍保留历史。

## 五分钟开始

在解压目录或本分支根目录执行。将原离线依赖包 `OptoBench-PIC-Core-R1-rev1-wheels-macos-arm64-cp313-89fd9ac29.zip` 放在其上一级。该包 SHA-256 为 `65045d3213c5f26023810b5294405957e038268a01415b3fa08fbd3e4d93f9d0`。实跑平台为 Apple Silicon Mac 与 Python 3.13.13。安装不访问索引，目录必须是新的。依赖包若在别处，用 `--wheels 路径`。

```sh
python3.13 -I tools/pic_workbench_r4/install.py --env ../.r4-env
source ../.r4-env/bin/activate
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 JAX_PLATFORMS=cpu JAX_ENABLE_X64=true
pic-workbench capabilities
pic-workbench --work "$(mktemp -d)/sample" demo
```

已安装时只需重新激活环境。当前交付 Mac 的独立环境为 `../.pic-workbench-r4-7bb48363`。demo 串起真实求值、优化、验证和比较。以下是从外部工程动手的入口。将 `file` 换成自己的工程，保留原件。

```sh
base=$(mktemp -d)
work="$base/alpha"
file=examples/pic_workbench_r4/A.json
pic-workbench --work "$work" project import "$file"
pic-workbench --work "$work" project check
pic-workbench --work "$work" evaluate
pic-workbench --work "$work" candidate save initial
pic-workbench --work "$work" study sweep --count 9
pic-workbench --work "$work" study optimize
pic-workbench --work "$work" verify
pic-workbench --work "$work" candidate save final
pic-workbench --work "$work" candidate compare initial final
pic-workbench --work "$work" project export "$base/design.json"
```

看 `execution` 判断命令是否完成，`requirements.minimum.margin` 为最低透射与门槛的差，`verdict` 才是验证判定。`NOT_MET` 允许操作退出 0。`record` 指向自动日志，完整光谱在 `工作目录/objects/<response>.json`。保留整个工作目录以便继续。`project export` 只导出可迁移设计，在新目录导入会创建新任务与新预算。`task resume` 核对已完成记录和中断预留，不会自动重试。

## 下一次决策

- 运行 `pic-workbench schema` 看实例、可改字段和单位。`catalog list` 与 `catalog show AdanW_MZI2.A0` 查看卡片。`examples/pic_workbench_r4/` 提供 A、B、C、单 MZI、环、缺温度和高要求输入，另附原级联格式。每个工程用不同目录。
- 在 `evaluate` 后用 `pic-workbench --work "$work" budget plan`。首次探针可能收费。若 selected 非空，把 plan 哈希传给 `budget execute`，不能传动作名代替计划。先保留最终验证所需的预算。
- 要跨工程用方法，先在已优化并验证达标的工程执行 `pic-workbench --work "$work" --library "$base/library" memory record tune`。新工程用同一个 library 执行 `memory query`，只有 APPLICABLE 可执行 `memory apply tune`。看新验证再 `memory review tune`。已归档的 portTune 示范最后因反例暂停。
- Python 与 CLI 使用同一工作目录。多个串行调用可共享会话。

```python
from pic_workbench import Workbench, EvaluationSession
session = EvaluationSession()
wb = Workbench("new-task", library="my-methods", session=session)
print(wb.call("project.import", file="examples/pic_workbench_r4/B.json")["execution"])
print(wb.call("evaluate")["requirements"])
print(wb.call("study.sensitivity", metric="mean")["rows"])
```

给 Codex 的入口为 [SKILL.md](../../skills/pic-design-workbench/SKILL.md)。在项目根告诉它“读 skills/pic-design-workbench/SKILL.md，用新目录打开我的 JSON，先报告端口和预算，再按返回结果比较候选并验证，不改目标”。无需启动模型服务。

## 独立复演

激活环境后在发行根目录运行。重算在新目录内，包含真实子进程中断和三次预期拒绝。复演已经作出的操作，不会重新生成决策。

```sh
python -I tools/pic_workbench_r4/replay.py --out "$(mktemp -d)/review"
```

只查已存记录可用 `python -I tools/pic_workbench_r4/live.py --mode check`。完整结果看新目录的 receipt.json，步骤和错误见 stages.json 与各日志。详见[约定](protocol.md)、[验收口径](acceptance.md)、[中文报告](report.md)、[恢复记录](STATUS.md)。所有结果都限定在模型与已查网格内。
