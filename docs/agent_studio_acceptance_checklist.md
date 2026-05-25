# Agent Studio Acceptance Checklist

This checklist is manual QA / product acceptance, not production validation.
It does not run solvers, call external LLMs, upload artifacts, create tags, or
create releases. It does not provide an optical correctness proof.

## Dashboard

- [ ] Dashboard loads.
  Expected result: Agent Studio opens locally and shows the available local
  workspaces without requiring network access.

- [ ] Requirement Intake opens.
  Expected result: Requirement Intake / 需求输入 is available from navigation and
  renders the local workflow controls.

## Requirement Intake

- [ ] English input works.
  Expected result: an English optical requirement produces extracted
  constraints, material references, local RAG context, missing questions, and
  safety flags with `external_llm_called=false`.

- [ ] ZH input works.
  Expected result: a Chinese optical requirement produces the same local intake
  sections and preserves Chinese text in the review flow.

- [ ] User material validate/merge works.
  Expected result: pasted JSON, CSV, or text material records can be validated
  and merged as preview-only records with `user_must_verify=true`.

- [ ] RAG context visible.
  Expected result: local lexical RAG snippets are visible as grounding context
  and are not presented as a correctness proof.

- [ ] LLM provider metadata visible, no key shown.
  Expected result: provider metadata can be inspected, but no API key or secret
  value is displayed, and external LLM use remains off by default.

## Review

- [ ] Missing questions answer form works.
  Expected result: missing-input questions can be answered or left unknown; the
  review result preserves skipped, unknown, unmapped, and conflicting answers.

- [ ] Draft OpticalSpec JSON visible.
  Expected result: review produces a draft/review-only `OpticalSpec` JSON view
  with provenance and validation-preview warnings where applicable.

- [ ] Copy/download JSON controls visible.
  Expected result: users can copy or download the draft JSON for local review
  without uploading it anywhere.

## Handoff Readiness

- [ ] Handoff readiness visible.
  Expected result: Validate Preview, Adapter Preview, and Workflow Plan
  readiness are rendered from backend `handoff_readiness`.

- [ ] Blocked/not_applicable/warn statuses distinguishable.
  Expected result: `ok`, `warn`, `blocked`, and `not_applicable` are visually
  distinct and retain backend blockers, missing fields, and next actions.

- [ ] Preview buttons guarded and manual.
  Expected result: preview buttons require explicit user action and do not
  automatically run preview paths.

- [ ] No solver/upload/tag/release controls.
  Expected result: the Requirement Intake workflow has no controls for solver
  execution, upload, tag creation, release creation, or release editing.

## Boundary Confirmation

- [ ] No solver execution.
  Expected result: no solver is executed by this manual QA flow.

- [ ] No external LLM.
  Expected result: no external LLM is called unless a future maintainer-approved
  opt-in path is explicitly enabled outside this checklist.

- [ ] No upload.
  Expected result: no package, artifact, or draft is uploaded.

- [ ] No tag/release action.
  Expected result: no Git tag or GitHub Release is created, moved, edited, or
  deleted.

- [ ] No optical correctness proof.
  Expected result: acceptance evidence remains product QA evidence only and is
  not production validation.
