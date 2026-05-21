# CI 安全策略

## 目的

CI 用于发现回归，而不是把 review automation 变成 release、publication、solver
execution 或 tag-management automation。

## Automatic CI

Automatic CI 可以运行 tests、builds、smoke checks、docs checks、API fixture checks
和 compatibility guards。Automatic CI must not:

- upload TestPyPI or PyPI packages
- create or move git tags
- create or modify GitHub releases
- run optional solver benchmarks
- set `OSA_RUN_OPTIONAL_*_VALIDATION=1`
- call external LLM providers by default

## Manual Workflows

Manual workflows 可以用于 release dry-runs、deterministic benchmark reports、
TestPyPI Trusted Publishing 或历史 prerelease helper。只要它们可能影响 publication
或 release state，就必须要求 explicit inputs 或 maintainer approval。

Trusted Publishing workflows remain manual-only。TestPyPI 与 PyPI publication
是 separately approved decisions，不会因为 CI 通过而自动授权。

## Failure Handling

GitHub Actions failures should be handled by fixing CI, tests, docs, or scripts。
不要通过削弱 no-upload、no-solver、no-tag 或 no-release 边界来绕过 gates。

未来 PyPI 或 v1.0 决策前应运行 `python scripts/audit_ci_workflows.py`。

运行 `python scripts/check_ci_coverage_status.py` 可验证当前 coverage status
manifest 仍符合 rc9 decision：automatic CI 保持 ubuntu-latest / Python 3.11，
Windows remains deferred，optional solver CI is not enabled，upload/tag/release
action 不属于 default。

CI coverage decision matrix、Python version support policy、platform support
policy 和 CI matrix expansion plan 只是 documentation gates；它们不扩展实际
GitHub Actions matrix。
