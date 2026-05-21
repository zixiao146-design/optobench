# API Deprecation Policy

## Preview Endpoints

Preview endpoints may change or be removed before v1.0 when docs, fixtures, and
classification records are updated. The change must still preserve no default
solver execution, no upload, no tag, no release, and conservative validation
claims.

## Candidate-stable Endpoints

Candidate-stable endpoints need a migration note when deprecated, renamed, or
semantically changed. The note should describe:

- Replacement endpoint if available.
- Request/response differences.
- Fixture impact.
- API version impact.
- Release notes impact.

## Frozen Endpoints

Frozen endpoints require the breaking-change policy. There must be no silent
removal of frozen surface. Incompatible changes require explicit maintainer
approval, migration guidance, and release governance review.

## Maintainer-governance Endpoints

Governance and evidence endpoints are maintainer-facing. They may evolve with
the release readiness process, but their classification and docs must remain
current.
