# User Material Library

The user material library is a preview/design-assist intake surface for
materials supplied by a user through JSON, CSV, or pasted text. It is not a
production material database and it does not replace independent verification
of optical constants.

## Supported Inputs

- JSON object or list payloads.
- CSV text with fields such as `name`, `n`, `k`, `wavelength_min_nm`, and
  `wavelength_max_nm`.
- Pasted text with simple `n=` / `k=` patterns.

Every parsed user material record is marked `user_must_verify=true`.

## Merge Rules

User records are merged as separate design-assist candidates. They do not
silently override builtin material records.

The merge step records conflicts when:

- a user material name matches a builtin material name;
- a user material alias matches a builtin material name or alias;
- wavelength range, `n`, or `k` values are missing and require verification.

The result is a preview list with warnings and conflicts. It is suitable for
requirement intake and local grounding, not for production optical constants.

## API and CLI

- `POST /api/materials/user-library/validate`
- `POST /api/materials/user-library/merge`
- `optical-spec material-validate --file materials.json --json`

## Agent Studio Phase 2

The Agent Studio Requirement Intake workspace includes a User Material Library
panel for pasted JSON, CSV, or text. Validate and merge actions call the local
API only. The UI shows records, warnings, errors, conflicts, builtin/user/merge
counts, provenance, wavelength range, `n`/`k` values when available, and
`user_must_verify=true` for every user material record.

Conflicts are shown as warnings. User materials are preview/design-assist data
and must not be treated as an authoritative or production material database.

These commands do not access the network, do not call an external LLM, do not
run solvers, do not upload packages, and do not create tags or releases.

## Boundaries

- User-provided material values must be independently verified.
- Builtin materials remain preview/design-assist records.
- No production-grade physical validation claim is made.
- No optical correctness claim is made.
