# v0.3 第三方参评协议

裁判为每题启动一个新的 stdin/stdout JSONL 客户端。所有往返均为 UTF-8，每行一个 JSON 对象。开局仅含匿名 case_id、预算、实际仪器的可见量、合法动作、价格、测点和留出位置。功率为归一化强度，模拟失谐与相位以 rad 表示，复场以 [Re, Im] 表示。第一版公开示例使用 Python 标准库，数学辅助函数与 v0.2 示例共用。命令见仓库 README。

1. 读取 type=start。instrument.aperture 区分 locked_scalar 和 local_spectrum，reference_link 为 known、shared、independent、static_linear 或实测 DUT_wings。相位约定为 exp(−iφ)。标量端口锁在共振点，标称单位参考的相位为零。
2. 可在第一步提交 {"type":"commit","order":[...]}。裁判检查整条序列的预算和合法性，返回 committed。其后可提前停止，已承诺的测量只能依序执行。
3. 发 measure，包含 action、p_under、expected.under/over（与该动作 x 同长），以及 holdout_expected.under/over（各含与留出轴同长的功率和相位数组）。公开预测在返回读数前记入轨迹。未知整圆相位可额外声明 phase_interval_rad。observation 返回 data、spent、remaining、cached。已购动作的重复请求免费返回同一帧。null 是掩膜值。
4. 发 stop，读 stopped。submit 给出 verdict（under/over/undetermined）、p_under、model（single_sufficient/mismatch/undetermined）、cost、按名称排序的已购证据 evidence 和留出轴上的 power、phase、field。双解可另附 alternatives 的 under/over 两条复场数组。field 是预先提名的主要预测，所有成功提交都参与场误差比较。accepted 确认累计成本。
5. 预算错误、动作非法、排序违约、预测或终端维度错误均返回 error/code/remaining，未授权读数不会进入响应。每条输入限 384 KiB，每步 40 秒，最多 32 条请求。第三方进程读到错误后可以在剩余预算内改正；断连、超过限制或未获 accepted 视为失败。每个封存会话都在私有绑定里锁定预算，独立 score 重新生成合法仪器帧，逐步核对原始响应后计算成绩。

已知开发示例可用 score --fixture paid 或 stop 重放，公开样例身份仅供裁判选题。正式第三方参评使用 interact --fixture sealed，由持有绑定的裁判随机配题并独立评分。运行时的数值参评者只接收题面和已经购买的观测。赛后分析表允许按层汇总，逐组差使用重新编码的标识。分片、映射、未来帧和可辨识标签存于裁判本机，公开题面和错误响应不含这些字段。

本地 subprocess 仅提供协议隔离。正式服务应把客户端部署在另一个账号、容器或主机，通过管道转发 JSONL，并只向裁判挂载绑定及只读原档。同一系统账号的文件权限允许其直接访问本地私有文件。跨方复评分发只读绑定需要裁判授权。
