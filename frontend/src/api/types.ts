export interface SafetyFlags {
  external_solver_executed: boolean;
  external_llm_required: boolean;
  proprietary_solver_required: boolean;
  production_grade_validation_claimed: boolean;
  formal_convergence_proof_claimed: boolean;
}

export interface ApiDiagnostic {
  errors: string[];
  warnings: string[];
  missing_fields: string[];
  assumptions: string[];
  limitations: string[];
  details: Record<string, unknown>;
}

export interface ApiResponseBase extends SafetyFlags {
  api_contract_version: string;
  status: string;
  diagnostics: ApiDiagnostic;
  recommended_next_actions: string[];
}

export interface HealthResponse extends ApiResponseBase {
  service: string;
}

export interface VersionResponse extends ApiResponseBase {
  package_version: string;
  current_public_prerelease: string;
  main_development_version: string;
  pypi_published: boolean;
  testpypi_verified: boolean;
  testpypi_verified_version: string;
}

export interface AdapterSummary {
  tool_name: string;
  display_name: string;
  solver_family: string;
  current_status: string;
  maturity_level: string;
  evidence?: string | null;
  external_solver_required_by_default: boolean;
  production_grade_validation_claimed: boolean;
  formal_convergence_proof_claimed: boolean;
  limitations: string[];
}

export interface AdaptersResponse extends ApiResponseBase {
  adapters: AdapterSummary[];
}

export interface SchemaResponse extends ApiResponseBase {
  schema_name: string;
  schema: Record<string, unknown>;
}

export interface ParseRequest {
  text: string;
  task_id?: string;
  parser?: "heuristic" | "rule";
  json?: boolean;
}

export interface ParseResponse extends ApiResponseBase {
  parser: string;
  spec: Record<string, unknown>;
  summary: string;
}

export interface ValidateRequest {
  spec?: Record<string, unknown>;
  path?: string;
}

export interface ValidateResponse extends ApiResponseBase {
  valid: boolean;
}

export interface WorkflowPlanRequest extends ValidateRequest {
  text?: string;
  parser?: "heuristic" | "rule";
  tool?: string;
}

export interface WorkflowPlanResponse extends ApiResponseBase {
  workflow_plan: Record<string, unknown>;
  public_top_level_keys: string[];
}

export interface AdapterPreviewRequest extends ValidateRequest {
  tool: string;
}

export interface AdapterPreviewResponse extends ApiResponseBase {
  tool: string;
  display_name: string;
  output_language: string;
  output_extension: string;
  preview_content: string;
  artifact_summary: Record<string, unknown>;
}

export interface ValidationEvidenceItem {
  tool_name: string;
  display_name: string;
  maturity_level: string;
  evidence?: string | null;
  status_note: string;
  production_grade_validation_claimed: boolean;
  formal_convergence_proof_claimed: boolean;
}

export interface ValidationEvidenceResponse extends ApiResponseBase {
  validation_evidence: ValidationEvidenceItem[];
}

export interface ReadinessResponse extends ApiResponseBase {
  current_public_prerelease: string;
  main_development_version: string;
  testpypi: Record<string, unknown>;
  pypi: Record<string, unknown>;
  public_contract_freeze: Record<string, unknown>;
  adapter_maturity: Record<string, string>;
  v1_0_0_released: boolean;
}

export interface RefractiveIndexModel {
  kind: string;
  n?: number | null;
  k?: number | null;
  wavelength_nm?: number | null;
}

export interface MaterialSummary {
  material_id: string;
  display_name: string;
  aliases: string[];
  category: string;
  common_use: string[];
  optical_role: string;
  production_grade: boolean;
  validation_level: string;
  source_note: string;
}

export interface MaterialDetail extends MaterialSummary {
  wavelength_range_nm?: [number, number] | null;
  refractive_index_model: RefractiveIndexModel;
  notes: string[];
}

export interface MaterialsResponse extends ApiResponseBase {
  materials: MaterialSummary[];
  catalog_status: string;
  catalog_note: string;
}

export interface MaterialDetailResponse extends ApiResponseBase {
  material: MaterialDetail;
  catalog_status: string;
  catalog_note: string;
}

export interface MaterialSuggestionRequest {
  application: string;
  wavelength_nm?: number;
}

export interface MaterialSuggestionResponse extends ApiResponseBase {
  application: string;
  suggested_materials: MaterialSummary[];
  catalog_status: string;
  catalog_note: string;
}

export type RequirementLanguageHint = "auto" | "en" | "zh";
export type MaterialSourceMode = "builtin" | "user" | "merged";
export type UserMaterialFormat = "auto" | "json" | "csv" | "text";

export interface RequirementIntakeRequest {
  text: string;
  language_hint?: RequirementLanguageHint | null;
  material_source_mode?: MaterialSourceMode;
  use_external_llm?: boolean;
  use_rag?: boolean;
  application_hint?: string | null;
  user_materials?: unknown;
  top_k_context?: number;
  include_user_material_details_for_llm?: boolean;
  llm_provider?: "env" | "mock_openai_compatible";
}

export interface ExtractedConstraint {
  name: string;
  value?: string | number | null;
  unit?: string | null;
  status: "confirmed" | "inferred" | "missing" | "ambiguous";
  provenance: string;
  note?: string | null;
}

export interface MaterialReference {
  name: string;
  source: "builtin" | "user_uploaded" | "user_pasted" | "unknown";
  status: "confirmed" | "inferred" | "missing" | "ambiguous";
  provenance: string;
  user_must_verify: boolean;
  note?: string | null;
}

export interface RetrievedContext {
  source_id: string;
  title: string;
  snippet: string;
  score: number;
  provenance: string;
  metadata: Record<string, unknown>;
}

export interface RequirementIntakeResult {
  original_text: string;
  detected_language: string;
  application_domain_candidates: string[];
  extracted_constraints: ExtractedConstraint[];
  material_references: MaterialReference[];
  missing_inputs: string[];
  recommended_questions: string[];
  retrieved_context: RetrievedContext[];
  llm_used: boolean;
  external_llm_called: boolean;
  prompt_policy_version?: string | null;
  llm_call_audit?: Record<string, unknown> | null;
  redacted_prompt_preview?: string | null;
  llm_suggestions: unknown[];
  conflicts: unknown[];
  safety_flags: Record<string, boolean>;
  draft_optical_spec_fields: Record<string, unknown>;
  confidence: number;
}

export interface RequirementIntakeResponse extends ApiResponseBase {
  intake: RequirementIntakeResult;
  external_llm_called: boolean;
  prompt_policy_version?: string | null;
  llm_call_audit?: Record<string, unknown> | null;
  redacted_prompt_preview?: string | null;
  llm_suggestions?: unknown[];
  conflicts?: unknown[];
  upload_performed: boolean;
  tag_or_release_action_performed: boolean;
  optical_correctness_claimed: boolean;
  preview_only: boolean;
}

export interface RequirementAnswer {
  question_id: string;
  field_name: string;
  value?: string | number | boolean | unknown[] | Record<string, unknown> | null;
  unit?: string | null;
  status: "user_confirmed" | "user_provided" | "skipped" | "unknown";
  provenance?: string;
  note?: string | null;
}

export interface RequirementReviewRequest {
  intake_result: RequirementIntakeResult | RequirementIntakeResponse | Record<string, unknown>;
  answers: RequirementAnswer[];
  target_adapter?: string | null;
  draft_id?: string | null;
  include_unanswered?: boolean;
}

export type HandoffReadinessStatus = "ok" | "warn" | "blocked" | "not_applicable" | "error";

export interface HandoffReadinessPath {
  status: HandoffReadinessStatus;
  warnings: string[];
  blockers: string[];
  missing_fields: string[];
  recommended_next_actions: string[];
  preview_only?: boolean;
  safety_flags?: Record<string, boolean>;
  target_adapter?: string | null;
  workflow_plan_input_source?: string;
}

export interface HandoffReadiness {
  schema_version?: string;
  source_of_truth?: string;
  preview_only?: boolean;
  status_legend?: Record<string, string>;
  status_examples?: Array<{ status: HandoffReadinessStatus; label?: string; meaning?: string }>;
  validate_preview: HandoffReadinessPath;
  adapter_preview: HandoffReadinessPath;
  workflow_plan: HandoffReadinessPath;
  safety_flags: Record<string, boolean>;
}

export interface RequirementReviewResult {
  draft_id: string;
  merged_constraints: Record<string, unknown>[];
  unanswered_questions: Record<string, unknown>[];
  applied_answers: Record<string, unknown>[];
  unmapped_answers: Record<string, unknown>[];
  conflicts: Record<string, unknown>[];
  draft_optical_spec: Record<string, unknown>;
  draft_status: string;
  validation_preview: Record<string, unknown>;
  handoff_readiness: HandoffReadiness;
  safety_flags: Record<string, boolean>;
  provenance_summary: Record<string, unknown>;
  recommended_next_actions: string[];
}

export interface RequirementReviewResponse extends ApiResponseBase {
  review: RequirementReviewResult;
  draft_id: string;
  draft_optical_spec: Record<string, unknown>;
  draft_status: string;
  validation_preview: Record<string, unknown>;
  handoff_readiness: HandoffReadiness;
  conflicts: Record<string, unknown>[];
  unmapped_answers: Record<string, unknown>[];
  external_llm_called: boolean;
  new_external_llm_call_performed: boolean;
  upload_performed: boolean;
  tag_or_release_action_performed: boolean;
  optical_correctness_claimed: boolean;
  preview_only: boolean;
}

export interface UserMaterialLibraryRequest {
  payload: unknown;
  format?: UserMaterialFormat;
}

export interface UserMaterialRecord {
  name: string;
  aliases: string[];
  wavelength_min_nm?: number | null;
  wavelength_max_nm?: number | null;
  n?: number | null;
  k?: number | null;
  source_note?: string | null;
  provenance: "user_uploaded" | "user_pasted";
  user_must_verify: boolean;
  warnings: string[];
}

export interface UserMaterialLibraryValidateResponse extends ApiResponseBase {
  valid: boolean;
  records: UserMaterialRecord[];
  warnings: string[];
  errors: string[];
  preview_only: boolean;
  user_must_verify: boolean;
  external_llm_called: boolean;
  upload_performed: boolean;
}

export interface UserMaterialLibraryMergeResponse extends ApiResponseBase {
  builtin_count: number;
  user_count: number;
  merged_count: number;
  conflicts: Record<string, unknown>[];
  warnings: string[];
  records: Record<string, unknown>[];
  preview_only: boolean;
  user_must_verify: boolean;
  external_llm_called: boolean;
  upload_performed: boolean;
}

export interface RagSearchRequest {
  query: string;
  top_k?: number;
}

export interface RagSearchResponse extends ApiResponseBase {
  query: string;
  contexts: RetrievedContext[];
  retrieval_mode: string;
  correctness_proof_claimed: boolean;
  external_llm_called: boolean;
  upload_performed: boolean;
}

export interface LlmProviderMetadata {
  provider: string;
  default?: boolean;
  called_by_default?: boolean;
  api_key_env?: string | null;
  api_key_env_name?: string | null;
  model?: string | null;
  configured_model?: string | null;
  base_url?: string | null;
  base_url_env_name?: string | null;
  model_env_name?: string | null;
  enabled?: boolean;
  compatible_mode?: string;
  profile?: string;
  requires?: string[];
  notes?: string[];
  warnings?: string[];
}

export interface LlmProvidersResponse extends ApiResponseBase {
  providers: LlmProviderMetadata[];
  external_llm_called: boolean;
  api_key_returned: boolean;
}

export interface AgentStep {
  step_index: number;
  agent_name: string;
  role: string;
  stage: string;
  input_summary: string;
  output_summary: string;
  diagnostics: string[];
  recommended_next_actions: string[];
  confidence: string;
  status: string;
  safety_notes: string[];
  evidence_refs: string[];
}

export interface AgentTraceRequest {
  spec?: Record<string, unknown>;
  text?: string;
  example_id?: string;
}

export interface AgentTraceResponse extends ApiResponseBase {
  trace_id: string;
  example_id?: string | null;
  design_goal: string;
  timeline_summary: string;
  agents: AgentStep[];
  final_recommendation: string;
  material_suggestions: string[];
  adapter_recommendation: string;
}

export type AgentPlanStatus = "pending" | "completed" | "warning" | "blocked";
export type PermissionGateStatus = "allowed" | "blocked" | "requires_explicit_approval";

export interface AgentPlanStep {
  step_index: number;
  title: string;
  title_zh: string;
  description: string;
  description_zh: string;
  agent_name: string;
  status: AgentPlanStatus;
  endpoint_or_tool: string;
  expected_output: string;
  safety_note: string;
}

export interface AgentArtifact {
  artifact_id: string;
  label: string;
  label_zh: string;
  artifact_type:
    | "spec"
    | "workflow_plan"
    | "adapter_preview"
    | "agent_trace"
    | "material_suggestions"
    | "evidence";
  summary: string;
  preview_content?: string | null;
  source_endpoint: string;
  generated_by_agent: string;
  production_grade: boolean;
}

export interface PermissionGate {
  gate_id: string;
  label: string;
  label_zh: string;
  status: PermissionGateStatus;
  reason: string;
  risk_level: "low" | "medium" | "high";
  default_allowed: boolean;
}

export interface AgentSessionRequest {
  goal: string;
  example_id?: string | null;
  language?: "en" | "zh-CN";
}

export interface AgentTaskSessionResponse extends ApiResponseBase {
  session_id: string;
  user_goal: string;
  optical_intent_summary: string;
  selected_example_id?: string | null;
  design_case_summary: string;
  plan_steps: AgentPlanStep[];
  agent_trace: AgentTraceResponse;
  artifacts: AgentArtifact[];
  permission_gates: PermissionGate[];
  final_recommendation: string;
}

export interface ExampleSafety {
  external_solver_executed: boolean;
  external_llm_required: boolean;
  production_grade_validation_claimed: boolean;
  formal_convergence_proof_claimed: boolean;
}

export interface OpticalDesignExampleSummary {
  example_id: string;
  title: string;
  title_zh: string;
  design_goal: string;
  design_goal_zh: string;
  category: string;
  suggested_materials: string[];
  suggested_adapter: string;
  physical_system: string;
  workflow_focus: string[];
  maturity_note: string;
  spec_path: string;
  has_agent_trace: boolean;
  safety: ExampleSafety;
}

export interface OpticalDesignExampleDetail {
  summary: OpticalDesignExampleSummary;
  spec: Record<string, unknown>;
  expected_agent_trace: Record<string, unknown>;
  recommended_next_actions: string[];
  safety_boundaries: string[];
}

export interface ExamplesResponse extends ApiResponseBase {
  examples: OpticalDesignExampleSummary[];
  gallery_status: string;
  gallery_note: string;
}

export interface ExampleDetailResponse extends ApiResponseBase {
  example: OpticalDesignExampleDetail;
  gallery_status: string;
  gallery_note: string;
}

export interface ApiErrorResponse extends ApiResponseBase {
  status: "error";
  error_code: string;
  message: string;
}

export type ApiResult<T> = T | ApiErrorResponse;
