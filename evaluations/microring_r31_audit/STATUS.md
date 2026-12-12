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
