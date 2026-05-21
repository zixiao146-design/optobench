# Candidate API Decision Matrix

This matrix records the rc9 promotion review outcome for frozen, candidate-stable,
preview, maintainer-governance, and non-contract surfaces. It does not promote
any endpoint into the frozen v1.0 contract. PyPI publication does not imply promotion.

| Surface / endpoint / command | Current classification | Current decision | Reason | Fixture status | Docs status | Promotion blocker | Next action |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `optical-spec` console script | frozen | remain frozen | Existing v1.0 frozen CLI entrypoint | public-contract fixture | documented | none for current scope | keep compatibility guard |
| documented CLI commands | frozen | remain frozen | Maintainer-approved CLI surface | public-contract fixture | documented | frozen changes need approval | keep compatibility guard |
| core schema public fields | frozen | remain frozen | Stable schema contract fields | public-contract fixture | documented | frozen changes need approval | keep compatibility guard |
| adapter registry names | frozen | remain frozen | Adapter names are public routing identifiers | public-contract fixture | documented | frozen changes need approval | keep compatibility guard |
| `adapter-list --json` top-level shape | frozen | remain frozen | CLI shape is covered by compatibility fixtures | public-contract fixture | documented | frozen changes need approval | keep compatibility guard |
| `workflow-plan --json` top-level shape | frozen | remain frozen | Workflow output top-level keys are frozen | public-contract fixture | documented | frozen changes need approval | keep compatibility guard |
| API contract version `0.1` | candidate-stable | remain candidate-stable | Frontend-readiness API version, not full v1.0 frozen API | API fixtures | documented | needs explicit v1.0 API promotion decision | continue monitoring |
| `/api/health` | candidate-stable | future promotion candidate | Small core local health surface | API fixture | documented | maintainer approval and v1.0 impact review | keep candidate-stable |
| `/api/version` | candidate-stable | future promotion candidate | Version/status surface is stable but still API v0.1 | API fixture | documented | api_contract_version decision | keep candidate-stable |
| `/api/adapters` | candidate-stable | future promotion candidate | Mirrors adapter registry and CLI adapter-list | API fixture | documented | backwards compatibility review | keep candidate-stable |
| `/api/schema` | candidate-stable | future promotion candidate | Mirrors schema public fields | API fixture | documented | schema compatibility review | keep candidate-stable |
| `/api/parse` | candidate-stable | remain candidate-stable | Core local API but request/response may still evolve | API fixture | documented | request/response freeze review | keep candidate-stable |
| `/api/validate` | candidate-stable | remain candidate-stable | Core local API but diagnostic details may evolve | API fixture | documented | diagnostic compatibility review | keep candidate-stable |
| `/api/workflow-plan` | candidate-stable | future promotion candidate | Mirrors CLI workflow plan top-level shape | API fixture | documented | nested preview fields may evolve | keep candidate-stable |
| `/api/adapter-preview` | candidate-stable | remain candidate-stable | Preview artifact metadata may evolve | API fixture | documented | preview detail stability | keep candidate-stable |
| `/api/examples` | candidate-stable | remain candidate-stable | Example catalog can grow | API fixture | documented | catalog shape/versioning review | keep candidate-stable |
| `/api/examples/{example_id}` | candidate-stable | remain candidate-stable | Example payload details can evolve | API fixture | documented | payload compatibility review | keep candidate-stable |
| `/api/examples/{example_id}/agent-trace` | candidate-stable | remain candidate-stable | Agent trace details are not frozen | API fixture | documented | trace implementation details | keep candidate-stable |
| `/api/agent-trace` | candidate-stable | remain candidate-stable | Local deterministic trace but implementation can evolve | API fixture | documented | trace compatibility review | keep candidate-stable |
| `/api/agent-session` | candidate-stable | remain candidate-stable | Aggregated local session response can evolve | API fixture | documented | response breadth and frontend handoff review | keep candidate-stable |
| `/api/validation-evidence` | preview | remain preview | Evidence summary can evolve with backend validation records | API fixture | documented | evidence model still evolving | keep preview |
| `/api/readiness` | preview | remain preview | Readiness state tracks release process | API fixture | documented | release governance drift risk | keep preview |
| `/api/backend-validation-maturity` | preview | remain preview | Maturity model can evolve before v1.0 | API fixture | documented | validation taxonomy review | keep preview |
| `/api/design-case-cross-checks` | preview | remain preview | Design case coverage can expand | API fixture | documented | benchmark taxonomy still evolving | keep preview |
| `/api/application-domain-benchmarks` | preview | remain preview | Application benchmark catalog can evolve | API fixture | documented | benchmark versioning review | keep preview |
| `/api/application-domain-benchmark-results` | preview | remain preview | Benchmark results are evidence, not frozen API | API fixture | documented | result history/versioning review | keep preview |
| `/api/application-domain-benchmarks/{scenario_id}/evaluate` | preview | remain preview | Evaluation diagnostics can evolve | API fixture | documented | scenario compatibility review | keep preview |
| `/api/application-domain-benchmarks/{scenario_id}` | preview | remain preview | Scenario payloads can evolve | API fixture | documented | scenario schema review | keep preview |
| `/api/application-domains` | preview | remain preview | Domain registry can grow | API fixture | documented | registry versioning review | keep preview |
| `/api/application-domains/match` | preview | remain preview | Matching diagnostics can evolve | API fixture | documented | diagnostic stability review | keep preview |
| `/api/application-domain-cross-checks` | preview | remain preview | Cross-check evidence can evolve | API fixture | documented | evidence taxonomy review | keep preview |
| `/api/application-domains/{domain_id}/cross-check` | preview | remain preview | Domain-specific diagnostics can evolve | API fixture | documented | diagnostic compatibility review | keep preview |
| `/api/application-domains/{domain_id}` | preview | remain preview | Domain records can evolve | API fixture | documented | registry versioning review | keep preview |
| `/api/adapter-native-golden-coverage` | preview | remain preview | Adapter-native golden coverage is preview metadata | API fixture | documented | adapter evidence versioning review | keep preview |
| `/api/optics/thin-film` | preview | remain preview | Calculator is design-assist preview | API fixture | documented | analytic reference expansion | keep preview |
| `/api/optics/thin-film-spectrum` | preview | remain preview | Calculator is design-assist preview | API fixture | documented | analytic reference expansion | keep preview |
| `/api/optics/quarter-wave-ar` | preview | remain preview | Calculator is design-assist preview | API fixture | documented | analytic reference expansion | keep preview |
| `/api/optics/paraxial-lens` | preview | remain preview | Calculator is design-assist preview | API fixture | documented | analytic reference expansion | keep preview |
| `/api/optics/paraxial-system` | preview | remain preview | Calculator is design-assist preview | API fixture | documented | analytic reference expansion | keep preview |
| `/api/optics/two-lens-relay` | preview | remain preview | Calculator is design-assist preview | API fixture | documented | analytic reference expansion | keep preview |
| `/api/optics/gaussian-beam` | preview | remain preview | Calculator is design-assist preview | API fixture | documented | analytic reference expansion | keep preview |
| `/api/optics/gaussian-beam-series` | preview | remain preview | Calculator is design-assist preview | API fixture | documented | analytic reference expansion | keep preview |
| `/api/optics/gaussian-beam-focus` | preview | remain preview | Calculator is design-assist preview | API fixture | documented | analytic reference expansion | keep preview |
| `/api/optics/fiber-coupling` | preview | remain preview | Calculator is sanity-checked preview only | API fixture | documented | no production-grade validation | keep preview |
| `/api/optics/polarization-jones` | preview | remain preview | Calculator is sanity-checked preview only | API fixture | documented | no production-grade validation | keep preview |
| `/api/optics/waveguide-estimate` | preview | remain preview | Calculator is design-assist preview | API fixture | documented | analytic reference expansion | keep preview |
| `/api/optics/waveguide-sweep` | preview | remain preview | Calculator is design-assist preview | API fixture | documented | analytic reference expansion | keep preview |
| `/api/optics/waveguide-single-mode-range` | preview | remain preview | Calculator is design-assist preview | API fixture | documented | analytic reference expansion | keep preview |
| `/api/materials` | preview | remain preview | Material catalog is preview/design-assist | API fixture | documented | provenance and production-data limits | keep preview |
| `/api/materials/suggest` | preview | remain preview | Material suggestions are preview/design-assist | API fixture | documented | provenance and production-data limits | keep preview |
| `/api/materials/diagnose` | preview | remain preview | Diagnostics can evolve with material policy | API fixture | documented | provenance taxonomy review | keep preview |
| `/api/materials/{material_id}` | preview | remain preview | Material records can evolve | API fixture | documented | provenance and versioning review | keep preview |
| `/api/design-requirements` | preview | remain preview | Template catalog can evolve | API fixture | documented | template versioning review | keep preview |
| `/api/design-requirements/match` | preview | remain preview | Matching diagnostics can evolve | API fixture | documented | diagnostic compatibility review | keep preview |
| `/api/design-requirements/{template_id}` | preview | remain preview | Template payloads can evolve | API fixture | documented | template versioning review | keep preview |
| `/api/optical-language/infer` | preview | remain preview | Inference is deterministic preview metadata | API fixture | documented | source/monitor taxonomy review | keep preview |
| `/api/optical-language/diagnose` | preview | remain preview | Diagnostics can evolve | API fixture | documented | taxonomy compatibility review | keep preview |
| `/api/optical-language/observables/diagnose` | preview | remain preview | Observable diagnostics are preview metadata | API fixture | documented | taxonomy compatibility review | keep preview |
| `/api/optical-language/adapter-mapping` | preview | remain preview | Adapter mapping is preview/design-assist | API fixture | documented | adapter taxonomy review | keep preview |
| `/api/tool-capabilities` | maintainer-governance | remain governance | Maintainer-facing capability inventory | API fixture | documented | governance model evolves | keep governance |
| `/api/backend-capability-report` | maintainer-governance | remain governance | Release-governance capability report | API fixture | documented | governance model evolves | keep governance |
| `/api/backend-evidence-summary` | maintainer-governance | remain governance | Maintainer evidence summary, stable enough for review but not frozen | API fixture | documented | governance/evidence model evolves | keep governance |
| generated adapter internals | non-contract | remain non-contract | Implementation details | no fixture | documented | not public API | keep non-contract |
| raw solver artifacts | non-contract | remain non-contract | Historical/generated artifacts are not API | no fixture | documented | not public API | keep non-contract |
| optional solver execution output details | non-contract | remain non-contract | Manual opt-in outputs may differ by solver/profile | no fixture | documented | not public API | keep non-contract |
| frontend layout | non-contract | remain non-contract | Frontend UI is not frozen public contract | no fixture | documented | frontend may evolve | keep non-contract |
