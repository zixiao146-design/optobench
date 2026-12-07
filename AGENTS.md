# OptoBench

OptoBench 是用于评测光学物理推理、器件诊断和实验选择的开放基准。当前任务族是集成光子学微环主动诊断，包含 v0.1 冻结基准和 v0.2 实测与压力测试。

- 观测、动作和答案使用公开 JSONL 协议。参评程序只能从协议获得题目和证据。
- 生成器和独立数值裁判使用分开的物理实现。裁判数据、孪生配对、封存种子和完整审计记录存放在裁判端。
- 在开发集验证协议与基线后冻结发布文件。涉及封存成绩的协议、阈值或基线变更须另起版本。
- 从仓库根目录运行 `python -m unittest discover -s tests -v` 和 `python benchmarks/microring/run.py --suite smoke`。正式本地评测使用 `python benchmarks/microring/run.py --suite full`。

- v0.2 入口为 `python -m benchmarks.microring_v02`，使用独立研究环境。协议、物理裁判和选测配置以 v0.2 冻结清单为准。大体积公开归档、私有裁判和日志使用忽略目录。
