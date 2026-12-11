# 独立真实芯片数据可行性审查

本次从 R1 已验收提交 `f14c3206cd1b5eb27e495154dfeb7a3e12c9d9c4` 启动。本地分支 `optobench-real-chip-feasibility`。1 片新来源的 LiTaO₃ 芯片产生 208 个可复现功率开局，入组 0 窗。检索、真值审查和参评者可见性有各自的分母。[中文报告](report.md) · [11 项候选及待补原件](candidates.csv) · [R1 收据](results/receipt.json)

## 在这台 Mac 复核

在本工作树根目录复制以下一行。它使用已验收环境与本次保存在本机的只读原件，在临时目录从源数组重建 208 份开局、逐项检查输入哈希、重新运行 R1 入组并比较原始收据；无需联网。

```sh
OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 ../optobench-microring-real-chips-r1/.venv-real/bin/python -m evaluations.real_chip_feasibility.review
```

来源缓存为 `.optobench-real-chips/feasibility/raw/`。本机裁判清单、全部逐窗测量和原始排除收据位于 `.optobench-real-chips/feasibility/screen-final/{packet,intake}/`，输入哈希为同级 `input-hashes.json`。随机匿名编号单独存于缓存根下 `private-ids.json`。正式入组为零，R1 的 `binding.json` 中正式 inputs 与 targets 均为空。提交中的 `audit.json` 仍保存了全部 208 个送审匿名输入的哈希、去编号全开局摘要和私有文件指纹。[可核对的指纹](results/audit.json)

## 从其他检出复现

依赖使用项目锁定的 Python 3.13 研究环境；机器还需要能读取 RAR 的 `bsdtar`（macOS 自带）。`--fetch` 只下载清单中缺少的源文件。已有原件校验失败会报错，避免用新文件覆盖原件。无原匿名编号册时，复评会生成临时新编号，核对每个去编号的客观观测、排除原因与科学计数；原收据的逐字节核对须使用原编号册。

```sh
python3.13 -m venv .venv-real
. .venv-real/bin/activate
python -m pip install -r benchmarks/microring_v02/requirements.txt
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
python -m evaluations.real_chip_feasibility.resources --fetch
python -m evaluations.real_chip_feasibility.review
```

## 分步命令与实跑记录

在验收环境激活且位于仓库根目录时运行。新检查采用新目录以保留旧收据。下面三条命令对应本次 `screen-final` 的实跑；复跑时 `mktemp` 分配新的输出。

```sh
audit_root="$(mktemp -d)"
python -m evaluations.real_chip_feasibility.screen --out "$audit_root/screen"
python -m evaluations.microring_real_chips.checks.intake --manifest "$audit_root/screen/packet/manifest.json" --input-hashes > "$audit_root/input-hashes.json"
python -m evaluations.microring_real_chips.checks.intake --manifest "$audit_root/screen/packet/manifest.json" --out "$audit_root/bound" > "$audit_root/intake-receipt.json"
```

| 阶段 | 实际结果和退出码 | 下一条可执行命令 |
| --- | --- | --- |
| 现场及范围 | 核对 R1 提交并建独立工作树。提交 `2394004` 锁定历史九项与选窗规则，`39bdfed` 锁定原始成员，`0d76077` 锁定跨扫诊断 | `git show 39bdfed --stat` |
| 查档 | DataCite/Crossref 和论文/存档交叉检索，读取中央目录及成员。25 个文件均通过 SHA-256，退出 0 | `python -m evaluations.real_chip_feasibility.resources` |
| 坐标检查 | 第一次整扫检查因 laser2 非单调退出 1，尚未计算谷位。按原始坐标核出 251 个回退步，在 `b881017` 登记单调段纳入办法；随后全体 208 窗开局重建退出 0 | `python -m evaluations.real_chip_feasibility.screen --out "$audit_root/screen"` |
| 物理审查与入组 | R1 两条 intake 命令退出 0，208 窗、1 片、1 团队送审；4 类端点均 0。无需请求账本。 | `python -m evaluations.real_chip_feasibility.review` |
| 回归 | R1 intake 的 6 项、v0.1 单元 9 项均通过；v0.1 数值 smoke 为 8 题 × 3 预算 × 5 方法，专家门槛通过。退出均为 0 | `python -m unittest discover -s evaluations/microring_real_chips/tests -p test_intake.py -v` |
| 独立复核 | 从干净检出逐字节重建原编号的 208 份输入哈希、清单、排除收据和绑定。另用全新匿名编号复跑，公开测点逐值、分母和排除原因一致。两次退出 0；另用 CSV 独立计数核对 13 窗内的四格。[复核记录](results/verification.json) | `python -m evaluations.real_chip_feasibility.review` |
| 后续数据 | 独立证书仍缺；可按草稿索取同模低功率透射、独立反射/复扫、频标、光学分辨率和逐片映射。新原档另存并由具名人员核实后，建立新 prospective 清单 | `python -m evaluations.microring_real_chips.checks.intake --help` |

本机为 Apple M4 Max，macOS 26.6.2（25G83），Python 3.13.13，NumPy 2.4.4，SciPy 1.17.1，h5py 3.16.0。数值烟测命令为 `python benchmarks/microring/run.py --suite smoke --out .optobench-real-chips/feasibility/v01-smoke`。来源归档的许可证逐项列出；Wang、Chen 和 Xu 的开局点为原档的选点和翼部归一化派生数据，保留作者署名、原始数据定位与许可。[Wang 等](https://zenodo.org/records/10979503) · [Chen 等](https://zenodo.org/records/17478213) · [Xu 等](https://doi.org/10.6084/m9.figshare.31788541.v1) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
