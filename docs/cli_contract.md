# CLI Contract

Version scope: current package version `0.9.0rc9`. The `v0.9.0rc9` tag and
GitHub prerelease were manually created and verified by the maintainer. PyPI
remains unpublished, TestPyPI contains the `0.9.0rc6.dev0` development package,
and TestPyPI/PyPI uploads remain not approved.

The `optical-spec` console script is the supported command-line entry point:

```toml
[project.scripts]
optical-spec = "optical_spec_agent.cli.main:app"
```

## Supported command list

| Command | Purpose | Stability |
|---|---|---|
| `parse` | Parse natural language into an `OpticalSpec` JSON document. | Public |
| `validate` | Validate an existing spec JSON file. | Public |
| `schema` | Export the `OpticalSpec` JSON Schema. | Public |
| `example` | Run built-in examples. | Public demo utility |
| `meep-generate` | Generate Meep Python input from a validated spec. | Research-preview |
| `meep-check` | Check whether Meep is importable locally. | Local/manual utility |
| `meep-run` | Run an existing generated Meep script explicitly. | Optional local harness |
| `adapter-list` | List registered solver-input adapters. | Public |
| `adapter-generate` | Generate solver-native input scaffolds through the adapter registry. | Public scaffold interface |
| `diagnose` | Generate post-hoc diagnostics for a spec and optional Meep artifacts. | Preview diagnostics |
| `llm-eval` | Run deterministic mock-provider LLM parser evaluation cases. | Evaluation utility |
| `workflow-plan` | Plan a synchronous local workflow. | Preview workflow |
| `workflow-run` | Run a synchronous local workflow and write `workflow_run.json`. | Preview workflow |
| `workflow-replay` | Replay an existing workflow run with deterministic local settings. | Preview workflow |
| `workflow-report` | Render workflow artifacts as Markdown or JSON. | Preview workflow |
| `solver-runtime` | Detect local solver runtimes without running solver jobs. | Preview runtime detection |
| `gmsh-smoke` | Run Gmsh smoke dry-run/mock, or a gated manual live smoke. | Manual/local smoke gate |
| `requirement-intake` | Parse optical design requirements into draft fields, questions, and local grounding. | Preview intake |
| `requirement-review` | Merge user answers into a review-only draft `OpticalSpec` JSON export. | Preview draft review |
| `material-validate` | Validate user-supplied material JSON/CSV/text as user-must-verify data. | Preview material intake |
| `rag-search` | Search the local lexical grounding index. | Preview local RAG |
| `llm-providers` | List external LLM provider scaffold metadata without returning secrets. | Preview provider metadata |

## Stable arguments and options

- `parse TEXT` supports `--output`, `--json`, `--parser`, `--llm-provider`,
  `--llm-model`, `--llm-temperature`, `--no-llm-repair`, `--no-llm-fallback`,
  `--show-parser-report`, and `--parser-report-output`.
- `validate PATH` takes a spec JSON path.
- `schema` supports `--output`.
- `adapter-list` supports `--json`.
- `adapter-generate PATH` supports `--tool`, `--output`, `--json`, `--strict`,
  and adapter-specific options such as `--mesh` where documented by help text.
- `workflow-plan TEXT` supports `--parser`, `--llm-provider`, `--tool`,
  `--output`, and `--json`.
- `workflow-run TEXT` supports parser/tool selection, `--output-dir`,
  `--no-execute`, `--execute-meep`, diagnostics flags, strictness flags, and
  `--json`.
- `solver-runtime` supports `--json`.
- `gmsh-smoke` supports `--dry-run`, `--mock`, `--live`,
  `--i-understand-this-runs-local-solver`, `--output-dir`, and `--json`.
- `requirement-intake --text TEXT` supports `--language-hint`,
  `--material-source-mode`, `--application-hint`, `--top-k-context`,
  `--use-external-llm`, `--no-rag`, and `--json`.
- `requirement-review --intake-file PATH --answers-file PATH` supports
  `--target-adapter`, `--output`, and `--json`.
- `material-validate --file PATH` supports `--format` and `--json`.
- `rag-search --query TEXT` supports `--top-k` and `--json`.
- `llm-providers` supports `--json`.

The help text is the source of truth for incidental wording. Contract tests
assert stable fragments rather than full rich-formatted help snapshots.

## Output expectations

- `--json` output must be parseable JSON and must not include rich console text.
- `schema --output` writes JSON Schema to the requested path.
- `parse --output` writes an `OpticalSpec` JSON file.
- `adapter-list --json` returns a top-level object with an `adapters` array.
- `workflow-plan --json` returns a `workflow_plan.v0.9` compatible object.
- `requirement-intake --json` returns draft intake fields, safety flags, local
  context, and optional warnings; `external_llm_called=false` by default.
- `requirement-review --json` returns a review-only draft `OpticalSpec`,
  validation preview warnings, provenance, conflicts, unmapped answers, and
  safety flags. It does not run solvers, call external LLMs, upload, or create
  tag/release actions.
- `solver-runtime --json` returns local Gmsh, Meep, MPB, and Elmer detection
  metadata with `default_solver_execution_enabled=false`.
- `gmsh-smoke --dry-run --json` writes a minimal `.geo` preview and evidence
  metadata without running Gmsh. `gmsh-smoke --mock --json` returns mocked mesh
  stats without running Gmsh. Live mode requires explicit env gates and
  `--i-understand-this-runs-local-solver`.
- `material-validate --json` returns user-material validation records,
  warnings, and `user_must_verify=true`.
- `rag-search --json` returns local lexical contexts; it is not a correctness
  proof.
- `llm-providers --json` returns provider metadata and never returns API keys.
- Workflow commands write artifacts under the requested output directory.

## Research-preview commands

`meep-generate`, `meep-run`, `diagnose`, and `workflow-*` are engineering aids.
They do not imply production-grade physical validation or a formal convergence
proof. `adapter-generate` outputs for MPB, Gmsh, Elmer, and Optiland are
MVP/scaffold outputs unless separately validated.

## Default offline behavior

Default CLI paths must not require external LLM providers or external solvers.
The mock LLM provider is deterministic and local. External solver execution is
manual and explicit, currently only through `meep-run` or external commands run
by the user.
Requirement intake, user material validation, local RAG search, and provider
metadata listing are local preview commands. They do not run solvers, upload
packages, create tags/releases, or call external LLMs by default.

## Offline examples

```bash
optical-spec --help
optical-spec schema --output outputs/schema.json
optical-spec validate examples/specs/minimal_nanoparticle.json
optical-spec parse examples/specs/minimal_nanoparticle.json --json
optical-spec adapter-list --json
optical-spec workflow-plan examples/workflows/local_preview_request.json --json
optical-spec requirement-intake --text "Design a Si waveguide at 1550 nm with Meep FDTD" --json
optical-spec material-validate --file examples/api/user_material_validate_request.json --json
optical-spec rag-search --query "Si waveguide 1550 nm" --json
optical-spec llm-providers --json
```

The JSON example fixtures are documented in `examples/README.md` and tested by
`tests/test_documented_examples.py`. They do not require network access,
external solvers, or external LLM providers.
Gmsh smoke evidence is local solver smoke evidence only, not production
validation, formal convergence proof, or optical correctness proof.
