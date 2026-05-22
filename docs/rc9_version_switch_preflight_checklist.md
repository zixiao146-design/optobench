# rc9 Version Switch Preflight Checklist

This is a future checklist, not version switch approval. The current version
remains 0.9.0rc9.dev0; current version remains 0.9.0rc9.dev0.

Only after explicit maintainer approval may a future task change:

- `pyproject.toml` project.version from 0.9.0rc9.dev0 to 0.9.0rc9
- `src/optical_spec_agent/__init__.py` `__version__` from 0.9.0rc9.dev0 to
  0.9.0rc9
- pyproject.toml project.version from 0.9.0rc9.dev0 to 0.9.0rc9
- __version__ from 0.9.0rc9.dev0 to 0.9.0rc9

## Checklist

- [ ] explicit maintainer approval phrase recorded
- [ ] release notes draft reviewed
- [ ] GitHub release draft text reviewed
- [ ] rc9 release draft decision packet reviewed
- [ ] readiness suite JSON report reviewed
- [ ] approval-gated readiness suite JSON report reviewed
- [ ] approval status manifest reviewed
- [ ] `python3.11 scripts/check_rc9_release_approval_status.py --json` passed
- [ ] no-skip readiness suite rerun after version switch
- [ ] pytest rerun after version switch
- [ ] build rerun after version switch
- [ ] package contents audit rerun after version switch
- [ ] dist filenames verified to contain 0.9.0rc9
- [ ] TestPyPI decision recorded separately
- [ ] tag creation approval recorded separately
- [ ] GitHub release creation approval recorded separately
- [ ] PyPI remains deferred unless separately approved

## Non-approval Boundary

- This checklist does not approve the version switch.
- This checklist does not approve tag creation.
- This checklist does not approve GitHub release creation.
- This checklist does not approve TestPyPI upload.
- This checklist does not approve PyPI publication.
- This checklist does not approve v1.0.0.
- This checklist does not approve optional solver execution.

## Required Command Preview

These commands are for a future approved version-switch task only. Do not run
them without explicit maintainer approval:

- update `pyproject.toml` version to 0.9.0rc9
- update `__version__` to 0.9.0rc9
- `python3.11 -m pytest -q`
- `python3.11 -m build`
- `python3.11 scripts/audit_package_contents.py`
- `python3.11 scripts/check_rc9_release_approval_status.py --json`
- `PYTHON=python3.11 make check`
- `OSA_READINESS_SUITE_REPORT=validation/readiness/rc9_v1_readiness_suite_post_version_switch_<date>.json ./scripts/run_rc9_v1_readiness_suite.sh`
