# PIC Core R1 执行记录

## 19:26–19:28　来源和隔离

已读 CODEX_GOAL_PIC_CORE_R1_20261219.txt，SHA-256 为 4b3f7c05151ffb536d5abd9f974b47bd421db6760af6c5fa628d6737ae422c99。原树干净。核对 AGENTS.md、旧协议、数据卡、报告、预注册、运行记录及引擎入口。git merge-base --is-ancestor 返回 0；从最终交付 82dbbf718 建 pic-core-r1 独立 worktree。旧 ZIP 文件摘要匹配。私有主目录切到新空目录。验收计划固定，无模型或私有测试读取。下一条命令为 python3.13 scripts/verify_v11.py，只运行公开模式。

## 19:30–19:34　环境、G0 与原型

G0 首检通过。Git 树 719 份旧受管文件未变。原始 ZIP 解压后 140/140 与清单相符。两处 python scripts/verify_v11.py 退出 0，旧版相关 8 个测试通过。旧核验器打印的生成次数属于既有统计，本轮无新增。

官方文档、PyPI 元数据及本机 wheel 标签核验后，选用 CPython 3.13.13、JAX 与 jaxlib 0.8.2、SAX 0.18.2。39 个运行依赖均解析为二进制或纯 Python wheel，未禁用依赖解析。新环境 pip check 返回 0。SAX 首次组件连接和非对称字典索引探针成功。禁网安装原型并在源码外运行 python -I -m pic_core demo 成功。将版本身份与 JSON 数组显式化并重建独立 wheel。兼容入口使用冻结 act 的 backend 参数，裁判留在验收进程。下一条命令为 python integrations/pic_core_v11/verify_public.py --suite demo --out artifacts/pic_core_r1/demo。

## 19:35　G2 实测与修复

首次 demo 在公开题 16d92e32665d8139ffd2 返回 tool_error，外置候选分支未接受 MZI 的 mzi 名称，退出 1。只修适配器，增加四类候选确实走过的断言。非法 suite 在参数检查阶段退出 2，未调用加载器。禁网运行 python integrations/pic_core_v11/verify_public.py --suite demo --out artifacts/pic_core_r1/demo 得 24/24；同命令 --suite dev --out artifacts/pic_core_r1/dev 得 192/192，均退出 0。共 540 次新核调用，另有两次独立 check、4 次新核调用。无旧资产改动。下一条命令为 python -I packages/pic_core/tests/validate_native.py --inputs examples/pic_core_r1 --out artifacts/pic_core_r1/native。

## 19:37–19:39　G1、G3–G6 原生实测

从源码外在独立虚拟环境中执行上述已安装 wheel 的验收脚本，参数路径展开为绝对路径。禁网，pip check 退出 0。101 点微环、两套 4×4 复矩阵、两项非零导数和 19 个失败或拒绝案例通过。CLI 的 ring 与 mzi 返回 0，outside 按约定退出 2，demo 返回 0。39 个第三方 wheel 的元数据与 SHA-256 已保存。scikit-rf 1.13.0 的 wheel 和源包根目录缺许可正文，按上游同版标签取得 LICENSE.txt，Git blob ddfd40848d4b5d3e7c4e129f514e6d41c8322546。下一条命令为 python tools/pic_core_r1/verify_r1.py --records --out results/pic-core-r1。

## 19:40–19:49　复算、回归与交付预检

- `python tools/pic_core_r1/verify_r1.py --records --out results/pic-core-r1` 退出 0，G0–G6 均通过。38 项输入与原始证据的哈希另存于 artifacts/pic_core_r1/evidence.sha256。评分侧的复核用逐题表、探针和逐点数字，未重复运行 216 题。收据保存在 artifacts/pic_core_r1/verification.json。
- 独立旧环境使用原发布 wheel，`python -m unittest discover -s tests -v` 和 `python benchmarks/microring/run.py --suite smoke` 均退出 0。旧套件 27/27，含 v1.1 的 8 项。先前仅设置 PYTHONPATH 的尝试有两个子进程导入失败。旧环境的 SQLite ResourceWarning 如实保留，不修改旧实现。
- `python tools/pic_core_r1/render.py` 生成离线报告。WebKit 实际切换 5 个波长成功，80 个复数单元、3 条光谱折线、7 项验收状态均在页面内，无外部脚本或图片。架构文档示例在源码外使用 -I 执行，退出 0。中文结果、模型卡和复核说明已写入本目录。
- 下一条命令为 `python3.13 tools/pic_core_r1/package_r1.py --wheelhouse ../PIC-Core-R1-wheels-macos-arm64-cp313 --dest ../r1-repack`。首次发布从新建临时 wheelhouse 取件。主包和依赖包并排解压后按 README 执行断网安装和验证。最终提交号在 BUILD.json，最终交付哈希及安装验收另存于包外，避免自引用。

## 19:49–19:52　压缩包安装与旧配置导入修复

第一次打包候选 759555462 在临时目录解压。按主包 README 的首段命令新建 venv，在禁止网络访问的进程中完成哈希安装、pip check、原生 CLI、--records。均退出 0。解包版 3 例与源码外 -I 调用的数值、状态与来源逐项相同，旧快照 140/140，Git 外明确标注不能在此重验 Git。首次 SAX 加载创建本机字体缓存。

另行检查旧版兼容程序的导入时退出 1，报告 NotADirectoryError。旧 wheel 内的 microring/config.py 使用 Path 寻找相邻 config.json，压缩导入无法提供这个目录。仅修正交付包的载入方式，在原 ZIP 校验后把其 wheel 解压至临时目录，退出即移除。旧 ZIP、适配器计算、原始逐题文件和全部门槛保持不变。R1 证据索引只更新 verify_public.py 这一文件的哈希。新回归 `python -I tools/pic_core_r1/check_bundle.py` 模拟无 Git 发布布局，独立载入配置和协议，已退出 0，纳入 G2。再核对七项收据与 Git 原收据逐字节相同，退出 0。

交付核验按 README 在新目录再次断网安装。针对发布版路径修复，另执行 `python integrations/pic_core_v11/verify_public.py --suite demo --out results/r1-demo`，对照原 24 行公共 CSV。此次只复查导入修复，不追加独立题。最终状态以与主 ZIP 同名前缀的 .receipt.json 为准。无新模型调用、付费接口、云求解和封存题或首答读取。
