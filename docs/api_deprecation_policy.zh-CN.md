# API Deprecation Policy

## Preview endpoints

Preview endpoints 可以在 v1.0 前变化或删除，但必须同步更新 docs、fixtures 和
classification records。变更仍必须保持默认不执行 solver、不 upload、不 tag、
不 release，并保持保守验证声明。

## Candidate-stable endpoints

Candidate-stable endpoints deprecate、rename 或语义变化时需要 migration note。
该 note 应说明：

- Replacement endpoint if available。
- Request/response differences。
- Fixture impact。
- API version impact。
- Release notes impact。

## Frozen endpoints

Frozen endpoints 必须遵循 breaking-change policy。不得 silent removal of frozen
surface。不兼容变更需要 explicit maintainer approval、migration guidance 和
release governance review。

## Maintainer-governance endpoints

Governance 和 evidence endpoints 面向 maintainer。它们可以随着 release
readiness 流程演进，但 classification 和 docs 必须保持最新。
