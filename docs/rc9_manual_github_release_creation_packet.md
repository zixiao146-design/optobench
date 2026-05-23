# rc9 Manual GitHub Release Creation Packet

This is a maintainer manual operation packet, not automation release creation.
Codex / automation must not create the GitHub Release. Maintainer must execute
release creation manually if they choose to proceed.
Maintainer must execute release creation manually.

GitHub Release creation is approved for manual maintainer action only.
TestPyPI upload remains not approved. PyPI publication remains not approved. v1.0.0
release approval remains not granted. Optional solver execution remains not
approved.

## Current State

- package version: 0.9.0rc9
- target release: v0.9.0rc9
- target tag: v0.9.0rc9
- current GitHub prerelease page: v0.9.0rc8
- tag creation method: manual maintainer action
- GitHub Release creation approval record: `docs/rc9_github_release_creation_approval_2026-05-22.md`
- tag verification record: `docs/rc9_tag_creation_verification_2026-05-22.md`
- release draft approval record: `docs/rc9_release_draft_approval_2026-05-22.md`
- version switch approval record: `docs/rc9_version_switch_approval_2026-05-22.md`
- release notes draft: `docs/release_notes_v0.9.0rc9.md`
- GitHub release draft text: `docs/github_release_draft_v0.9.0rc9.md`

## Manual Pre-Release Checklist

- [ ] `git status --short` is clean.
- [ ] `git branch --show-current` is `main`.
- [ ] `git log -1 --oneline` matches the intended release commit.
- [ ] `git tag --list v0.9.0rc9` returns `v0.9.0rc9`.
- [ ] `git ls-remote --tags origin v0.9.0rc9` returns the remote tag.
- [ ] `gh release view v0.9.0rc9` confirms no release exists yet.
- [ ] `python3.11 scripts/check_rc9_release_approval_status.py --json --require-remote-tag --require-github-release-absent` passes.
- [ ] `python3.11 -m pytest -q` passes.
- [ ] `PYTHON=python3.11 make check` passes.
- [ ] No TestPyPI upload approval has been granted.
- [ ] No PyPI publication approval has been granted.
- [ ] No v1.0.0 release approval has been granted.

## Manual Maintainer Commands, Do Not Run From Automation

Manual maintainer commands, do not run from automation.

```bash
git status --short
git branch --show-current
git log -1 --oneline
git tag --list v0.9.0rc9
git ls-remote --tags origin v0.9.0rc9
gh release view v0.9.0rc9

gh release create v0.9.0rc9 \
  --title "optical-spec-agent v0.9.0rc9" \
  --notes-file docs/github_release_draft_v0.9.0rc9.md \
  --prerelease
```

These commands are listed for manual maintainer execution only. Codex /
automation must not run them.

## Boundaries

- This packet does not authorize Codex or automation to create a GitHub Release.
- This packet does not authorize TestPyPI upload.
- This packet does not authorize PyPI publication.
- This packet does not authorize optional solver execution.
- This packet does not authorize v1.0.0.
- This packet does not authorize any further version change.
