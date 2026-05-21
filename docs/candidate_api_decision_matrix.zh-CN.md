# Candidate API Decision Matrix

此矩阵记录 rc9 promotion review 对 frozen、candidate-stable、preview、
maintainer-governance 和 non-contract surfaces 的决定。本任务不把任何
endpoint 晋升到 frozen v1.0 contract。

| Surface / endpoint / command | Current classification | Current decision | Reason | Fixture status | Docs status | Promotion blocker | Next action |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `optical-spec` console script | frozen | remain frozen | 已批准的 v1.0 CLI entrypoint | public-contract fixture | documented | frozen changes need approval | keep compatibility guard |
| documented CLI commands | frozen | remain frozen | 已批准的 CLI surface | public-contract fixture | documented | frozen changes need approval | keep compatibility guard |
| core schema public fields | frozen | remain frozen | 稳定 schema contract fields | public-contract fixture | documented | frozen changes need approval | keep compatibility guard |
| adapter registry names | frozen | remain frozen | adapter names 是公共路由标识 | public-contract fixture | documented | frozen changes need approval | keep compatibility guard |
| `adapter-list --json` top-level shape | frozen | remain frozen | CLI shape 由 compatibility fixtures 守护 | public-contract fixture | documented | frozen changes need approval | keep compatibility guard |
| `workflow-plan --json` top-level shape | frozen | remain frozen | workflow 输出顶层 key 已冻结 | public-contract fixture | documented | frozen changes need approval | keep compatibility guard |
| API contract version `0.1` | candidate-stable | remain candidate-stable | frontend-readiness API version, not full v1.0 frozen API | API fixtures | documented | needs explicit v1.0 API promotion decision | continue monitoring |
| Local Agent API core endpoints | candidate-stable | remain candidate-stable / future promotion candidate | `/api/health`、`/api/version`、`/api/adapters`、`/api/schema`、`/api/parse`、`/api/validate`、`/api/workflow-plan`、`/api/adapter-preview`、`/api/examples`、`/api/agent-trace`、`/api/agent-session` 等核心本地 API 仍由 `api_contract_version` 0.1 管理 | API fixtures | documented | maintainer approval、v1.0 impact review、request/response compatibility review | keep candidate-stable |
| backend evidence summary | maintainer-governance | remain governance | maintainer-facing evidence，不是 user-facing frozen API | API fixture | documented | governance/evidence model evolves | keep governance |
| material/domain/calculator preview surfaces | preview | remain preview | materials、application domains 和 optics calculators 都是 preview/design-assist | API fixtures | documented | provenance、reference case、diagnostic compatibility review | keep preview |
| optical-language diagnostics | preview | remain preview | source/monitor/observable/adapter mapping 是 preview metadata | API fixtures | documented | taxonomy compatibility review | keep preview |
| optional solver governance surfaces | maintainer-governance / preview | remain governance / preview | optional solver evidence records 是治理证据，solver execution outputs 不属于 frozen API | API/docs fixtures | documented | rerun approvals and evidence policy | keep governance |
| generated adapter internals | non-contract | remain non-contract | implementation detail | no fixture | documented | not public API | keep non-contract |
| raw solver artifacts | non-contract | remain non-contract | generated/manual artifacts are not API | no fixture | documented | not public API | keep non-contract |
| frontend layout | non-contract | remain non-contract | frontend UI layout is not public API | no fixture | documented | frontend may evolve | keep non-contract |

Future promotion candidate 表示 future consideration only，not promoted now，
requires maintainer approval。PyPI publication does not imply promotion。
