# OptoBench R3.1 微环离线审计

[三项结论与例题](report.md) · [事后口径与输入承诺](plan.md) · [档案范围](sources.md) · [进度](STATUS.md) · [核验收据](verification.json)

仅重读 R3 的已存读数、拟合和首答。在本机交付工作树根目录运行以下命令。

```bash
bash evaluations/microring_r31_audit/verify.sh
```

使用本机已有 Python 3.13.13、NumPy 2.4.4、SciPy 1.17.1 和 R3 的其余已装依赖。验证机为 macOS 26.6.2 arm64。脚本自动找同一项目目录下 real-chips-r1 的 .venv-real 与原 R3 工作树。可用 OPTO_PYTHON 指向已有解释器、OPTO_R3_STATE 指向只读 r3 目录、OPTO_BASE 改父目录。无需安装或启动服务。脚本用 macOS sandbox-exec 拒绝网络及对仓库、原工作树、私有输入的写入，禁写 Python 字节码，数值线程各为 1。不要运行生成、拟合或在线命令。

每次在 /private/tmp 新建目录。依次复算 R3 independent 并与历史收据逐字节比对、运行 9 项本轮单元测试、重建 22 份 CSV，并核对本目录的 [verification.json](verification.json) 和 [tables](tables/)。任一输入、分母或绑定不符均报错。原始材料缺失时全量模式不插补。以下命令只核对 14 份公开表，无法验证原始 HTTP、未舍入拟合和私有分片。

```bash
bash evaluations/microring_r31_audit/verify.sh --public-only
```

### 自定义输出

若已有同等禁网只读环境和已激活的解释器，可直接从根目录调用模块。输出必须是新目录或空目录。--state 和 --public-only 二选一。

```bash
export PYTHONPATH="$PWD/src" OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
export OPTO_R3_STATE="$HOME/Desktop/光学设计agent/optobench-physical-reasoning-r3/.optobench-real-chips/r3"
out=$(mktemp -d /private/tmp/r31.XXXXXXXX)
python -B -m evaluations.microring_r31_audit --state "$OPTO_R3_STATE" --out "$out"
```

### 表格索引

所有 CSV 采用 UTF-8，比例和差值以 1 为单位。无适用字段、不可比较的阶段或零分母留空。group 沿用已公开匿名 ID。重复出现的 ID 不增加独立样本。配对列 left_only、right_only、both、neither 对应独对、独对、同对、同错，变化表则指有无变化。lo、hi 为器件配对 95% 区间，p_exact 为双侧精确 McNemar。表中主组指封存前 1200 个器件，拟合表的 sealed 覆盖含主组在内的 5000 个数值器件。列 n 通常是组数，逐请求表为请求数，逐候选表及算例为拟合所用功率点数。

|公开复算产物|如何读|
|---|---|
|[frequency](tables/frequency.csv) · [tiers](tables/tiers.csv) · [pressure](tables/pressure.csv)|七集合与分层，empty 和 set_abstain 同义，unavailable 是无字段。J 为既有衍生决定。压力另列|
|[constants](tables/constants.csv) · [constant_tiers](tables/constant_tiers.csv) · [matched](tables/matched.csv)|Q-C 减每个常数，逐组配对。dev_choice 只据开发众数，p_holm 七项内校正|
|[registration](tables/registration.csv) · [registration_cross](tables/registration_cross.csv)|形态、配准可见性、报警、命名及严格命中。交叉表 count 是该格人数，n 是母层人数|
|[direction](tables/direction.csv) · [direction_pairs](tables/direction_pairs.csv)|原生分支与 Q-C 减三常数，旧接口 power_only 单列|
|[C_B6](tables/C_B6.csv) · [multiple](tables/multiple.csv)|C 减 B6，严格二元为 neighbor 和 split。missing 与 extra 可同时发生|
|[stability](tables/stability.csv) · [correctness](tables/correctness.csv)|换序减复问的变化率，及各条件正确率之差|

|需本机档案的产物|如何读|
|---|---|
|[ablation](tables/ablation.csv) · [support_shift](tables/support_shift.csv)|仅去惩罚重排减原 B6。supported、excluded、rescued、false_added、true_removed 计候选，old、new、excluded_groups 计器件。其他计划与 M1 比支持变化|
|[excluded](tables/excluded.csv) · [exclusion_paths](tables/exclusion_paths.csv) · [examples](tables/examples.csv)|每个漏掉的支持项、主组赢家转换与两例。主比较筛 main_member=1 且 plan=M1-49。d_chi、d_penalty 相对 BIC 赢家，vs_chi_best 相对纯拟合赢家。failed 表示优化器未报告成功|
|[probability](tables/probability.csv) · [probability_chain](tables/probability_chain.csv) · [derived_probability](tables/derived_probability.csv)|按实际协议分层、逐正式请求、既有联合规则。schema 与 system 为 SHA-256 前 16 位索引，完整请求在本机验签。prior_half 指前序助手消息，half_instruction 指系统文本包含 0.5，has_default 指约束带默认值。变化率用对应 changed_n 作分母。saved_check 和 score_check 区分有无存档或评分复演|

[archive.py](archive.py) 与 [decisions.py](decisions.py) 实施公开联结和计数。[fits.py](fits.py) 仅在已存数值上重排。[probability.py](probability.py) 独立读取首答字段，再调用冻结请求构造、解析和评分函数交叉验证，禁止进入拟合路径。[core.py](core.py) 实施哈希与统计。[test_audit.py](test_audit.py) 只使用手工协议文本和标量，未造器件。
