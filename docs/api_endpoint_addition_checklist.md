# API Endpoint Addition Checklist

Use this checklist before adding any new `/api/*` endpoint.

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

## Required Outcome

The endpoint must be listed in exactly one bucket in
`docs/public_contract_manifest.json`. New post-freeze endpoints are not frozen
unless a separate maintainer decision explicitly promotes them.
