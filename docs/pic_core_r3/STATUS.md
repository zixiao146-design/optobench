# PIC Core R3 本地状态

- 10:47–10:49 核实 AGENTS、STATUS 与两代发布说明，git merge-base --is-ancestor、三份 shasum -c 与两个 wheel 均符合。原树干净。新工作树 pic-core-r3。首次日志路径拼接失败，未执行计算，改 basename 保留错误。隔离复演中。两仓缓存 Git 全树重导出 cmp 返回 0，2020/41 项。无新增谱读取。下一条为 python tools/pic_core_r3/collect.py metadata。
- 10:50 两代独立 ZIP 安装，总 110.15 秒，原记录、新 fresh 与新 records 退出 0。R1 24/24、192/192，R2 9/9 测试。首个环境同时传了不存在的 R2 搜索目录，pip 已忽略，两个依赖检查均返回 0。见 history/execution.log。四份 ZIP 目录 206；合并版图 403/404，05 外链 TLS 握手失败（curl 35）。冻结分组，下一条为 python tools/pic_core_r3/collect.py dev。
- 10:55 8132a41 后执行 collect.py dev 与 selection，62 个成员含参考、归档和网络，preflight 耗时 40.33 s，49 个带非零几何的谱含复扫，拟合成功与否均留。真实零样本 48 条预测 SHA-256 60a35f900836f7cffb53a249f347c23bd3a5be09a3caab3b818d67136dd546f5。四拓扑三点预检可执行。下一条为 python tools/pic_core_r3/collect.py holdout。
- 10:56 实测协议提交 21ccafe。collect.py holdout 与 study.py holdout 返回 0，23.41 s。预存 48 条 FSR 预测 cmp 一致，42 主件、6 复扫、5 参考，零缺档。18 件 MZI 与 24 件环 B1 少点后误差 1.302 和 0.527 dB。未实证跨工艺。下一条为 python -m pic_models.r3 demo。
- 10:57 demo.build 首次四拓扑正式数值运行返回 0，4.35 s。独立矩阵 38808 元素，6 个工作点 × 2 步长，6 个模型相位设计。8 个级联规格仅 1 个达标。网络实收 81673562 B，生成 0。下一条为 python -m pic_models.r3 run dev --out results/dev。
- 11:02 开发 1152/1152、选择 768/768，20.69 s。开发端点差已修正，另留 288 条三档预检与 45 个真实开发请求，收到 45 份，第一版 3 次重复标签拒绝。实际 os._exit(73) 在第 3 条后退出，续至 12，三份 SHA 不变，事件恰好 24 条。下一条为 python -m pic_models.r3 run formal，先执行四基线、再执行本机模型。

- 11:03:06 协议 e195dc14957170317d5f26d857d37dc503af02a5。实跑等价命令为 python -m pic_models.r3 run formal，使用 run.run(a,'formal',a/'formal')，11:03:10 至 11:07:43，退出 0。3840 条确定性 38 秒，144 个模型会话，270 次首轮请求，无重试。合计 273.48 秒。开发计入后 315/2000 次。下一条为 python -m pic_models.r3 records。
- 11:05 实测复核首轮近零点失败，IME_die6_424 在 1529.45 nm 复振幅模差 1.38e−12，dB 差 8.011e−8。保留 real/first-review.log。分开核验频偏坐标与坐标给定时的独立场，不动 dB 判据。变异预检第一次漏分支虽失败但报 numpy 广播错误，补显式维数检查。72 项语义反例拒绝。
- 11:07:55 独立 records.review 和 real_review 均退出 0，共 11.65 秒，不导入被测求解器。3984/3984、115 条注册、97 条谱、270 条正式首答均可回读。3170 正确提交、300 正确拒绝、496 物理失败、18 无效（6 个任务及重复），无基础设施失败。下一条为 python -m pic_models.r3 check，再打包禁网验收。无遗留研究进程。
- 11:10–11:15 生成 pic-models 3.0.0 与运行锁。qualify 重新提取 113 个文件，另 2 条仅核元数据。demo 实跑 18 件标定和 2 件独立器件，MZI 与微环未见点 RMSE 分别为 1.28011、0.40461 dB。check 拒绝 72 个反例，导数 32 项。test_r3.py 10/10，分层样例 24/24 与原判一致。WebKit 本地打开并验证换题、测量曲线和证据显示，错误 0。python3.13 -I tools/pic_core_r3/offline.py 返回 0，禁网新环境 records 耗时 18.13 s，11 张表哈希相同，新增推理 0。见 review/。下一条为 python3.13 -I tools/pic_core_r3/release.py。
- 11:19 研究工作结束，开发、选择、正式及重复分母全部封账。中文报告和来源表完成，重验历史包与旧依赖包外层摘要无差异。编写账本时末行空白导致一次导入失败，按最后一条非空记录读取，无计算重跑。历史状态、分组、推理和结论不再更新。G6 原包外的最终验收单独写入同名 .receipt.json，避免将 ZIP 的哈希写回包内造成循环。以收据 exit=0、version.commit、artifacts 和各步状态共同确认。包内步骤见 README。下一条为 python3.13 -I tools/pic_core_r3/recheck.py "$MAIN" "$OUT/rechecked.json"。该步骤不会重发模型请求。可选 EM 未运行，制造版图与绝对相位信息缺失，仅限本版已列证据。
