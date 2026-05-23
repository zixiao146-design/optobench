# rc9 Manual GitHub Release Body Correction Packet

This is a maintainer manual operation packet, not automation release editing.
The `v0.9.0rc9` GitHub Release was manually created by the maintainer as a
prerelease, but the body was seeded from `docs/github_release_draft_v0.9.0rc9.md`
and still contains draft-only / release-not-created wording.

Codex / automation must not edit the GitHub Release. Maintainer must update the
release body manually if they choose to proceed. GitHub Release body correction
remains manual-only.

- Maintainer must update the release body manually.
- GitHub Release body correction remains manual-only.

## Current State

- package version: 0.9.0rc9
- target release: v0.9.0rc9
- target tag: v0.9.0rc9
- GitHub Release: present
- GitHub Release prerelease: true
- GitHub Release URL:
  https://github.com/zixiao146-design/optical-spec-agent/releases/tag/v0.9.0rc9
- GitHub Release creation method: manual maintainer action
- v0.9.0rc9 GitHub Release was manually created by the maintainer
- The GitHub Release was manually created by the maintainer as a prerelease
- automation GitHub Release creation: not performed
- automation GitHub Release modification: not performed
- TestPyPI upload remains not approved
- PyPI publication remains not approved
- v1.0.0 release approval remains not granted
- optional solver execution remains not approved

## Manual Pre-Edit Checklist

- [ ] Confirm this packet is being executed by the maintainer, not automation.
- [ ] Confirm `git tag --list v0.9.0rc9` returns `v0.9.0rc9`.
- [ ] Confirm `gh release view v0.9.0rc9` shows the existing prerelease.
- [ ] Confirm no TestPyPI upload approval has been granted.
- [ ] Confirm no PyPI publication approval has been granted.
- [ ] Confirm no v1.0.0 approval has been granted.
- [ ] Confirm no optional solver execution approval has been granted.

## Manual Maintainer Commands, Do Not Run From Automation

Manual maintainer commands, do not run from automation.

One possible manual CLI path is:

```bash
gh release view v0.9.0rc9
gh release edit v0.9.0rc9 --notes-file /path/to/corrected-release-body.md
```

The maintainer may also use the GitHub web UI to edit the release body. Codex /
automation must not run `gh release edit`, must not call the GitHub API to edit
the release, and must not modify the release body.

## Corrected Body Text

The following body text is suitable for manual maintainer use. It intentionally
removes draft-only wording such as "tag not created" or "GitHub release not
created".

```markdown
# optical-spec-agent v0.9.0rc9

v0.9.0rc9 is a prerelease of optical-spec-agent focused on release-readiness
governance and evidence consolidation after v0.9.0rc8.

## Summary

This prerelease records the unified rc9/v1 readiness suite, approval records,
go/no-go status, post-version-switch evidence, tag verification evidence, and
GitHub Release verification evidence. The package version is `0.9.0rc9`.

The `v0.9.0rc9` tag was manually created and verified by the maintainer. The
GitHub Release was manually created by the maintainer as a prerelease. Codex /
automation did not create, push, or modify the tag or GitHub Release.

## Highlights

- unified rc9/v1 readiness suite
- readiness evidence index
- suite review decision and current go/no-go status
- machine-checkable rc9 approval status gate
- approved and performed version switch to `0.9.0rc9`
- rc9 release draft preparation approval
- manual tag verification for `v0.9.0rc9`
- manual GitHub Release verification for `v0.9.0rc9`
- package/runtime/CI/API/backend evidence audits
- public contract and frozen surface compatibility checks
- application domain benchmarks: 19 pass / 0 warn / 0 fail

## Verification

- Release-draft approval readiness suite: 22 passed / 0 failed / 0 skipped
- Post-tag readiness suite: 22 passed / 0 failed / 0 skipped
- GitHub Release approval preflight suite: 22 passed / 0 failed / 0 skipped
- Full pytest: passed
- `python3.11 -m build`: passed
- package / metadata / runtime / CI / API / backend evidence audits: passed
- `PYTHON=python3.11 make check`: passed

Local build verification produced:

- `optical_spec_agent-0.9.0rc9-py3-none-any.whl`
- `optical_spec_agent-0.9.0rc9.tar.gz`

These dist artifacts were local verification artifacts and are not committed by
the release-evidence tasks.

## Boundaries

- TestPyPI upload remains not approved and was not performed.
- PyPI publication remains not approved and was not performed.
- v1.0.0 release approval remains not granted.
- Optional solver execution remains not approved.
- External solvers are not run by default.
- External LLMs are not called by default.
- Proprietary solvers are not default dependencies.
- No production-grade physical validation claim is made.
- No production-grade solver validation claim is made.
- No formal convergence proof claim is made.
- No optical correctness claim is made.
```

## Boundaries

- This packet does not authorize Codex or automation to edit the GitHub Release.
- This packet does not authorize TestPyPI upload.
- This packet does not authorize PyPI publication.
- This packet does not authorize optional solver execution.
- This packet does not authorize v1.0.0.
- This packet does not authorize any further version change.
