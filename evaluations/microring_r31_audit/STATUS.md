# R3.1 本地阶段记录

所有时间用上海时间，所有结论均为事后。命令中 P 为 evaluations.microring_physical_reasoning_r3，M 为 evaluations.microring_r31_audit，T 为本轮临时目录，S 为只读原档。offline 为禁网 Python 3.13 沙箱。

## 12 月 12 日 23:30 起 · 来源

原树 b320efc 与冻结 2d3fcc6 的 git merge-base --is-ancestor 退出 0。创建 optobench-r31-offline-audit 独立工作树。原树未跟踪 figures.zip 保留。offline -m "$P.independent" --out "$T/independent.json" 和 cmp 均为 0，原清单 94/94 相符。正式目录 33960 个账本文件，5480 个封存和 2000 个开发分片各配摘要。未发现文件级阻塞，尚未作行级归因。下一条命令为 git add -- evaluations/microring_r31_audit 并提交分析口径，随后实现并运行 offline -m "$M" --public-only --out "$T/public"。

## 23:40 · 公开配对

口径提交 7641ed5。offline -m "$M" --public-only --out "$T/public" 退出 0，12 份表。核对 86000 开发、219480 封存数值行及 17800 评分行，分组与排程哈希一致。1200 主组无重漏，480 压力另列。C 对固定背散射独对 208 比 175。开发众数单模加背散射命中 458，C 命中 391。原文“列出”需区分严格二元和包含三选。无阻塞。下一条命令为 offline -m "$M" --state "$S" --out "$T/full"，先以只读分片调试分解。

## 23:42 · B6 全精度分解

在沙箱内用 Archive() 和 decompose(Archive(), out, state) 单独运行退出 0。5480 分片匹配原承诺，30640 个观测计划含复扫、91920 个有限三家族分数、15098 条被排除的支持项。主组 549 项漏报，固定原赢家跨线 456 项，重排救回 357 项，误加 339 项。24 个主组有未收敛标记，未删除。示例的第三家族改变了无惩罚排序。下一条命令为 offline -m "$M" --state "$S" --out "$T/full"，核对正式、开发及预检原文。

## 23:45 至 23:48 · 概率与边界

offline -m "$M" --state "$S" --out "$T/full" 退出 0。正式 10120 任务、11320 首答均验签并复演评分，低思考 63 份截断。开发 139、预检 3，另有中断演练 1 项无首答。新增 J 派生行核对及分层表后，同命令 --out "$T/full2" 退出 0，22 份 CSV。offline -m unittest -v "$M.test_audit" 退出 0，9/9 通过。bash evaluations/microring_r31_audit/verify.sh --public-only 退出 0，约 10 秒，公开 14 份表字节一致。原档无缺件，评分入参只可复演。下一条命令为 bash evaluations/microring_r31_audit/verify.sh。

## 23:48 至 23:54 · 禁网验收和交付

bash evaluations/microring_r31_audit/verify.sh 退出 0，用时 38.19 秒。将代码和全部复算表提交为 fa4aeda。在临时独立检出 git worktree add --detach "$T/check" fa4aeda 后从该根目录重跑同一命令，退出 0，用时 38.06 秒。原 R3 独立收据、22 份 CSV 和全量 verification.json 逐字节一致，9 项测试全部通过，运行前后 git status 干净。分母为 1200 主组、5000 数值组含主组、480 压力组、11320 已存正式回复。没有新模型调用、器件生成或拟合。原档前后哈希匹配。

本地检查 27624 行带组号的导出，全部使用原公开匿名 ID。无原始账本、题面、缓存、密钥和私有索引。首次临时链接检查把 tables/ 目录误当普通文件，修正检查器后 66 个链接全部可达。原工作树仍在 b320efc，用户的未跟踪压缩包未动。报告及一页后续设计仅写在本目录。没有待补的正式档案。原评分入参无独立内存快照，中断演练无回复，服务解码前信息未知。下一条复核命令为 bash evaluations/microring_r31_audit/verify.sh。
