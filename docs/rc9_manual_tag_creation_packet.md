# rc9 Manual Tag Creation Packet

This is a maintainer manual operation packet. It is not automation tag
creation.

Codex / automation must not create the tag. Maintainer must execute tag
commands manually if they choose to proceed. GitHub release creation remains
not approved. TestPyPI upload remains not approved. PyPI publication remains
not approved.
Maintainer must execute tag commands manually; automation must not run these
commands.

## Current State

- package version: 0.9.0rc9
- target tag: v0.9.0rc9
- current public prerelease: v0.9.0rc8
- tag approval record: `docs/rc9_tag_creation_approval_2026-05-22.md`
- release draft approval record: `docs/rc9_release_draft_approval_2026-05-22.md`
- version switch approval record: `docs/rc9_version_switch_approval_2026-05-22.md`
- v0.9.0rc9 tag: not created by automation
- GitHub release creation: not approved
- TestPyPI upload: not approved
- PyPI publication: not approved
- v1.0.0 release approval: not granted
- optional solver execution: not approved

## Final Manual Pre-Tag Checklist

- [ ] `git status --short` is clean
- [ ] `git branch --show-current` is main
- [ ] `git log -1 --oneline` matches the intended commit
- [ ] `python3.11 scripts/check_rc9_release_approval_status.py --json` passes
- [ ] `python3.11 -m pytest -q` passes
- [ ] `PYTHON=python3.11 make check` passes
- [ ] `git tag --list v0.9.0rc9` returns empty
- [ ] no GitHub release creation approval has been granted
- [ ] no upload approval has been granted

Manual maintainer commands, do not run from automation:

```bash
git status --short
git branch --show-current
git log -1 --oneline
git tag --list v0.9.0rc9

git tag -a v0.9.0rc9 -m "optical-spec-agent v0.9.0rc9"
git push origin v0.9.0rc9
```

## Boundaries

This packet does not authorize Codex or automation to create or push a tag.
This packet does not authorize GitHub release creation, TestPyPI upload, PyPI
publication, optional solver execution, v1.0.0, or any further version change.
This packet does not authorize TestPyPI upload.
This packet does not authorize PyPI publication.
This packet does not authorize optional solver execution.
This packet does not authorize v1.0.0.

No production-grade physical validation claim is made. No production-grade
solver validation claim is made. No formal convergence proof claim is made. No
optical correctness claim is made.
