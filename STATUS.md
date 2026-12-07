# OptoBench v0.2 阶段状态

| 阶段 | 状态与结果 | 阻塞 | 下一条命令 |
| --- | --- | --- | --- |
| P0 仓库与回归 | 起点 b5aae88c7338d45f1cc257d7b41b72a68c730480，分支 optobench-v0.2。GitHub ID 1208489109，远端 zixiao146-design/optobench，默认分支 main。9 个旧测试用时 1.26 s，旧 smoke 120 会话用时 0.80 s，冻结摘要 177a8d951c274b20c114609f09df9431719409eeb4794f338fe40870d1ba64c3。已发布 full 摘要有 512 题、7,680 会话、60 个汇总格，专家门槛全部通过。 | 无 | `python -m unittest discover -s tests -v` |
| P1 来源 A/B | 已取得 Zenodo 记录 10803802 和 15773181 的归档清单，两者均为 CC BY 4.0。正在校验下载的图包。 | 待核对 MAT 与作者脚本的数据角色 | `python -m benchmarks.microring_v02 download --source both` |

机器为 Apple M4 Max，16 个逻辑 CPU，64 GiB 物理内存，开工可用磁盘 529 GiB，macOS 26.6.2 arm64，Python 3.13.13。v0.2 采用独立入口与依赖，公开产物位于 `benchmarks/microring_v02/results/`，默认本地状态为 `.optobench-v02/`。所有计算先在 CPU 上计时。原始文件和私有分片永远留在 Git 忽略目录。

## P1 归档核验

A 的 README/图包和 B 的图包均已核验提供方 MD5 与本地 SHA-256。B 原始 780 nm 归档 1,641,126,959 B 通过六个独立字节段并发流式下载，所有 Content-Range 经核对，拼接后 MD5 一致，SHA-256 为 aedeec535ee72c929225fb5b88c1900a486f3d814173448104d72702da54b937。绝对扫有 100,010,610 个频率和功率点，相对扫有 119,998,319 个共轴频率、相位及功率点。原始文件和解包缓存为只读。独立实验室证据缺口记录在数据卡。

下一条命令为 `.venv-v02/bin/python -m benchmarks.microring_v02 download --source both --raw-b`。

## P2–P4 开发

四个发表幅相示例和 550 个 A 扫频标记可重建。开发预检中 551/554 个窗口符合质量和遮蔽规则；B 原始扫的评分块等冻结后首次开封。48 组模拟计时试跑完成 1,683 个会话用时 0.89 秒，低难可靠参考专家 6/6、严格对称唯一误判 0/24。Ollama 单次公开题面预检成功，用时 8.94 秒（含约 6.10 秒加载）。模拟先跑完整 384 个开发组并做实际中断试验后再冻结。

下一条命令为 `.venv-v02/bin/python -m benchmarks.microring_v02 run --suite development --workers 4`。

## P3–P5 开发验收与续跑

严格对称的测试曾检出双模拟合把不可相干题的分支概率偏到 0.563。已把该条件下的分支边缘化约束为对称，4 个 v0.2 测试重跑通过。24 组 smoke 完成所有专家门槛。384 组完整开发矩阵在 4 个 CPU 工作进程下墙钟 4.90 s，可靠参考专家 48/48，通过率 100%。单模对照误报 0/480，严格对称无依据唯一判定 0/192。

实际中断试验在 96 组计划的首个原子分片后发送 SIGINT，首次退出 -2，状态记录 KeyboardInterrupt。以三个工作进程接续其他七片，与独立单进程完整批次的 3,960 条事件及分数逐条一致。公开第三方开发提交完成一个付费相位动作，正确消歧，场误差 0.08450，满足冻结前确定的预测标准。

B 的候选正式块未开封。下一条命令为 `.venv-v02/bin/python -m benchmarks.microring_v02 freeze`。
