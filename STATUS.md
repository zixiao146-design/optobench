# OptoBench v1.1 求解器使用评测

## 2026-12-19 17:58 上海时间 · 起点

17:57:37 开始。独立工作树及分支 optobench-v1.1-solver-use，原树干净，基线 6dcc4f63eccf18d8ef767ff7bf5d7cb17dd03a8e，历史冻结 6be8e21fce146ad41930dd87558db1ff87a23ac6 为其祖先。原始账本齐全，基线干净检出 sandbox-exec 禁网只读运行 python -B scripts/verify_v1.py --full 返回 0，v1.0 的 3840 行和全部 9 个产物一致。三模型本机摘要均匹配，无新增下载。六格 12 型，24 展示、192 开发、384 测试题面，诊断均配对。计划 1152 工具会话和 144 直接会话，0/8000 次生成。无阻塞。下一条命令为 python -m benchmarks.v11.history。

## 18:01 · 旧卷与新协议

python -m benchmarks.v11.history 返回 0。v1.0 的元数据可识别开发诊断证据层 64/64，加入候选但不读测量值，可命中等价层 24/24 个完整集合。0a30151f939304985c7c 对照更换合法读数后由 [1,1,0] 变为 [0,0,1]。本版六格蓝图、协议和 8 道预定展示题已落盘，独立母组与题面分别计数。请求 0/8000，账本为空。下一条命令为 python -m optobench.v11 list。

## 18:13 · 开发、恢复与预注册

python -m benchmarks.v11.study development 成功。展示 24/20、开发 192/160（题面/母组），B0 开发 81/192，B1 与 G 均 192/192。元数据不读读数时证据层 32/64、集合 14/64，加入候选后分别 32/64、32/64。独立客户端交互、提交、重算均 24/24。首次 export 参数传递错误已在冻结前修复并重跑成功。python -m benchmarks.v11.recovery 在临时模拟传输中让子进程以 73 真实退出，续跑共 3 次发送，未知 1，无重复，程序返回 0。

统一开发预检 24 道，每个模型均覆盖两赛道，首轮共 265 次生成，保留原档。统一改正预测指令、保持操作字段先发，原 8 道开发预测题复核消耗 90 次。Qwen、Gemma、Llama 工具预测各 8/8、8/8、5/8。未分别改变任一模型设置。总计 355/600，无正式请求。估计各模型两赛道合计 1084、664、474 秒，约 37 分钟，规划 26 至 56 分钟。无阻塞。下一条命令为 python -m benchmarks.v11.study freeze。

## 18:13 · 首次模型测试前锁定

freeze 和 check 均退出 0。384 道测试题、320 个母组，64 个诊断配对，64 个唯一、24 个等价、40 个有限精度多解。设计见证和 B1 全题构卷检查通过。工具 1152、直接 144 个会话，预计 37 分钟，尚未发出正式生成。下一条命令为 python -m benchmarks.v11.study collect。

- 2026-12-19 18:17:50 qwen/tools 已完成 109/384，累计 109/1296（8.4%），正式已预占 272 次，累计 627/8000。最近回复落盘 2026-12-19 18:17:49，近期 25.2 题/分。估计余 30.5 分，后续 qwen/direct、gemma/tools、gemma/direct、llama/tools、llama/direct。阻塞 无。下一条命令为 python -m benchmarks.v11.review。

- 2026-12-19 18:22:10 qwen/tools 已完成 213/384，累计 213/1296（16.4%），正式已预占 534 次，累计 889/8000。最近回复落盘 2026-12-19 18:22:09，近期 24.0 题/分。估计余 26.7 分，后续 qwen/direct、gemma/tools、gemma/direct、llama/tools、llama/direct。阻塞 无。下一条命令为 python -m benchmarks.v11.review。

## 18:24 · 工程预验收（采集进行中）

旧版与本版分别跑完展示题，旧版数值流程 12/12，本版 B1 24/24。安装 wheel 后运行 python -m unittest discover -s tests -v 共 25 项、python benchmarks/microring/run.py --suite smoke、客户端交互、单独评分与验证均退出 0。WebKit 展开 24 题、120 个题面与轨迹区块。读取 60 项冻结摘要与 38 项历史源码、开发输入和说明文件一致。只读回放 B1 正式全 384 题通过。缺少私有档案的负测试按预期退出 2，列出必需材料。采集进程持有互斥锁时另一控制命令被拒绝，改用只读函数检查，无重复生成。采集完成后下一条命令为 python -m optobench.v11 run --suite dev --device mzi --task predict --limit 1 --participant llama3.2:3b --track tools --out results/v11-model。

- 2026-12-19 18:26:30 qwen/tools 已完成 320/384，累计 320/1296（24.7%），正式已预占 800 次，累计 1155/8000。最近回复落盘 2026-12-19 18:26:29，近期 24.7 题/分。估计余 22.2 分，后续 qwen/direct、gemma/tools、gemma/direct、llama/tools、llama/direct。阻塞 无。下一条命令为 python -m benchmarks.v11.review。

- 2026-12-19 18:28:53 qwen/tools 已完成 384/384，累计 384/1296（29.6%），正式已预占 953 次，累计 1308/8000。最近回复落盘 2026-12-19 18:28:53，近期 26.8 题/分。估计余 19.6 分，后续 qwen/direct、gemma/tools、gemma/direct、llama/tools、llama/direct。阻塞 无。下一条命令为 python -m benchmarks.v11.review。

- 2026-12-19 18:29:36 qwen/direct 已完成 48/48，累计 432/1296（33.3%），正式已预占 1001 次，累计 1356/8000。最近回复落盘 2026-12-19 18:29:36，近期 67.8 题/分。估计余 19.0 分，后续 gemma/tools、gemma/direct、llama/tools、llama/direct。阻塞 无。下一条命令为 python -m benchmarks.v11.review。

- 2026-12-19 18:30:50 gemma/tools 已完成 43/384，累计 475/1296（36.7%），正式已预占 1131 次，累计 1486/8000。最近回复落盘 2026-12-19 18:30:49，近期 34.8 题/分。估计余 18.2 分，后续 gemma/direct、llama/tools、llama/direct。阻塞 无。下一条命令为 python -m benchmarks.v11.review。

- 2026-12-19 18:35:10 gemma/tools 已完成 193/384，累计 625/1296（48.2%），正式已预占 1612 次，累计 1967/8000。最近回复落盘 2026-12-19 18:35:09，近期 34.6 题/分。估计余 13.9 分，后续 gemma/direct、llama/tools、llama/direct。阻塞 无。下一条命令为 python -m benchmarks.v11.review。

- 2026-12-19 18:39:30 gemma/tools 已完成 350/384，累计 782/1296（60.3%），正式已预占 2108 次，累计 2464/8000。最近回复落盘 2026-12-19 18:39:30，近期 36.2 题/分。估计余 9.3 分，后续 gemma/direct、llama/tools、llama/direct。阻塞 无。下一条命令为 python -m benchmarks.v11.review。

- 2026-12-19 18:40:24 gemma/tools 已完成 384/384，累计 816/1296（63.0%），正式已预占 2211 次，累计 2566/8000。最近回复落盘 2026-12-19 18:40:24，近期 37.6 题/分。估计余 8.4 分，后续 gemma/direct、llama/tools、llama/direct。阻塞 无。下一条命令为 python -m benchmarks.v11.review。

- 2026-12-19 18:40:57 gemma/direct 已完成 48/48，累计 864/1296（66.7%），正式已预占 2259 次，累计 2614/8000。最近回复落盘 2026-12-19 18:40:57，近期 86.4 题/分。估计余 7.9 分，后续 llama/tools、llama/direct。阻塞 无。下一条命令为 python -m benchmarks.v11.review。

- 2026-12-19 18:43:50 llama/tools 已完成 143/384，累计 1007/1296（77.7%），正式已预占 2856 次，累计 3211/8000。最近回复落盘 2026-12-19 18:43:50，近期 49.8 题/分。估计余 5.1 分，后续 llama/direct。阻塞 无。下一条命令为 python -m benchmarks.v11.review。

- 2026-12-19 18:48:10 llama/tools 已完成 365/384，累计 1229/1296（94.8%），正式已预占 3790 次，累计 4145/8000。最近回复落盘 2026-12-19 18:48:10，近期 51.2 题/分。估计余 0.7 分，后续 llama/direct。阻塞 无。下一条命令为 python -m benchmarks.v11.review。

- 2026-12-19 18:48:31 llama/tools 已完成 384/384，累计 1248/1296（96.3%），正式已预占 3861 次，累计 4216/8000。最近回复落盘 2026-12-19 18:48:31，近期 54.5 题/分。估计余 0.3 分，后续 llama/direct。阻塞 无。下一条命令为 python -m benchmarks.v11.review。

- 2026-12-19 18:48:50 llama/direct 已完成 48/48，累计 1296/1296（100.0%），正式已预占 3909 次，累计 4264/8000。最近回复落盘 2026-12-19 18:48:50，近期 148.6 题/分。估计余 0.0 分，后续 独立复评。阻塞 无。下一条命令为 python -m benchmarks.v11.review。

## 18:49 · 正式全量、抽查与只读归档

python -m benchmarks.v11.study collect 退出 0。正式发送 3909 次均有回复，1296 个模型会话，另有 1152 个无模型会话，第一条请求至最后回复 2119.34 秒。开发 MZI 单题抽查及 verify 均退出 0，Llama 3.2 共生成 4 次，合法但物理失分 0/1，保留。全程 355+3909+4=4268 次。python -m benchmarks.v11.study check 和 python -m benchmarks.v11.review.archive 均退出 0。只读快照含 7555 份文件和清单。下一条命令为 python -m benchmarks.v11.review --publish --private-report .optobench-private/v11/private-report（已执行一次，不覆盖）。

## 18:51 · 公开与私有复评

首次发布退出 0。首次公开核验报 CSV disagrees with JSON blind 并退出 2，定位为 JSON 键排序与 CSV 表头顺序不同。仅更正公开核验器，按表头次序核对全量字段和值，增加重复列、错值、多行少行和归档链接回归。原表、首答、配置与冻结口径不变。python scripts/verify_v11.py、python scripts/verify_v11.py --full 及 python -m benchmarks.v11.review 已通过。2448 行逐题分数摘要一致，15 个正式文件逐字节一致。事后附表由 python -m benchmarks.v11.review.traces 重建。384 个封存题号及随机键全部未出现在本版公开数据内，快照无写位。B1 384、Qwen 373、Gemma 245、B0 164、Llama 157，共同分母 384。下一条命令为 python -m unittest discover -s tests -v，在独立禁网检出运行。

## 18:54 · 独立检出与中文交付

12b953a 干净独立检出，Apple M4 Max、64 GiB、macOS 26.6.2、Python 3.13.13。sandbox-exec 禁网，构建借用本机缓存 setuptools 82.0.1，python -m pip install . 成功。27 项单元测试、v0.1 smoke 专家门槛、v1.0 数值 12/12、v1.1 B1 展示 24/24、第三方 interact 和导出信封 submit 各 24/24，均退出 0。缺原档的 --full 预期退出 2。另设 OPTOBENCH_V11_HOME 指向只读快照，系统禁写检出和原树，python -B -m benchmarks.v11.review --private-report 指定新输出目录，python -B scripts/verify_v11.py --full 再次退出 0。私有目录 diff -rq 返回 0，含表头的 scores.csv 共 2449 行。收据和 15 份公开产物一致。

开发与复查合计 355 次，正式 3909 次，抽查 4 次，全部 Ollama 等待合计 2288.68 秒。中文研究报告见 docs/v1.1/report.md。无阻塞。下一条命令为 `python3.13 scripts/package_v11.py "$T/wheels/optobench-1.1.0-py3-none-any.whl" "$T"`（T 为本机独立构建的临时目录）。

## 18:54 · 离线发行预验收

候选提交 4741a22 的 ZIP 退出 0。校验表通过 140/140。干净解压目录在系统禁网下使用 python -m pip install --no-index optobench-1.1.0-py3-none-any.whl 安装成功。27 项单测、历史 smoke、旧版与本版展示、独立客户端交互和信封提交、公开复算均返回 0。缺档完整复评返回 2。WebKit 实开首页与正式 HTML，均有 9 行成绩、24 道公开题、展开后 120 个区块，无远端依赖。修正本页打包命令在网页中的代码排版。执行到此约 57 分钟，无任务阻塞。

冻结提交 561c2056873157456b76f397e7494386c447ce0d。最终提交由 ZIP 根目录首页标明，包外同名校验文件记录最终哈希。私有快照和完整裁判报告只留本机。交付后从解压目录复核的下一条命令为 python scripts/verify_v11.py。裁判机原仓库用 python scripts/verify_v11.py --full。

<!-- V11-NEXT -->

---

# OptoBench v1.0 本地记录

## 2026-12-19 16:37 上海时间 · 起点

从 4739e27ff1bee25dfc76d8c209a2971280a3fdc5 新建独立分支和工作树 optobench-v1.0。基线干净，MIT 署名和研究档案保留。见[一页总纲](docs/v1/overview.md)。原阶段记录在本页下方。

M4 Max 64 GB，macOS 26.6.2，空间 477 GiB，Ollama 0.40.21，已有 Qwen 2590105c1e3f 与 R3 匹配。初始 ollama list、ps、tags、show 已核验。模型生成 0/8000，正式 0/2304 会话。计划下载 Gemma 3 4B、Llama 3.2 3B，各族顺序运行。现有微环公式和独立展开式可复用。缺统一协议、两套设计验证、MZI、首答复算和报告。下一条命令为 ollama pull gemma3:4b。

## 16:41 · 物理和开发对照

用 Python 3.13.13 调用 bank.load、methods.baseline 和 judge.grade。192 个开发组的解析参考六格各 32/32，简单预测微环和 MZI 各 0/32，最近单选 12/32、8/32，四方案菜单 14/32、9/32。三种诊断证据层均出现。生成预算仍为 0/8000，模型下载中。下一条命令为 python -m optobench run --suite demo --participant numerical --out .optobench-runs/demo。

## 16:47 · 接口、开发请求和安装

本机 .venv/bin/python -m pip install . 退出 0。首版合同 f7c1b35，Qwen 12 个直接和 12 个工具开发会话共 28 请求，其中工具参数非法 6/12。保存初答。冻结前统一使用区分操作的格式和明确空参数说明，另一组开发预检 24/24 合法，38 次生成。累计 66/8000。默认数值 demo 12/12，第三方 MZI 客户端 2/2，独立 score、verify 通过。初次只用源路径，老版清空环境的子进程无法导包。改用已安装解释器后 python -m unittest discover -s tests -v 16/16 及 python benchmarks/microring/run.py --suite smoke 退出 0。中断与 OpenAI-compatible 测试用注入的模拟传输，未调用付费服务。下一条命令为 python -m benchmarks.v1.models gemma。

## 16:52 · 冻结前技术检查

Gemma 3 4B 已下载约 3.35 GB，正式候选配置在独立开发题完成 24 会话、36 请求。直接 12/12 合法，工具 8/12 合法，4 个 check 参数越界均保留。累计 102/8000。R3 independent 与历史收据逐字节一致。六格预注册、科学协议、排程、仪器与成本核查逻辑已落实在 v1 入口和研究脚本。Llama 3.2 3B 下载中，未接触正式结果。下一条命令为 python -m benchmarks.v1.models llama。

## 16:54 · 正式首答前冻结

Llama 3.2 3B 完成开发 24 会话、39 次请求，直接 11/12、工具 9/12 合法。两个新增标签共 5369665592 字节，约 5.00 GiB。三份不同权重、三种家族的请求上下文均为 4096。含初轮在内已用 141 次开发生成，另有元数据、加载和健康检查，正式尚未发送。python -m benchmarks.v1.study freeze 与 check 退出 0。演示 12、开发 192、封存 384 组，无跨组重复。正式计划两种数值参照各 768 会话，模型 2304 会话，最坏累计 7053/8000 请求。

按开发计时估计 Qwen 直接 498 秒、工具 669 秒，Gemma 213 和 351 秒，Llama 135 和 299 秒，共约 36 分钟。下一条命令为 python -m benchmarks.v1.study collect，随后 python -m benchmarks.v1.study review。

- 2026-12-19 16:59:34　qwen/direct 完成 384/384，全矩阵 384/2304（16.7%）。正式生成 384，含开发 525/8000。近期 69.0 会话/分，估计余 27.8 分钟。后续 qwen/tools、gemma/direct、gemma/tools、llama/direct、llama/tools。下一条命令为 python -m benchmarks.v1.study review。

## 17:01 · 安装与公开参评验收

冻结提交 6be8e21fce146ad41930dd87558db1ff87a23ac6 的独立干净检出已在新虚拟环境安装。清除源路径与私有档案环境变量，按 README 执行 list、run、score、report、verify。演示 12/12、微环开发单题 1/1、MZI 设计开发分片 simple 4/8；标准库外部程序经 export、submit 与 score 得 2/2。16 项测试通过，v0.1 smoke 退出 0。公开复核脚本先行核对 40 项冻结文件和 204 道公开题。全矩阵最近记录为 424/2304 会话、474 次正式生成，含开发 615/8000。暂无阻塞。下一条命令为 python -m benchmarks.v1.study review，等待正式收集完成。

## 17:04 · 公共边界与兼容性

在干净检出用 Python 3.11.15 重装，16 个原有测试、demo 和 verify 均返回 0。与 3.13.13 的演示题面、分数、收据逐字节一致。WebKit 已打开离线演示页，读出 6 行、6 个可展开案例、18 段题面或回答或分数，无外部资源。另以本机 loopback 模拟兼容协议的两次 HTTP 响应，验证了一题工具回传、提交和停止服务后的评分，不计为模型推理。当次临时目录已移除。新增 3 个边界测试覆盖 204 道公开题的消息、各类有限精度诊断与外部提交变造，全套 19/19 通过。冻结代码不变。

最近进度为 524/2304 会话，706 次正式请求，含开发 847/8000。等待其余模型和赛道。下一条命令为 python -m benchmarks.v1.study review。

- 2026-12-19 17:09:36　qwen/tools 完成 321/384，全矩阵 705/2304（30.6%）。正式生成 1106，含开发 1247/8000。近期 32.0 会话/分，估计余 18.6 分钟。后续 gemma/direct、gemma/tools、llama/direct、llama/tools。下一条命令为 python -m benchmarks.v1.study review。

- 2026-12-19 17:11:51　qwen/tools 完成 384/384，全矩阵 768/2304（33.3%）。正式生成 1247，含开发 1388/8000。近期 28.0 会话/分，估计余 16.6 分钟。后续 gemma/direct、gemma/tools、llama/direct、llama/tools。下一条命令为 python -m benchmarks.v1.study review。

- 2026-12-19 17:15:33　gemma/direct 完成 384/384，全矩阵 1152/2304（50.0%）。正式生成 1631，含开发 1772/8000。近期 104.0 会话/分，估计余 13.1 分钟。后续 gemma/tools、llama/direct、llama/tools。下一条命令为 python -m benchmarks.v1.study review。

- 2026-12-19 17:22:19　gemma/tools 完成 384/384，全矩阵 1536/2304（66.7%）。正式生成 2408，含开发 2549/8000。近期 56.8 会话/分，估计余 7.2 分钟。后续 llama/direct、llama/tools。下一条命令为 python -m benchmarks.v1.study review。

- 2026-12-19 17:24:18　llama/direct 完成 384/384，全矩阵 1920/2304（83.3%）。正式生成 2792，含开发 2933/8000。近期 192.8 会话/分，估计余 5.0 分钟。后续 llama/tools。下一条命令为 python -m benchmarks.v1.study review。

- 2026-12-19 17:28:04　llama/tools 完成 384/384，全矩阵 2304/2304（100.0%）。正式生成 3725，含开发 3866/8000。近期 102.1 会话/分，估计余 0.0 分钟。后续 独立复评。下一条命令为 python -m benchmarks.v1.study review。

## 17:29 · 全矩阵与独立复评

收集进程退出 0。正式生成从 16:54:01 到 17:28:04，三模型 2304/2304 个会话，3725 个意图文件与 3725 个响应文件逐条对应，另有 24 项正式元数据检查。两数值参照 1536 个会话。python -m benchmarks.v1.study review 返回 0，重算 3840 行。冻结点独立检出用安装包、禁网及只读 sandbox-exec 配置复评，同一 384 个参数组，diff -rq 对 9 份产物返回 0。逐题摘要 429186ee26e7545ecb3e4f8bdde129c94edda6fb2bcbe7e1bad524cd4edc10a3。WebKit 读取正式 HTML 的 60 行、60 根比例条和 6 个详情项，无外部资源。

正式加开发 3866 次，随后按 README 用 llama3.2:3b 在独立公开 MZI 题检查 CLI，新生成 2 次、合法工具 1 次、1/1 通过，账本保存在本地 postflight。总计 3868/8000。没有补发正式题，没有重排或删题。公开复算在 3.11 和 3.13 通过，python scripts/verify_v1.py --full 在 3.13 的禁网只读环境返回 0。下一条命令为 python -m unittest discover -s tests -v，随后验收交付检出和离线压缩包。

## 17:32 · 交付检出与压缩包

结果提交 71b33a1。另一个独立检出重新安装 1.0.0，19/19 测试通过，无私有档案时 v1-test 正确拒绝运行且未创建替代记录。只读完整复评通过。中文结论和同题对照见[报告](docs/v1/report.md)。冻结点之后题面、配置、求解、适配器、契约及裁判均无改动。对照旧树检查历史微环代码、数据、评测与 MIT 授权无改动。

本地交付包按 Git 白名单提取本版源码和文档，附纯 Python wheel、离线首页及校验表，阶段记录仅收录本轮。解压验收在 macOS 禁网环境运行 python -m pip install --no-index optobench-1.0.0-py3-none-any.whl，12/12 演示、2/2 第三方提交、19/19 测试和公开核验均通过。WebKit 打开两赛道概览、配对表和六格明细，74 份文件校验通过。正式 2304/2304 会话，生成预算 3868/8000。无未完成的正式区块。保留原工作树与本机私有账本。下一条复核命令为 python scripts/verify_v1.py --full，只有公开包时省略 --full。

<!-- V1-NEXT -->

---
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

## P5 正式封存与原始实测

冻结提交 f090016，公开摘要 f705c7e4ec3bba6ce964649ac451a05c2e40e3ea5bba0e9e4f04c953d3c452b7。封存阶段启动后生成独立密封种子，768 组的映射承诺 9cb9f715628c8e0fcac9226d423baea3446bd8a199917a1460709a4f86b05e1d。64 片全部完成，26,928 会话，固定专家高信噪比 96/96、严格对称无依据唯一判定 0/384。正式实测完成 1,628 个纳入窗口、36,552 会话，591 窗口可评相位。图包与 B 两条原始扫均通过输入校验。绝对复场和独立芯片身份缺测是实测证据边界。

实际输出在 `benchmarks/microring_v02/results/sealed/` 和 `benchmarks/microring_v02/results/measured/`。下一条命令为 `python -m benchmarks.microring_v02 verify --suite sealed --workers 4`。

## P6 独立验证和交付

干净检出安装独立 v0.2 虚拟环境后，4 项测试和 26,928 条封存独立复评通过。独立检出用只读归档另跑全量实测得到 36,552 条相同评分，评分、纳入、镜像分支及数据清单逐字节一致，耗时 42.68 s。仅标准库的公开选测提交和零成本的初始模式分别重放，格式验收均通过；选测提交费用 2 并通过预测，初始模式保留双解。四类图导出三种格式，最小字号 6 pt，最终 PDF 对齐且无文字碰撞。

本机 Ollama 首轮 18/24。六个 HTTP 400 在开发题复现为上下文超过 4,096 token；首轮分数保留。补充版本从提交 65ac1c6 的独立分配配置生成新种子，8,192 token 的复测 24/24。该批联合通过率中，固定观测模型 2/6、主动模型 1/6，同组 EIG 6/6。模型评分与数值主矩阵分开发布。

完整实测和模拟科学结论见 [研究报告](docs/v0.2/report.md)。本地分支交付，CI 仍运行 v0.1 轻量回归。下一条核验命令为 `python -m benchmarks.microring_v02 score --submission benchmarks/microring_v02/results/third_party.jsonl --published-demo`。

# v0.3 阶段记录

## M0 起点与勘误

起点为本地 optobench-v0.2 的 752efda7fbfa96b96d014420f103f67e2bdf45da。新分支 optobench-v0.3，原工作树只有用户的未跟踪 README 副本。v0.1 的 unittest 9 项和 smoke 120 会话退出 0（1.18、0.79 s），冻结摘要 177a8d951c274b20c114609f09df9431719409eeb4794f338fe40870d1ba64c3。v0.2 的 unittest 4 项和 smoke 24 组退出 0（0.67、1.29 s），冻结摘要 f705c7e4ec3bba6ce964649ac451a05c2e40e3ea5bba0e9e4f04c953d3c452b7。运行命令为 README 的两个旧 smoke、两个版本的 unittest discover 和 frozen_spec。原封存档 26,928 条、768 组，复算 376 项配对区间，12 条原始轨迹在 benchmarks/microring_v03/results/history。预算 2 的 fixed、eig、menu 依次为 623、621、50，分母均为 656。原作者将 A60 解释为有模式分裂的欠耦合。历史结果原样保留。阻塞为无。下一条命令为 python -m benchmarks.microring_v03 smoke。

## M1 固定顺序与选测归因

开发预检 44 个新组用时 0.31 s，含 88 个 17/65 节点积分核对，最优顺序改变 0 次，最大效用差 0.000417 bit。运行 python -m benchmarks.microring_v03 pilot、development --workers 8、smoke，退出 0。开发 704 组、验证 352 组，按预算枚举 1、3、7、15、29 种固定序列及两种停测处理。完整开发矩阵 72,960 会话。开发错误为标量纯功率似然舍入使等权概率偏移约 2.5e-13；显式对称化后四项新测试通过。选优表和前沿见 benchmarks/microring_v03/results/design。阻塞为无。下一条命令为 python -m benchmarks.microring_v03 resume-test。

## M2 参考仪器与实测证据

独立实、虚场计算、临界零场掩膜、匹配偏置、顺序交换和高噪声包裹似然检验通过。A/B 的两份图包及 A60 原始脚本映射已复核。四条发表例的开发翼部预检仅使用付费散点，实际偏置范围见 docs/v0.3/data-card.md。实测阻塞为独立光学参考端口和跨扫时序缺测。下一条命令为 python -m benchmarks.microring_v03 measured（提交冻结后运行）。

## M3 终端校准、外部协议与冻结前检查

528 个独立组完成概率校准，最低可解覆盖 0.88784，选中温度 2、阈值 0.999。四项新单测退出 0。两个外部标准库 JSONL 客户端会话和独立 score 均退出 0，付费例 2 单位且联合通过，严格对称例 0 单位、p=0.5。示例位于 benchmarks/microring_v03/results/demo。真实中断测试 SIGTERM 后退出 −15，首片保留，接续 5 片，与全新 6 片逐字节一致。Ollama 本机清单存在冻结 digest。矩阵、阈值、分层、确认性检验和失败处理见预注册。阻塞为无。下一条命令为 python -m benchmarks.microring_v03 freeze。

## M4 冻结与开封

预注册和实现提交 ccd84c21413a3f5cdefeb124a192125ae1f0ef25，随后提交冻结 f2a9721628dd92bcef7eec8cd62526520cac0f1f。正式组映射承诺 810621f6737ae905c590455485285356e99261081a801d16ff1a2343b6ed70a1，模型独立组承诺 ebcfdd11502568d5e0cf6759fe3897822b0c1f93c319eafc8a7ff952f915ebbc。读取封存结果前已提交全部 30 项来源校验、冻结表与承诺。开发最终矩阵退出 0，19.96 s。smoke 为 44 组、4,650 会话、1.88 s。

运行 python -m benchmarks.microring_v03 sealed --workers 8，退出 0，33.75 s，176 片，1,408 组、2,032 个器件、121,920 个策略会话及 24,000 个 S3 机制重放。强信号专家联合 96/96，严格对称 0/480，S1 模型误报 0/1,200。运行 measured，退出 0，70.14 s，55 片，1,730 窗筛入 1,628，591 窗有可评分相位，共 6,255 次实测回放。完整成绩在 benchmarks/microring_v03/results/{sealed,measured}。预算 4 主要省测判据通过，预算 2 误差优越性未达到。现有实测缺少可独立验证的光学参考端口。下一条命令为 python -m benchmarks.microring_v03 verify --workers 8。

## M4 独立复评与本地交付

本机模型三路独立 21 组完成，63 个会话全部合法，命令 external 退出 0，321.72 s。三路可解题联合通过分别为数值＋数值 14/15、模型＋数值 12/15、数值＋模型 4/15。开发与报告的主要结论均保留完整固定对照。

从干净检出 9bb23d2e218b491893233f5b627117a92f236dd7 的同一冻结代码安装全新 Python 3.13 环境，使用只读绑定、分片、解包原档。独立重新生成新模拟与实测，退出 0，用时 46.10、76.56 s，逐文件 diff 均退出 0。verify --workers 8 用时 69.68 s，退出 0；封存 14、实测 3、外部 2 个文件一致。v0.1 replay-run --suite full 7,680 条、v0.2 verify --suite sealed --workers 6 的 26,928 条旧轨迹也退出 0。付费、主动停测和一次随机封存配题的第三方进程与独立 score 均退出 0。完整数字与复跑命令见 docs/v0.3/report.md 和 benchmarks/microring_v03/results/verification.json。退出 −15 是刻意注入的中断。无待处理工程阻塞。科学限制为真实空端口、独立芯片、弱分裂及固定覆盖下的排序收益。交付仅在本地 optobench-v0.3，保留原分支及用户未跟踪文件。

下一条独立核验命令为 python -m benchmarks.microring_v03 verify --workers 8。首轮本地交付止于微环。

# 冻结 v0.3 后的本地 Qwen 参评

## E0 起点与公开分母

起点及原本地分支为 optobench-v0.3 / 44bb9e5f97ab38882d2bba390046cdb5e66ea2b9，新分支 optobench-v03-model-eval。用户未跟踪 README 副本独立保留。v0.3 两套本地绑定与冻结摘要已校验，Ollama 0.40.21 回读到 2590105c1e3ff8b0af8a47323af2ad954b1d4d547ff93b56ec765f9967d397cd。新增研究位于 evaluations/microring_qwen，私有请求日志位于 .optobench-model-eval。旧数据及结果仅读。三代 unittest discover 依次通过 9、4、4 项；旧 smoke 分别为 120 次会话、24 组、44 组（4,650 次会话，1.96 s），退出码均为 0。使用 OPTOBENCH_V03_RUNS 和 OPTOBENCH_V03_RESULTS 将本次 smoke 重定向到新的本地目录。原 score --fixture paid/stop 均退出 0，用时各 0.002 s。停测例合法、联合通过字段为 false、p_under 0.5、费用 0，联合率分母排除该题。下一条命令为 python -m evaluations.microring_qwen history。

## E1 已知 21 组历史诊断

重放全部历史三路会话，合法 63/63，可解 15，数值终端 14/15、模型选测 12/15、模型终端 4/15。数值和模型终端共享逐题读数，四格为 4、10、0、1。10 个数值独过组中有 5 个模型错判、5 个有证据仍弃答。表中字段可重叠。21/21 个原终端完整请求从原公开题面和拟合器重新构建后匹配历史请求 SHA-256。结果在 evaluations/microring_qwen/results/history。阻塞为无。下一条命令为 python -m evaluations.microring_qwen pilot。

## E2 开发、样本精度和正式开封条件

在本地执行 `python -m evaluations.microring_qwen pilot`、`promptcheck` 和 `design` 对应的 execute/choose 入口。21 个开发参数组、11 个独立提示检查组，以及 1,008 个纯数值设计组均完成，退出 0。75 次真实模型调用的墙钟均值 5.402 秒、P90 7.500 秒，总请求用时 405.16 秒。开发可解 14 组中，C/B 结果不一致 8/14。按两小时推理预算选定 378 个正式组，预计自然可解 299.5、有效 291.2，配对差 95% 区间预计半宽 9.44 个百分点。逐层配额和精度公式见 evaluations/microring_qwen/results/design。开发过程中对首个运行发 SIGINT，进程完成第 6 组后退出 130；恢复至 21/21，原有 30 个请求、响应和分片文件的 SHA-256 均一致。第一次比对快照时漏写 pilot 相对目录，命令退出 1，补全路径后比对退出 0。此次属于收据路径问题，模型调用顺序与数据完整。

`python -m unittest discover -s evaluations/microring_qwen/tests -v` 4 项通过。已验证原请求、换序恒等、单点独立漂移、双解分母、失败留在分母和配对分组。用开发分数在临时目录走通出表及绘图，此次工程检查结果不进入研究数据。正式实验以每层 2/3/4 等分、每组一器件的设计运行。现有阻塞为资源下预估半宽超过 8 个百分点，按预注册保留实际区间。下一条命令为 `python -m evaluations.microring_qwen freeze`，提交冻结清单后执行 `python -m evaluations.microring_qwen blind`。

## E3 已冻结并启动本机正式推理

预注册提交 e0f1622ee05f468b7757fdd998944df6ce1fab04，绑定冻结提交 b48642e079d1b0a671497c31bd7f8b95194ebc67。freeze 退出 0，用时约 0.5 秒。正式绑定摘要 c46b85bcab5f6a284b6a67cfcbe83b9892f99ba1782a025d26e895724ca652bb，对 4,144 个既有和开发生成键完成排重。378 个正式组的组号、预算、顺序及次要子集均在首次请求前锁定。

从仓库根目录以 `OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .venv-v02/bin/python -u -m evaluations.microring_qwen blind > .optobench-model-eval/blind.log 2>&1` 开始推理，进度按组提交。只查看计数直至完成全部组，推理过程中不改样本或提示。独立工作树 /private/tmp/optobench-qwen-verify.8XM8mQ/repo 在 b48642e 干净检出并新建 Python 3.13 环境，安装及原三代测试、研究回归、两份公开例重放均退出 0。下游公开复演工具另用 11 个提示核查组完成实测。裁判独立复评的下一条命令为 `python -m evaluations.microring_qwen verify --receipt /tmp/optobench-qwen-rescore.json`，输入需为完整正式分片。

## E4 正式 A–D、扰动和选测

本机实际运行 `python -m evaluations.microring_qwen blind`，2026-12-09 15:46:38 至 17:38:36（上海时间），退出 0，墙钟 6,717.27 秒。378 个独立参数组全部落盘，预算 2/3/4 各 126 组，开局可解 298，实际证据充分 292。1,659 个会话全部合法，1,300 个本地模型请求均有原始响应。A/B/C/D 的自然联合通过数为 267、126、262、178，分母均为 298。C−B 加权差 +45.80 个百分点，95% 区间 [40.10, 51.43]；C−D 为 +28.47 [24.01, 33.55]。C 的无依据唯一归因 32/86，36/36 个可检分裂漏报。换序 B/C/D 判定分别改变 8/21、4/21、4/21，同序复问对应为 0/21。正式轨迹、公开输入、风险–覆盖图与表位于 evaluations/microring_qwen/results/blind，原包位于 .optobench-model-eval/blind。冻结样本数、提示、阈值和代码哈希全部保持一致。正式结果本地提交 2f0081a34cb78c8a77b762e3f1c0e3fa8c2f955b。工程阻塞为无。下一条命令为 `python -m evaluations.microring_qwen verify --receipt /tmp/optobench-qwen-rescore.json`。

## E5 干净检出、真实新请求与本地交付

在 /private/tmp/optobench-qwen-verify.8XM8mQ/repo 检出上述结果提交，全新 Python 3.13 环境重装成功，私有绑定和全部正式分片复制后设为只读。冻结回复重算 378 组、1,659 个会话，verify 进程墙钟 9.583 秒，2,978 个原始文件承诺、16 个正式输出逐字节一致。独立计算程序再从公开 CSV 核对 5 个配对四格和区间以及 16 个分母。1,300 个输入全部通过可见边界检查；三条选择规则指定的成功、失败、错买轨迹都完成公开与裁判两种复演。隔离组新发 1 个本机请求，4.954 秒得到合法答复。`verify`、`checks.published_scores`、`checks.requests`、`replay`、`checks.public_trace`、`live` 等 18 步均退出 0。收据记录各条命令、耗时与哈希，见 evaluations/microring_qwen/results/verification.json。

用同一干净检出再跑 v0.1、v0.2、v0.3 的 smoke，退出码均为 0，墙钟分别为 0.84、1.25、3.36 秒。分别覆盖 8 题的 120 个会话、24 组以及 44 组的 4,650 个会话。v0.1 使用 OPTOBENCH_JUDGE_DIR 及 --out，v0.2 使用 OPTOBENCH_V02_STATE 和 --local-report，v0.3 使用自己的 RUNS/RESULTS 目录。工作根的旧 .venv-v02 查询 v0.1 --help 时缺少已安装的 optobench，退出 1；按 README 在上述新环境安装后，帮助与实际 smoke 均成功。原三代 9/4/4 项测试及新的 4 项协议回归均通过。

中文报告、入门题、分阶段表和重跑命令在 evaluations/microring_qwen/report.md、first-case.md、tables.md、README.md。新增模拟结果支持证据表改善分支判断，并定位到无依据唯一归因、排序敏感性和分裂漏报。真实芯片的绝对参考与跨芯片推广仍缺少新数据。项目仅交付本地 optobench-v03-model-eval，main 与 v0.3 基线均保留原提交。定向耦合器继续封存。下一条可执行的公开核验命令为 `python -m evaluations.microring_qwen.checks.published_scores`。

## 同表微环对照 H0　起点与历史复核

2026-12-09 上海时间 19:40–20:00，从指定 12345d0 建立本地 optobench-microring-evidence-controls。起点只发现用户未跟踪的 README_副本.md。历史 published_scores、requests、公开成功和失败回放及本轮 history-example 均退出 0。实读 756 个请求，复现 378/298/292/86、预算内可检分裂 36 和边界 18、C 相对 B 新增 142/倒退 6。完整结果见 evaluations/microring_evidence_controls/results/history/audit.json。旧材料可读，历史阶段无阻塞。下一条命令为 `python -m evaluations.microring_evidence_controls development`。

## 同表微环对照 H1　开发、校准和开封前承诺

19:43–20:06。以单线程 BLAS 运行 `python -m evaluations.microring_evidence_controls development` 的同源 design --data、pilot、modelcal、design 和 smoke，均退出 0。数值开发和校准各 324 独立组，21 组吞吐试验、60 组枚举校准共 204 次真实模型请求。重新生成 120 个校准请求逐字核对退出 0。独立两套求解在 36 个注入器件上对可见分裂门槛分歧 0，最大距离差 9.89e-10。中断到第 5 组退出 130，接续退出 0，25 份既有文件逐字一致。工程烟测 5 项、v0.1 的 9 项测试和 8 题 smoke、v0.3 的 4 项测试和 44 组 4,650 会话 smoke 均通过。只在临时目录用开发数据检查完整配对汇总及独立重算，672 行通过。历史校核与开发回归无未决阻塞。计划和操作点见 evaluations/microring_evidence_controls/results/design；主 408 组、压力 48 组，预算 2/3/4。预试平均 5.073 秒/请求，预计 1,992 个正式请求共 2.81 小时。下一条命令为 `python -m evaluations.microring_evidence_controls freeze`。

## 同表微环对照 H2　冻结与正式运行

预注册提交 b891130436344f50af06ddfcbd031eafd8fddcd2，冻结提交 1a07e11f53490e84650a30679902913db14b875d。freeze 退出 0，排除 5,252 个历史及开发生成键，锁定 456 个独立器件。绑定 SHA-256 为 dc8d010ee03c59c9006adbfe7c7e08b183afc9e3b34bdeffb7313bd129669a64。2026-12-09 20:06:17 上海时间从根目录运行 `OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .venv-v02/bin/python -u -m evaluations.microring_evidence_controls blind`。进度保存在 .optobench-evidence-controls/blind.log，组完成前只查看运行进度。工程准备完成，待收齐后核对分母。下一条进度命令为 `tail -1 .optobench-evidence-controls/blind.log`。独立评分命令为 `python -m evaluations.microring_evidence_controls verify`，仅在全部原始答复落盘后执行。

独立验收工作树为 /private/tmp/optobench-evidence-verify.N8rwlF/repo。全新 Python 3.13 虚拟环境从本机缓存的 14 个轮子离线执行 README 的 pip install，退出 0，pip check 通过。五组轻量测试分别为 9、4、4、4、5 项，旧 published_scores 与新 smoke 均退出 0。保存了独立检查请求边界、同表决定和逐器件独过的程序，可在收齐分片后从此工作树执行。下一条验收命令为 `python -m evaluations.microring_evidence_controls.checks.clean_review --work /tmp/controls-review --receipt /tmp/controls-review.json`，运行前需让 OPTO_CONTROLS_STATE 指向只读绑定与正式账本。

21:24 进度核查，正式盲评已落盘 241/456 个完整器件组，原始本机请求继续执行，尚未汇总正式成绩。事先固定的稳定性请求和压力组均与主试验共用可恢复账本。完整组数命令为 `find .optobench-evidence-controls/blind -name group.json | wc -l`。进程被正常中断时，接续命令为 `python -u -m evaluations.microring_evidence_controls blind`；本次独立复评接续记录在 .optobench-evidence-controls/independent.log。

## 同表微环对照 H3　正式矩阵和研究结果

上海时间 2026-12-09 20:06:17–22:34:23，blind 退出 0，8,886.56 秒。408 个主器件、48 个压力器件全部完成，1,992/1,992 个不同本机回复、5,640/5,640 个合法会话。主样本分支可解 311，实际充分 309、不足 99，可检分裂 102 且均在现有轨迹可见，另保留 6 个注入边界组。各方法共用的 456 条轨迹合计测量成本 568，正式账本共 68,369,863 字节。结果分支提交 9167cf51ab0f0931b9adcd5966e7239b337c09a0。公开 score、wire、逐组独过、中文表、图的渲染与审核命令均退出 0。冻结的两个科学改进条件均未通过，属于本次正式结果。原表 Qwen 减阈值规则的同覆盖风险差为 +6.20 个百分点，97.5% 区间 [+3.36,+8.93]。扩展 Qwen 召回 0/102，同表规则 102/102。详细分母、边界、原始比例与区间见 evaluations/microring_evidence_controls/report.md 和 tables.md。工程阻塞为无。下一条命令为 `python -m evaluations.microring_evidence_controls verify --receipt /tmp/controls-rescore.json`，使用只读输入。

## 同表微环对照 H4　独立复评、示例与交付

干净工作树 /private/tmp/optobench-evidence-verify.N8rwlF/repo 切至上述结果提交，以 Python 3.13 和缓存轮子离线重新安装，退出 0，5.982 秒。以 `OPTO_CONTROLS_STATE="$QC/readonly-state" python -m evaluations.microring_evidence_controls.checks.clean_review --work "$QC/independent" --receipt "$QC/verification.json"` 运行独立验收（QC 为该工作树的父目录），24 步均退出 0，总计 45.982 秒。原始记录重评耗时 16.133 秒，4,440 份只读原件、全部 5,640 行与 21 个正式输出文件逐字节核对；独立公开算式、候选换序及同序各 84 对、实际输入字段、所有例子均通过。另起一个隔离开发请求，实际推理 5.484 秒，1/1 合法。图中文字、点估计和区间经最终渲染目检；图的对齐、PDF 字号和碰撞检查通过。凭证在 evaluations/microring_evidence_controls/results/verification.json。最初离线清点依赖时遇到缺少 six，按当前冻结环境的实际依赖 tzdata 准备缓存后，干净安装、pip check 和复评全部成功。

评后说明用同一份正式账本补充了阈值规则弃答而 Qwen 独过、规则检出分裂的收益及轨迹不可检的漏报。补充提交 034ec2f3812862704ca1e6d2ebe67235f77a2209。在该提交的干净检出，以只读状态执行 `python -m evaluations.microring_evidence_controls.checks.reader_cases publish --out "$QC/extra-reader-cases"`，逐文件比较与五个事件槽回放均退出 0。正式样本、阈值、提示、原始回复和主表继续使用冻结版本，旧 v0.3 与上一轮正式结果保留原 Git 树。本轮交付为本地 optobench-microring-evidence-controls。无待处理工程阻塞。下一条公开核验命令为 `python -m evaluations.microring_evidence_controls score`。

## 真实芯片卷 R0　模拟卷定稿

从 5caec9864feb629459baae485b32f99e45d254c5 建独立工作树，原工作树两份未跟踪副本继续由用户保管。本次 score 1.17 秒、双解收益与漏报回放、对照 smoke 1.16 秒、v0.3 smoke 5.80 秒、v0.1 smoke 和 9 项回归均退出 0。只读私有包完整 verify 退出 0，17.24 秒，456 组、5,640 会话、4,440 原件，21 份输出。命令和本次新收据见 docs/microring-exam。下一条命令为 git show HEAD:docs/microring-exam/freeze.json，核对后锁定外部搜集规则。

## 真实芯片卷 R1　来源筛选、归档校验和预注册

定稿 5c862db，首次外查前锁定规则 d049cd7，外部终点预注册 d9a7fe7。2026-12-11 上海约 18:41–19:04 取得 8 个完整 ZIP、2 个大 ZIP 中的 18 个零偏置/分析成员，另查同研究 RAR 的目录记录。Strathclyde 公共门面 HTTP 403 后从同校 Pure 服务取得；5.09 GB Zenodo 流式下载转为逐段续传，供方 MD5 与本地 SHA 全卷校验。OpenAlex 的 cites 过滤器首次返回 HTTP 400，以作品 ID 重试并翻页成功，Crossref、DataCite、Zenodo 等回执见外部卷目录。原始 v0.3/两次模拟研究保持冻结。外部 smoke 退出 0，人工文件格式夹具检查 30 个留出点及换序恒等。原模拟开发组的新 Ollama 请求用时 16.03 秒，4,901 提示词元，1/1 合法，模型 digest 正确。本阶段未看新实测方法成绩。下一条命令为 `python -m evaluations.microring_real_chips freeze`。

## 真实芯片卷 R2　盲化冻结

冻结入口退出 0，22.62 秒。1779 条窗口/附加观测候选记账，319 条实际匿名轨迹。四类真值、原生坐标、原始文件指纹和 HMAC 绑定在裁判侧。每套表给 Qwen 与确定性程序的开局、读数、候选数组和格式相同。冻结摘要及版本在 evaluations/microring_real_chips/freeze.json。定位器报告少数零突出度候选，按已定门槛自然排除。下一条命令为 `python -m evaluations.microring_real_chips.checks.resume`，真实发出 SIGTERM 后接续同一账本。

## 真实芯片卷 R3　中断接续与观测覆盖审计

上海时间 2026-12-11 19:04:47 启动盲评进程，首个模型回复于 19:04:56 写入。首发后给运行进程真实发送 SIGTERM，已提交 2 组，退出 130；同一账本自动接续。19:20 已完整写入至少 60/319 组。此时只做了原档和观测覆盖审计，正式方法成绩待全部回复封账后计算。独立目录从同一作者原档和裁判密钥重建，`python -m evaluations.microring_real_chips.checks.reconstruct --out .optobench-real-chips/check-reconstructed` 退出 0，用时 15.39 秒，1,779 条候选与 319 条输入的绑定完全一致。下载缓存复验、库存、冻结指纹检查分别用时 9.65、0.75、0.80 秒，均退出 0。干净检出中的 Python 3.13 新环境离线安装耗时 5.48 秒，pip check 与 smoke 均退出 0。

额外核对两个工程化目标纵模，来自同一器件。每个原始窗有 24,000 个实际点，谷间距分别为 5.471 与 5.564 GHz；两个谷底各自都落在隔离的留出块中，冻结开局 49 个功率点中逐例均有 0 个低于 0.8。逐例数据与物理图见 evaluations/microring_real_chips/results/diagnostics/engineered-aperture.csv 和 results/figure/split-aperture.pdf。图 PDF 几何审查 0 异常，已查看导出版本。盘点显示 9 项研究、6 个测量团队、9 个采集归属簇；可靠重复的不足标签、天然分裂目标模和真单模阴性仍缺少独立实测证据。检查方法的报告工具及定义在正式分数可见前存档。下一条可执行命令为 `tail -1 .optobench-real-chips/logs/run.log`。收齐后运行 `python -m evaluations.microring_real_chips score`。

19:41 已完成 150/319 条。补跑 v0.2、v0.3 的 4+4 项单测，退出 0。v0.2 最初误用了 v0.3 的 smoke 子命令，退出 2；改用 README 入口 `python -m benchmarks.microring_v02 run --suite smoke --local-report`，独立临时缓存，1.17 秒，退出 0，三个历史门槛均通过。数值规则和 Qwen 的正式分数尚未打开。下一条命令为 `python -m evaluations.microring_real_chips score`，等全部 319 组提交后执行。只读复评准备在另一干净检出完成。

## 真实芯片卷 R4　正式结果

上海时间 2026-12-11 20:21 收齐 319/319 条轨迹。含中断和恢复共 4,611.26 秒，退出 130 后接续退出 0，停机前 10 份文件逐字节一致。幂等重跑 `python -m evaluations.microring_real_chips run` 用时 1.05 秒，正式 score 用时 1.09 秒，均退出 0。638/638 次真实 Ollama 请求成功，五个终端共 1,595/1,595 个合法提交，拟合失败 0/319。公开独立算法、请求边界审核及三个真实单案重放均退出 0。E1 主分母 0，方向替代分析 57 个过耦合共振来自同一片，50% 覆盖下两臂错误权重均为 100%。E2 主分母 0，两个当前不可见的工程化目标两法均未报警，真实阴性芯片 0。匿名逐题、逐片、来源流转和模型资源见 evaluations/microring_real_chips/results。下一条命令为 `python -m evaluations.microring_real_chips review --out /tmp/optobench-chip-review`，在结果提交的干净检出、全新环境、只读输入上运行。

## 真实芯片卷 R5　干净检出独立复评与本地交付

结果提交为 4909eb4d1015c6ff5c12652a4a154d7c337d1f5d。2026-12-11 上海时间 20:22–20:23，在 /private/tmp/optobench-chip-review.47O7xT/results-repo 的独立干净检出，用全新 Python 3.13.13 环境和离线轮子安装，5.31 秒，pip check 退出 0，smoke 退出 0。OPTO_REAL_STATE 指向同级 readonly，全部输入无写权限。`python -m evaluations.microring_real_chips review --out /private/tmp/optobench-chip-review.47O7xT/independent` 退出 0，用时 31.80 秒。从只读原包重建 640 个文件，核对 1,595 个账本文件和 9 个核心输出；另外从匿名 CSV 重新推导风险与召回，9 个诊断文件及 3 个图件的摘要一致。三个真实回放均退出 0。干净检出最后另发开发请求，耗时 5.44 秒，1/1 合法；与开封前开发请求的判定相同，原始响应因时间等运行信息而不同。正式成绩复评完全使用首次保存的真实回复。

两项科学端点缺独立实测分母，外部卷工程验收通过。未决证据与最低补采方案见 evaluations/microring_real_chips/report.md。历史 A/B 四个原档、22 个历史文件和 6 棵白名单微环树仍与起点相符。原工作树的未提交文件保留。分支 optobench-microring-real-chips 仅在本地交付，main 为 b5aae88c7338d45f1cc257d7b41b72a68c730480。最终 SHA 可由 `git rev-parse optobench-microring-real-chips` 读取，也随报告的 Git 归档展开。从实际运行目录再照 README 安装 .venv-real，5.35 秒，pip check、smoke、工程化单例退出 0。README 的默认绑定恢复耗时 15.33 秒，第二次完整只读复评耗时 34.88 秒，两份核心收据逐字节一致；638 个请求正文中的来源标识抽查词表命中 0。带最终 SHA 的本地签收报告位于 .optobench-real-chips/delivery/evaluations/microring_real_chips/report.md。下一条可执行命令为 `.venv-real/bin/python -m evaluations.microring_real_chips example --name engineered`。

## OptoBench R2　微环观测信息与可辨识性（2026-12-12，上海时间）

独立工作树 `/Users/lizixiao/Desktop/光学设计agent/optobench-observability-r2`，分支 `optobench-observability-r2`。从 `optobench-real-chip-feasibility` 的 `b89be2a6a7e214a2a688879aea641c7c8227e65e` 开始，旧工作树的未跟踪副本保留。未触碰其他器件盲卷、未请求模型、未发信、未推送或合并。main 保持 b5aae88。环境为 Apple M4 Max 64 GiB，macOS 26.6.2 (25G83) arm64，Python 3.13.13、NumPy 2.4.4、SciPy 1.17.1、Matplotlib 3.10.9、h5py 3.16.0。pip check 退出 0。

[操作说明](evaluations/microring_observability_r2/README.md) · [八问报告](evaluations/microring_observability_r2/report.md) · [复评收据](evaluations/microring_observability_r2/results/verification.json)。从仓库根目录运行，各阶段的下一条命令使用以下环境。

```sh
source ../optobench-microring-real-chips-r1/.venv-real/bin/activate
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
P=evaluations.microring_observability_r2
D=evaluations/microring_observability_r2/results
T="$(mktemp -d)"
```

|阶段|实跑结果与出口|问题及处理|下一条可执行命令|
|---|---|---|---|
|资料与采样|读取历史预注册、原件缓存和定位规则，复核 Wang 208 窗，退出 0。实测按原档入库。|同片多窗保留层级，13 个异扫覆盖窗无同模误差界，未作 M6。|`python -m "$P.real" --workers 5 --out "$T/real" --view "$T/view.gz"`|
|实测回顾|三轮实测，最终 5 进程 39.62 s，3,598 窗，104,342 行。realstats 和 realmask 均退出 0，后者首轮并行 64.73 s。结果见 results/real 及 real_removal.csv。|修正开发期插值微小负数和量化伪格，重算。冻结定位器有突出度为零警告。9,422 行点数不足、406 行翼点不足均保留。|`python -m "$P.realstats" --out "$T/real_statistics.json"`|
|小样与开发|matrix pilot 80 组 10 进程 3.26 s。matrix development 12 进程先 --limit 4、后继续至 100 个分片，复用 4 片，用时 42.89 s。analysis 与 mask development 退出 0，2,000 组、660 个可配准目标。|开发组四个方案均未通过全部主门槛，未降低要求。|`python -m "$P.analysis" development --out "$T"`|
|预注册与锁定|matrix freeze 退出 0，在 `c55d63b1889a018d5a541e5aa0c5e2a0fbcb793b` 提交实验实现、方案、开发结果与私有种子承诺。|开封前清理预注册末尾空行后生成最终摘要，种子承诺未变。私有种子在 .optobench-real-chips/r2/sealed.seed。|`python -m "$P.matrix" sealed --workers 12 --state "$T/shards" --out "$T"`|
|封存|matrix sealed --workers 12 首轮 140.18 s，250 个新分片共 13,736,706 B，最大进程峰值 144,408,576 B。5,000 组、160,000 行，1,676 可配准，1,750 真单模。两项汇总退出 0。表在 results/sealed.csv.gz。|分片异常 0。M0 一次复拟合达到上限，按预注册保留。四个新方案均过预注册主门槛。|`python -m "$P.analysis" sealed --out "$T"`|
|历史回归|v0.1、v0.2、v0.3、R1 单元测试 9、4、4、24 项通过。v0.1 smoke、full 专家验收通过，summary.csv、summary.md、comparisons.csv 和 manifest.json 逐字节一致。R1 smoke、三例回放、public_statistics_r1、verdict_consistency、可行性原编号复评全部退出 0。|v0.1 cases.jsonl 的 UUID 和次序按设计随机，去 record_id 后 7,680 行多重集合精确相同。R1 两份公开复算文件逐字节相同。|`python -m unittest "$P.tests" "$P.realtests"`|
|历史只读复核|在独立 e4f381c 检出用原档、绑定和保存的回复运行真实芯片 review，重建 640 份绑定文件，核验 1,595 份账本、9 个核心产物，另查 12 个补充摘要及 22 个历史文件。复核全部退出 0。|旧接收收据还含原环境与历史请求信息，逐个比较本次输出字段均一致。E1、E2 真实主分母仍为零。|`python -m evaluations.microring_real_chips.checks.public_statistics_r1 --out "$T/recount"`|
|图件与交互|figures 首轮 6.61 s，8 幅 PDF 和 PNG 重画一致。便携 524 窗、完整 3,598 窗，两版 Chrome 逐窗核对退出 0，无网络请求或浏览器错误。|全量分卷约 444 MiB，仅本机保留。两版逐项交叉核对 1,841 次删点翻转。|`python -m "$P.viewer_verify" --all-windows`|
|干净检出|在 `056a754d70ce9d669ec4bedb1f2219a7676bdd3e` 执行 rebuild。封存 108.88 s、开发 45.68 s，350 新分片，实测重建 38.88 s。20 件逐字节一致。在 `97da3e16e28ca810c608b8ebc3ef71735b58e105` 核对重生成数据和发布数据，独立计数相同，额外交叉表 2 份、图件 16 份重建相同。R2 测试 8 项通过，历史测试再过。|研究数据、收据和图件已交付。下一批需独立同模与可信阴性标签。|`python3 -m evaluations.microring_observability_r2.review`|

现场执行日志在 `.optobench-real-chips/r2/`，重建临时目录为 `/private/tmp/optobench-r2-verify.i6RXnS`。签收副本含最终 SHA，位于 `.optobench-real-chips/r2/delivery/evaluations/microring_observability_r2/report.md`。Git 工作树内可运行 `git rev-parse optobench-observability-r2` 核对本地交付提交。

## OptoBench R3　微环物理推理（2026-12-12，上海时间）

以下命令在独立工作树 optobench-physical-reasoning-r3 根目录执行。P=evaluations.microring_physical_reasoning_r3，D=evaluations/microring_physical_reasoning_r3，S=.optobench-real-chips/r3。新研究只读历史资料，正式样本和回复永久排除训练用途。时间为阶段实测或墙钟。

|阶段|命令、规模、结果、耗时|累计实际本机请求与阻塞|估时及下一条命令|
|---|---|---|---|
|起点 11:54–11:58|从 525427abd7dc69621eb5675f1ae8f47223c8b020 建新分支，登记 218 个旧文件。ollama list、R2 review 和历史 controls score 退出 0。新正式组 0。|仅一个已安装本地模型。预检 3 请求和中断试验 1 请求。|约 8–16 h。运行 `python -m "$P.resume"` 复核中断凭据。|
|仪器与规则开发 11:58–12:07|`python -m "$P.matrix" check` 40 组 1,720 行，5.77 s。`python -m "$P.matrix" development` 从 40 个检查点恢复到 2,000 组 86,000 行，186.46 s，均退出 0。独立修正裁判对称性后才运行。|可选工具试验另 89 请求，12 组 364.525 s，11 组跳过工具。一条思考回复超长，保留。|待测速。运行 `python -m "$P.pilot"`。|
|协议试验 至 12:10|6 个独立开发组、50 请求，177.346 s，退出 0。6/6 工具返回，另有 1 条长思考截断。强制中断子进程退出 86，恢复两次未重发。|累计 143 请求，正式 0。无第二模型，不下载。|正式推理预估 9.099 h。运行 `python -m "$P.lock" freeze`。|
|冻结 12:15|R3 单元 20 项、清单校验退出 0。首次等长测试错误地计入 HTTP 转义，改核对模型收到的 UTF-8 消息。冻结提交 `2d3fcc6dad894fd9d42d6f0723be3421c10c9e9c`，冻结清单 SHA-256 `243cdd80b2517ebe81b76a4dd04a6f27cb282aaa6d580ea5b378b4795d7bf46c`。正式组 0。|累计 143 请求，无阻塞。|预计 9.1 h。`python -m "$P.matrix" sealed --workers 12`|
|首发 12:15:44–12:17|数值并行满 1,300 组后执行 `caffeinate -i python -u -m "$P.blind" run`。最初 20/10,120 条目，75.52 s。期间仅查活动状态、耗时和格式。|正式 20，含开发共 163。仅本地 Ollama。旧 controls 测试直接 discover 触发相对导入错误，改为 `python -m unittest evaluations.microring_evidence_controls.tests.test_controls -v`，5 项通过，历史文件未改。|约 9 h。查看 `tail "$S/blind.log"`，异常中断后原命令续跑。|
|历史回归 至 12:20|v0.1/v0.2/v0.3 各 9/4/4 项、真实芯片 24、旧 Qwen 4、证据对照 5、R2 8、R3 20 项通过。v0.1 smoke、full（136 s）通过，4 个汇总与 7,680 行去匿名编号后的多重集一致。R1 public_statistics_r1 两件一致，verdict_consistency 退出 0。R2 review 12 s、对照 score 3 s、verify 76 s 全部退出 0，覆盖旧 4,440 原件与 5,640 会话。|数值进度 4,300/5,480，正式 80 份，累计 223 请求。临时回归脚本运行期间被编辑，后半段执行中断，已独立补跑。|约 9 h。运行 `tail "$S/sealed.log" "$S/blind.log"`。|
|数值封存 12:15–12:23|`python -m "$P.matrix" sealed --workers 12` 退出 0，用时 472.55 s。5,000 主设备、4×120 独立压力设备，219,480 行，首次计算，SHA-256 `0faa844e1afb2f304f9200c964bb1e75a31f725a2083f2d53684c6ad583dd159`。开发请求重建与最初意图比对通过。|正式桥接 120 条目，耗时 415.39 s，累计 263 请求。未按正式答案调整样本或判据。|约 9 h 无人值守。下一条 `tail "$S/blind.log"`。|
|M0/M1 桥接 14:01:24|固定日程 2,400/10,120 条目，已覆盖 1,200 个独立物理组，累计墙钟 1.76 h。|检查时点正式请求账本 2,403 条，不含开发 143 条。本段进程累计未解析 0 条，无停机。|约 6.6 h。下一条 `tail "$S/blind.log"`。|
|主条件 A–E 和工具 18:23:46|固定日程 8,400/10,120 条目，已覆盖 1,200 个独立物理组，累计墙钟 6.13 h。|检查时点正式请求账本 9,603 条，不含开发 143 条。本段进程累计未解析 0 条，无停机。|约 2.4 h。下一条 `tail "$S/blind.log"`。|
|配对压力及辅助方案 20:24:08|固定日程 9,600/10,120 条目，已覆盖 1,200 个独立物理组，累计墙钟 8.14 h。|检查时点正式请求账本 10,800 条，不含开发 143 条。本段进程累计未解析 63 条，无停机。|约 0.7 h。下一条 `tail "$S/blind.log"`。|
|独立压力域 20:47:54|固定日程 10,080/10,120 条目，已覆盖 1,680 个独立物理组，累计墙钟 8.54 h。|检查时点正式请求账本 11,280 条，不含开发 143 条。本段进程累计未解析 63 条，无停机。|约 0.4 h。下一条 `tail "$S/blind.log"`。|
|密测参考及推理封账 21:01:12|固定日程 10,120/10,120 条目，已覆盖 1,680 个独立物理组，累计墙钟 8.76 h。|检查时点正式请求账本 11,320 条，不含开发 143 条。本段进程累计未解析 63 条，无停机。|待独立复评。下一条 `python -m "$P.blind" score`。|
|计分 21:01:42–21:03:13|固定首答 score 31 s，独立公开复算 6 s，analysis 8 s，audit 18 s，showcase 27 s，viewer <1 s。1,200 组主比较，343 个稠密配准分裂。10,120 条目产生 17,800 行模型/联合评分。实测 3 窗与模拟 55 组在 Chrome 复核，0 外部请求和错误。|11,320 正式请求加 143 开发请求。63 条 low 截断均保留。绘图的可选 --audit 缺少本地技能脚本搜索路径，单独设置后复核。|预计 10–15 min。下一条 `python -m "$P.review" --private --out "$T/full-review"`。|
|干净私有复评 21:02–21:10|独立检出用本机缓存 14 个 wheel 离线新装 Python 3.13.13 环境，pip check 通过。78 项测试、v0.1 smoke / full（58 s）、R1 两项、R2 review、旧对照 score / verify 全部退出 0。随后对含正式产物的干净检出 `73c8f083751d8d427a6568a3454cbfd20d6ac962` 用只读绑定副本执行 `python -m "$P.review" --private --workers 12 --out "$T/full-review"`，开发 103.018 s，封存 221.581 s，首答回放 30.975 s。23 份正式产物逐字节一致。|2,000 开发、5,480 封存与压力组，1,680 组实际模型评测。新增推理 0，累计 11,463 次。无阻塞。|约 2 分钟。下一条 `python -m "$P.review" --plots --out "$T/public"`。|
|图件和补充分析|八图 600 dpi，24 个图件独立重画一致，2,461 行源表、2,250 个风险前缀、500 汇总风险点和四项主比较核对通过，版式碰撞 0。图 5 标注四条重合曲线，图 8 调整展示范围，无成绩改动。新增 diagnostics 描述同题多解与换序代价。|同一组数、同一账本，未增加推理。|在干净检出重跑图表和诊断。|
|最终公开复核 21:11:53–21:12:21|干净检出 `8bd4aa47e6be39f650abdc2f331865e94c431792` 的 `python -m "$P.review" --plots --out "$T/public"` 退出 0。独立统计 4.837 s、分析 7.036 s、补充诊断 2.703 s、页面 0.107 s、图件 6.328 s。40 件逐字节一致，与私有复核部分重叠。Chrome 收据、匿名开发请求和 40 组 smoke 一致。|已交付 5,480 个独立数值封存及压力组，其中模型覆盖 1,680 组。累计请求 11,463，复核没有追加调用。无执行阻塞。只有一种本机模型，63 个 low 截断，实测未新增物理真值。|本地交付，剩余 0。公开复查用 `python3 -m evaluations.microring_physical_reasoning_r3.independent --out "$(mktemp -d)/independent.json"`。|

[研究报告](evaluations/microring_physical_reasoning_r3/report.md) · [复评收据与文件哈希](evaluations/microring_physical_reasoning_r3/verification.json) · [浏览器阅读](evaluations/microring_physical_reasoning_r3/results/index.html)。仅提交到本地工作分支。未训练、未推送、未合并主分支。
