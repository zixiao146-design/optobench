# R3.1 事后审计约定

R3 已发表。下述比较全部为事后分析，包括预先见过的核对线索。基线 b320efcc4a5e8be33ae4c9cc8e6c31a22634e972，冻结祖先 2d3fcc6dad894fd9d42d6f0723be3421c10c9e9c。离线，只读，不调用推理、不采样、不拟合、不调参、不改分。原版 independent 已先行通过。

## 输入承诺

[inputs.json](inputs.json) 的 SHA-256 为 03d538b0f7024f9d2385415ea9df9c9c60ec32dfc6ca3a7de728e23de7dd1644，逐源哈希全文附后。R3 公开 94 项按 verification.json 另核。目录摘要按路径排序，逐文件拼 UTF-8 相对路径、制表符、原字节 SHA-256 小写十六进制和换行再取 SHA-256。文件范围见[来源](sources.md)。

## 分母与表格

1. 按组 ID 配对。核实冻结分组、排程、行序、重复及遗漏。主表为前 1200 个封存器件 M1-49、无变体、正式首次终答。压力四域各 120 另列，5000 数值组包含主组。开发、初答、复问、重扫、衍生产物不增加独立组。三家族去顺序，拒绝重复、缺失及非法词。合法空集即集合弃答，另记方向 na 和无字段。频次表、常数表、四格表分开严格集合相等与 R3 接受证据不足时的合法空集。七常数全列，开发 M1-49 众数独立选，平局取字典序首项。封存最大频数仅作描述。按唯一、近等价、其余不足拆分。
2. 形态、失配报警、生成家族命名、支持集精确匹配分别计数。真单模原生方向按充分答对方向、不足保留双解，按参考拆分，旧功率接口另记。多解表报两法四格、集合大小、漏项与增项、严格二元精确率和召回，含三选另计。无联合择优。区间用 20000 次器件配对百分位重抽，种子 310031。先聚合每组联合结果，对联合频数作多项重抽，与整组放回抽样等价。Q-C 对七常数报告双侧精确 McNemar 与 Holm 校正，95% 区间为逐比较；其余探索性。跨零不推断等效。
3. B6 按原全精度三家族 BIC 及原保留窗复核，逐排除项记录拟合项、复杂度项、总差、收敛和缺项、原赢家固定时是否跨线。消融仅移除复杂度项，三家族重排重选，报告候选救回、误加、移除、器件整集得失、分层和跨计划结果，支持集随计划重算。真单模与唯一或非唯一层交叠。主例 963c437f2d3f28b961e2，对照取主组真单模、支持恰为单模及背散射、全收敛且 B6 严格命中者按公开 ID 排序首例。若无则放宽全收敛并标注。
4. 概率链表逐请求核对实际约束、原文、原解析、存档、评分输入复演与评分列。区分旧新字段、缺项、非法、截断、未知，不补写。开发、预检、D0、旧版、压力、低思考及变体分列。人工边界只测解析。80 组复问与换序分别配对，四项指形态、适用性、集合、原生方向。报告变化、严格正确性得失与两种扰动差。只提出后续最小对照。
5. 输出分母 CSV、只读来源验签与稳定产物 verification.json、测试、中文报告、命令及阶段记录。缺档标明可复核上限。干净检出再次跑公开复算与审计，核对哈希，拒绝归档原题、密钥、私有映射及原始账本。

## 输入 SHA-256 明细

```json
{
  "private": {
    "break-test": {
      "files": 2,
      "sha256": "42d84f377c7dbf2cf9748640ed0578be7f7eddc4c3b351cea54d5050506cffad"
    },
    "development": {
      "files": 4000,
      "sha256": "e3bf04ec5ced78608bc9a6f73d3dcb53e7960af1b87bcb337ebd7fe7e2f51a40"
    },
    "final-pilot": {
      "files": 150,
      "sha256": "d4c71a2e5bc3e383f47d7503a804620a68bb76f5148c21b62706ca11e38bb1ed"
    },
    "pilot": {
      "files": 267,
      "sha256": "b9f49995ae9ed25515f1b4e44f2e71725a5e29a2d49d6cf66d795773a69dede5"
    },
    "pilot-optional.py": {
      "files": 1,
      "sha256": "51d2445d727f053e0ab355e595bceb7d6d82bab31420ed1db79afbcf0e497ef3"
    },
    "preflight": {
      "files": 6,
      "sha256": "aead83453df394b25c1667109697c59127fbdcfa80ff220c507bc90bac16ee09"
    },
    "sealed": {
      "files": 10960,
      "sha256": "0221328f67018b7b06358f4c86ca99328a711e5910384a7a79525713ab05b992"
    },
    "wire": {
      "files": 33960,
      "sha256": "5156ce7e4c10d38f0e990fbd949c87adab0eba4201038a42e85c1e6231e87c00"
    }
  },
  "public": {
    "freeze.json": "243cdd80b2517ebe81b76a4dd04a6f27cb282aaa6d580ea5b378b4795d7bf46c",
    "results/audit.json": "ffc0c52311317591beab137c517598383f1cf7ccb772b41372a76b4056e72b17",
    "results/development-numeric.csv.gz": "0188926748b052ce3659dccc8a1be5544f677cb52c3a56a05e3fd2d61720ec0c",
    "results/final-pilot.json": "efbb30440be5dc139ab2a024202e40ba464b1f09b124aee42506be8d02e5de9c",
    "results/independent.json": "395655da036c9fb93989aef2a3cc7ee0e668e27fe0a2301647be8a7ca42e9e6b",
    "results/ledger.json": "ce823211af97f0404b8e7c195dab14825b7d8343ae0d7c8cfafa9ac79f608c4f",
    "results/models.csv.gz": "c7b9f4b40816d59fe22bd5c6cb1448fb810013c0e9cdfe1ea5afdbf8205db7f0",
    "results/pilot.json": "374f582a05223d63d817a9a7973844569dd75c489e647d7e54d0d0aea4aec700",
    "results/responses.jsonl.gz": "c081bc5b155ce6d1d875c1798f8de6bc2e51dc784fb1a802a4d73eba0a65d36c",
    "results/sealed-numeric.csv.gz": "0faa844e1afb2f304f9200c964bb1e75a31f725a2083f2d53684c6ad583dd159",
    "verification.json": "86c5bb453db1dfbc0eaf214b71ddd03beb821ce78d312123ac5e37aea8269180"
  }
}
```
