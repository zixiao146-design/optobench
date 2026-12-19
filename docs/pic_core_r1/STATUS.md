# PIC Core R1 执行记录

## 19:26–19:28　来源和隔离

已读 CODEX_GOAL_PIC_CORE_R1_20261219.txt，SHA-256 为 4b3f7c05151ffb536d5abd9f974b47bd421db6760af6c5fa628d6737ae422c99。原树干净。核对 AGENTS.md、旧协议、数据卡、报告、预注册、运行记录及引擎入口。git merge-base --is-ancestor 返回 0；从最终交付 82dbbf718 建 pic-core-r1 独立 worktree。旧 ZIP 文件摘要匹配。私有主目录切到新空目录。验收计划固定，无模型或私有测试读取。下一条命令为 python3.13 scripts/verify_v11.py，只运行公开模式。

## 19:30–19:34　环境、G0 与原型

G0 首检通过。Git 树 719 份旧受管文件未变。原始 ZIP 解压后 140/140 与清单相符。两处 python scripts/verify_v11.py 退出 0，旧版相关 8 个测试通过。旧核验器打印的生成次数属于既有统计，本轮无新增。

官方文档、PyPI 元数据及本机 wheel 标签核验后，选用 CPython 3.13.13、JAX 与 jaxlib 0.8.2、SAX 0.18.2。39 个运行依赖均解析为二进制或纯 Python wheel，未禁用依赖解析。新环境 pip check 返回 0。SAX 首次组件连接和非对称字典索引探针成功。禁网安装原型并在源码外运行 python -I -m pic_core demo 成功。将版本身份与 JSON 数组显式化并重建独立 wheel。兼容入口使用冻结 act 的 backend 参数，裁判留在验收进程。下一条命令为 python integrations/pic_core_v11/verify_public.py --suite demo --out artifacts/pic_core_r1/demo。
