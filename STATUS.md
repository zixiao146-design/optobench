# OptoBench v0.2 阶段状态

| 阶段 | 状态与结果 | 阻塞 | 下一条命令 |
| --- | --- | --- | --- |
| P0 仓库与回归 | 起点 b5aae88c7338d45f1cc257d7b41b72a68c730480，分支 optobench-v0.2。GitHub ID 1208489109，远端 zixiao146-design/optobench，默认分支 main。9 个旧测试用时 1.26 s，旧 smoke 120 会话用时 0.80 s，冻结摘要 177a8d951c274b20c114609f09df9431719409eeb4794f338fe40870d1ba64c3。已发布 full 摘要有 512 题、7,680 会话、60 个汇总格，专家门槛全部通过。 | 无 | `python -m unittest discover -s tests -v` |
| P1 来源 A/B | 已取得 Zenodo 记录 10803802 和 15773181 的归档清单，两者均为 CC BY 4.0。正在校验下载的图包。 | 待核对 MAT 与作者脚本的数据角色 | `python -m benchmarks.microring_v02 download --source both` |

机器为 Apple M4 Max，16 个逻辑 CPU，64 GiB 物理内存，开工可用磁盘 529 GiB，macOS 26.6.2 arm64，Python 3.13.13。v0.2 采用独立入口与依赖，公开产物位于 `benchmarks/microring_v02/results/`，默认本地状态为 `.optobench-v02/`。所有计算先在 CPU 上计时。原始文件和私有分片永远留在 Git 忽略目录。
