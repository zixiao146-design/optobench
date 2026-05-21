# Runtime Compatibility Matrix

## Current package state

- Current public prerelease: v0.9.0rc8
- Current main development version: 0.9.0rc9.dev0
- PyPI: not published
- TestPyPI: only 0.9.0rc6.dev0 uploaded/verified
- PyPI publication approval: not granted
- TestPyPI upload for 0.9.0rc9.dev0: not performed

## Python compatibility

- Source of truth: `pyproject.toml` 中的 `requires-python`。
- 当前要求：`>=3.11`。
- 当前本地验证由 `python scripts/audit_runtime_environment.py` 记录正在使用的
  Python executable 和 Python version。
- Compatibility claims should stay limited to tested or CI-covered versions。
- 不应把一次本地验证扩展成未覆盖 Python 版本的承诺。

## Runtime dependency layers

| Layer | Scope | 默认 Python install? | Notes |
| --- | --- | --- | --- |
| Default Python install | `optical_spec_agent`、CLI、API modules、Pydantic/FastAPI/Typer/Rich/Uvicorn runtime dependencies | yes | 必须在没有 solver、frontend、proprietary solver 或 external LLM package 时可 import。 |
| Test/dev dependencies | pytest、httpx、build 和 local quality tooling | optional | 通过 extras 或 maintainer local environment 安装。 |
| API runtime dependencies | FastAPI/Uvicorn/Pydantic model and route support | yes | Local Agent API 仍按 public contract docs 分类为 candidate/preview。 |
| Frontend dependencies | `frontend/` 下的 React/Vite/Node packages | no | 独立 frontend environment，不是 Python package dependency。 |
| Optional solver environments | Gmsh、Meep、MPB、Optiland、Elmer paths | no | 仅 manual validation；default install 和 gates 不执行 solver。 |
| Optional solver profiles | `OSA_SOLVER_PYTHON` profiles，例如 `osa-solvers` | no | import/profile checks 和 optional micro-benchmarks 都需要 explicit approval。 |

## Default install guarantees

- No external solver required。
- No external LLM required。
- No proprietary solver required。
- No frontend build required。
- No solver execution by default。
- 即使未来 PyPI publication 获批，也不代表 solver availability。

## Optional environments

- `osa-solvers` profile：可选 solver Python profile，只用于明确批准的 readiness
  checks 或 optional micro-benchmarks。
- Frontend Node/Vite environment：与 Python package 分离，默认不安装。
- Optional solver micro-benchmark environments：manual、one-solver-at-a-time、
  approval-gated paths。
- Elmer：deferred and not Level 3。

## Current recommendation

Use this matrix for future PyPI and v1.0 decision review。Do not publish PyPI yet。
Runtime compatibility evidence 不代表 production-grade physical
validation、production-grade solver validation、formal convergence proof 或
optical correctness。
