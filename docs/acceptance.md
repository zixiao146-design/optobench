# OptoBench v0.1 验收记录

## 0. 原仓库与转型

原检出为 `main`，起始提交为 `c4905972f7017f5153341b9a9f5230ea49df42bf`。工作树无待提交改动，未发现微环实现。SSH `origin` 指向 `zixiao146-design/optical-spec-agent`。GitHub 返回仓库 ID `1208489109`、默认分支 `main`，管理权限属于 `zixiao146-design`。目标名查询返回 404。本次使用原目录的交付分支 `optobench-v0.1`。

按路径审核 1,630 个跟踪文件，保留 MIT 许可证及其署名。旧 Agent 实现、Web、服务、题库、发布入口和专用依赖从新树退出，历史提交及标签保留。没有找到微环所需的可独立迁用数值实现。450 个未跟踪的忽略文件移至工作区的同级目录 `.optobench-pre-migration`，其中包含旧运行产物和被审核路径清单。

阶段阻塞为 GitHub CLI 的账号授权已失效，SSH 仍确认账号身份。准备通过其他受支持的 GitHub 管理入口完成远端改名。下一条本地命令为 `python -m unittest discover -s tests -v`。

## 1. 开发验证和冻结

单元测试 9 项通过。开发集每个条件 16 对，五种方法完成 1,920 个独立会话，回放 1,920 个。B/2、C/1、D/0 均联合成功 32/32。192 次开局不可辨识的专家作答中，无依据归因和偏离 `p=0.5` 的次数均为 0。D 的 96 次专家作答追加成本全为 0。

无本地阻塞。封存生成之前先运行 `python -m optobench freeze`，提交协议、评分阈值、生成配置及基线源文件的摘要。下一条命令为 `python benchmarks/microring/run.py --suite full`。
