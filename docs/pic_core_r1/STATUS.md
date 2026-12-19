# PIC Core R1 执行记录

## 19:26–19:28　来源和隔离

已读 CODEX_GOAL_PIC_CORE_R1_20261219.txt，SHA-256 为 4b3f7c05151ffb536d5abd9f974b47bd421db6760af6c5fa628d6737ae422c99。原树干净。核对 AGENTS.md、旧协议、数据卡、报告、预注册、运行记录及引擎入口。git merge-base --is-ancestor 返回 0；从最终交付 82dbbf718 建 pic-core-r1 独立 worktree。旧 ZIP 文件摘要匹配。私有主目录切到新空目录。验收计划固定，无模型或私有测试读取。下一条命令为 python3.13 scripts/verify_v11.py，只运行公开模式。
