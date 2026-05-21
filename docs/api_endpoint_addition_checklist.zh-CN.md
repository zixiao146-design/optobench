# API Endpoint 新增 Checklist

新增任何 `/api/*` endpoint 前使用本 checklist。

- Endpoint path:
- Method:
- Request model:
- Response model:
- Classification bucket:
- Docs page:
- Fixture path:
- Safety flags:
- No solver execution by default:
- No upload/tag/release behavior:
- No production-grade claim:
- No formal convergence proof claim:
- No optical correctness claim:
- Public contract impact:
- API version impact:
- Maintainer approval needed? yes/no:
- Tests added:
- Smoke coverage added? yes/no:

## 必需结果

该 endpoint 必须只出现在 `docs/public_contract_manifest.json` 的一个 bucket
中。冻结之后新增 endpoint 不会自动进入 frozen，除非有单独 maintainer
decision 明确 promotion。
