# 来源与权限

原工作树的 .optobench-real-chips/r3 作为外部只读输入。使用系统沙箱禁止网络、向原工作树及 R3 文件写入。目录属主原有写权限保留，无 chmod。以下清单先按文件存在和摘要登记，行级完整性由复算再判定。

|来源|层级和用途|
|---|---|
|R3 results/sealed-numeric.csv.gz、development-numeric.csv.gz|完整数值评分行，含公开匿名 ID、支持集和原生决定。开发仅选常数|
|results/models.csv.gz、responses.jsonl.gz|完整评分行及正式任务首答内容、解析和摘要。前者含派生方法，后者不含 HTTP 请求全文|
|matrix 下 sealed、development 唯一版本目录|原压缩分片和配套 .sha，未舍入拟合、证据、裁判字段。封存含压力。开发分片登记哈希，不导出题面|
|wire|正式 intent、first、tool、completed 的 JSON 完整账本。逐请求验签|
|pilot、final-pilot、preflight、break-test|开发及预检账本，限定同名 JSON 和 development.json。中断演练单列。pilot-optional.py 只读旧代码|
|R3 freeze.json、verification.json、results/ledger.json、audit.json、pilot.json、final-pilot.json、independent.json|冻结承诺、摘要、开发运行索引和复算收据，只作交叉核对|
|R3 展示例、图、报告与卡片|解释与核对线索，不充当全量数据。代码用于还原协议和评分入口|

不查密钥、种子和外部身份，不跟随指向包外的链接。原始内存中的评分入参没有单独快照，按原代码和已存决定复演，不能由回复识别模型产生概率的内部原因。
