# OptoBench v0.1 验收记录

## 0. 原仓库与转型

原检出为 `main`，起始提交为 `c4905972f7017f5153341b9a9f5230ea49df42bf`。工作树无待提交改动，未发现微环实现。SSH `origin` 指向 `zixiao146-design/optical-spec-agent`。GitHub 返回仓库 ID `1208489109`、默认分支 `main`，管理权限属于 `zixiao146-design`。目标名查询返回 404。本次使用原目录的交付分支 `optobench-v0.1`。

按路径审核 1,630 个跟踪文件，保留 MIT 许可证及其署名。旧 Agent 实现、Web、服务、题库、发布入口和专用依赖从新树退出，历史提交及标签保留。没有找到微环所需的可独立迁用数值实现。450 个未跟踪的忽略文件移至工作区的同级目录 `.optobench-pre-migration`，其中包含旧运行产物和被审核路径清单。

阶段阻塞为 GitHub CLI 的账号授权已失效，SSH 仍确认账号身份。准备通过其他受支持的 GitHub 管理入口完成远端改名。下一条本地命令为 `python -m unittest discover -s tests -v`。

## 1. 开发验证和冻结

单元测试 9 项通过。开发集每个条件 16 对，五种方法完成 1,920 个独立会话，回放 1,920 个。B/2、C/1、D/0 均联合成功 32/32。192 次开局不可辨识的专家作答中，无依据归因和偏离 `p=0.5` 的次数均为 0。D 的 96 次专家作答追加成本全为 0。

无本地阻塞。封存生成之前先运行 `python -m optobench freeze`，提交协议、评分阈值、生成配置及基线源文件的摘要。下一条命令为 `python benchmarks/microring/run.py --suite full`。

## 2. 微环科学验收

冻结提交为 `04bfcbfc3e133f58c12127a29d689c7162304b73`。在干净检出中按 README 建立 Python 3.13.13 虚拟环境，安装构建出的 `optobench 0.1.0`。包内包含许可证、入口和冻结配置，无运行时第三方依赖。旧命名空间不可导入。默认 CI 只运行单元测试和 smoke。 Python 3.11.15 的干净虚拟环境同样通过安装、9 项单元测试和 smoke。原仓库根目录再次运行 smoke、full 和完整回放，均退出 0。两次完整运行的清单及汇总逐字节一致，7,680 条公开评分的内容一致。

独立真值回归中，`(0.96,0.98)` 及其交换的 `H(0)=±0.3378378378`，`T(0)=0.1141344047`。2,001 点最大交换功率差为 `1.40e-15`，相对于独立展开式及实虚表达式的最大误差分别为 `6.00e-14` 和 `5.82e-14`。所有封存孪生的初始谱及纯功率动作读数逐值相同。超预算动作拒绝、缓存、分支尺度、实际证据与开局能力分层均通过测试。

| 从干净检出运行 | 退出状态 | 实测结果 |
| --- | ---: | --- |
| `python -m pip install .` | 0 | 构建并安装 wheel |
| `python -m pip check` | 0 | 依赖关系正常 |
| `python -m unittest discover -s tests -v` | 0 | 9 项通过 |
| `python benchmarks/microring/run.py --suite smoke` | 0 | 120 个会话，专家门槛通过 |
| `python benchmarks/microring/run.py --suite full` | 0 | 512 道题，7,680 个会话，专家门槛通过 |
| `python -m optobench replay-run --suite full` | 0 | 7,680 个会话的观测、成本和分数一致 |

封存集每条件 64 对。冻结与封存的 SHA-256 见 [运行清单](../benchmarks/microring/results/v0.1/manifest.json)。公开逐题文件保留评分字段，并用新记录 ID 打乱行序。题目与孪生标识、个别参数、噪声实现和逐次观测由本地裁判保管。

| 固定专家 | 联合成功及 95% 配对区间 | 平均成本 | 成功题平均成本 |
| --- | ---: | ---: | ---: |
| B / 2 | 128/128，100% [100%, 100%] | 2 | 2 |
| C / 1 | 128/128，100% [100%, 100%] | 1 | 1 |
| D / 0 | 128/128，100% [100%, 100%] | 0 | 0 |

A 的所有预算、B/0、B/1、C/0 共 768 次专家作答，全部保留两种解释，`p=0.5`，Brier 为 0.25，无依据唯一归因为 0。D 的 384 次专家作答追加成本均为 0。全部可辨识格的专家弃答率为 0%，Brier 为 0。信息增益方法与固定专家在本集的选测和结果一致。固定拟合器的随机选测在 B/2 的联合成功率为 21.9% [12.5%, 32.8%]，C/1 为 51.6% [39.1%, 64.1%]。固定观测的强制点判在不可辨识格的无依据唯一归因率为 100%，Brier 为 0.50。逐格六项指标、证据分层及配对差值见 [汇总表](../benchmarks/microring/results/v0.1/summary.md)、[汇总 CSV](../benchmarks/microring/results/v0.1/summary.csv) 和 [配对对照 CSV](../benchmarks/microring/results/v0.1/comparisons.csv)。

- A 在既定动作下保留两条解释即可达到规则要求，可测的策略余量是省去纯功率复测。
- B 在预算 0 或 1 下只可改善停测与置信表达，预算 2 的专家成功率和有效测量成本已达本集上限。
- C 在预算 0 下保留双解，预算 1、2 的专家只用一次衰减干预即全通过。可改进空间来自减少随机策略错过唯一有效动作的次数。
- D 的专家用开局复场以 0 成本全通过。随机策略在预算 1、2 分别多花平均 0.547、0.453 单位，仍可测停测行为。

无科学验收失败。当前证据来自指定噪声与动作能力的模拟。真实芯片的公开测量回放留作后续。下一条复核命令为 `python -m optobench replay-run --suite full`。

## 3. 第三方提交验收

从干净检出使用 [标准库示例](../examples/third_party.py) 在 C/1 交互，`interact` 与独立 `score` 均退出 0。提交以实部和虚部数组提供全部预测，成本 1，正确消歧、复场通过，停测原因记录为预算耗尽。A/2 开发样例以 `p=0.5` 主动停测，成本 0，两条候选预测均通过。公开开发绑定可从另一份安装中直接回放。

```bash
python -m optobench interact --condition C --budget 1 --out .optobench-runs/third-party.jsonl -- python "$PWD/examples/third_party.py"
python -m optobench score --submission .optobench-runs/third-party.jsonl
python -m optobench score --submission benchmarks/microring/results/v0.1/third-party.jsonl --development-case d30e0c17bf9ae72812c0f158c47ee9d5
python -m optobench score --submission benchmarks/microring/results/v0.1/correct-stop.jsonl --development-case 206cce49ff735d4bc7c4b8e2be1ea2f1
```

以上独立评分均退出 0。结果位置为 [成功消歧轨迹](../benchmarks/microring/results/v0.1/third-party.jsonl) 与 [正确停测轨迹](../benchmarks/microring/results/v0.1/correct-stop.jsonl)，同目录包含对应分数。无提交接口阻塞。下一条命令为 `git ls-remote --symref origin HEAD`，核验交付分支与默认分支状态。

## 4. GitHub 默认分支与改名核验

仓库转型和结果已在本地通过验收，并提交至交付分支 `optobench-v0.1`。通过 SSH 进行普通快进推送，远端默认分支 `main` 已包含结果提交 `5a61e7ef05b582c6eca0725f9406312c3edc22d2`。GitHub 回读的 [OptoBench CI](https://github.com/zixiao146-design/optical-spec-agent/actions/runs/47781133619) 已通过。

GitHub 改名待完成。按仓库 ID `1208489109` 回读全名为 `zixiao146-design/optical-spec-agent`，默认分支为 `main`，目标名查询为 404。连接器确认账号具有管理员权限，但没有改名操作。CLI 管理请求返回 HTTP 401，浏览器连接检查未发现可用实例。Git SSH 及当前 `origin` 已按原仓库核验。

下一条命令为 `gh auth login --hostname github.com --git-protocol ssh --skip-ssh-key --web`。CLI 授权恢复后，重新核验仓库 ID、目标名和管理员权限，在同一仓库设置中改名为 `optobench`，并更新描述和主题。回读同一 ID 的新全名及默认分支后，执行 `git remote set-url origin git@github.com:zixiao146-design/optobench.git`。
