# Clean Install Matrix

Current scope: `0.9.0rc9.dev0` on `main`. PyPI remains unpublished, TestPyPI
upload for `0.9.0rc9.dev0` is not approved, and no tag/release is authorized.

| Install path | Command | Expected result | Requires solver? | Requires frontend? | Requires network? | Publication implication | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Source checkout editable install | `python -m pip install -e ".[test]"` | Package imports, tests can run, `optical-spec --help` works | no | no | may need package index access for dependencies | none | Development smoke only; no upload. |
| Wheel install | `python -m pip install dist/optical_spec_agent-0.9.0rc9.dev0-py3-none-any.whl` | Package imports as `0.9.0rc9.dev0`, CLI help works, `adapter-list --json` works | no | no | may need package index access for dependencies | none | Built locally; does not publish. |
| sdist install | `python -m pip install dist/optical_spec_agent-0.9.0rc9.dev0.tar.gz` | Package imports as `0.9.0rc9.dev0`, CLI help works | no | no | may need package index access for build/runtime dependencies | none | Built locally; does not publish. |
| API import smoke | `python scripts/audit_runtime_environment.py` | Runtime imports available and package version matches | no | no | no | none | Does not start a network service. |
| CLI smoke | `optical-spec --help` and `optical-spec adapter-list --json` | CLI is callable and adapter registry shape is available | no | no | no | none | Does not execute solvers. |
| Examples smoke | `optical-spec validate`, `parse`, and `workflow-plan` on local fixtures | Offline examples pass | no | no | no | none | No external LLM required by default. |
| Frontend local dev separate | `cd frontend && npm install && npm run dev` | Local frontend development environment | no | yes | may need package index access | none | Separate from Python package install. |
| Optional solver env separate | `OSA_SOLVER_PYTHON=<path> ...` | Only approved readiness or optional micro-benchmark paths run | yes, only when approved | no | environment-specific | none | Never part of default install or smoke. |

## Matrix audit

Run the local wheel/sdist clean install matrix before any future PyPI or v1.0
decision:

```bash
OSA_CLEAN_INSTALL_BASE=/tmp/osa-clean-install-matrix ./scripts/audit_clean_install_matrix.sh
```

The audit builds local artifacts, installs the wheel and sdist in temporary
venvs, checks version import and CLI smoke, and prints `CLEAN INSTALL MATRIX
PASSED`.

Clean Python install should not run solvers. Wheel/sdist smoke should not run
solvers. The frontend is separate. PyPI publication remains deferred, and the
latest TestPyPI upload is not approved.

Clean install evidence is currently local/manual. The CI coverage decision
matrix (`docs/ci_coverage_decision_matrix.md`) treats adding the clean install
matrix to automatic CI as a future candidate only, not an approved workflow
expansion.
