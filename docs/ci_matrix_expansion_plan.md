# CI Matrix Expansion Plan

This plan records possible future expansion. It does not modify GitHub Actions,
add macOS/Windows jobs, publish packages, or approve a release.

| Phase | Required changes | Risks | Expected runtime cost | Rollback plan | Approval needed |
| --- | --- | --- | --- | --- | --- |
| 1. Keep current CI and strengthen docs/guards | Keep ubuntu-latest / Python 3.11 automatic CI; maintain local audits and status manifest | Coverage remains narrow | none beyond current CI | Remove or fix docs/checker changes if they drift | current maintainer direction |
| 2. Add Python version matrix on Linux | Expand `actions/setup-python` matrix after deciding target versions | Dependency variance and longer CI runtime | medium | Revert matrix to Python 3.11 only | explicit CI expansion approval |
| 3. Add macOS CI for Python package smoke | Add macOS job for tests/build or a smaller smoke lane | Runner availability and higher runtime cost | medium | Disable macOS lane and keep local evidence | explicit platform expansion approval |
| 4. Add clean install matrix in CI | Add wheel/sdist install smoke after build | More install/network flake | medium/high | Keep clean install as local pre-release audit | explicit release-gate approval |
| 5. Consider Windows after path/file/CLI assumptions are reviewed | Add Windows job only after path handling, shell behavior, and console scripts are reviewed | Platform-specific failures may require code or docs changes | medium/high | Mark Windows deferred and remove job | explicit Windows support approval |
| 6. Keep optional solver execution manual-only | No workflow expansion; keep default no-execute | Manual evidence may drift | none | Continue requiring explicit solver approvals | separate solver execution approval for any future change |

## Current recommendation

Do not expand the CI matrix yet. Keep automatic coverage at Linux/Python 3.11,
keep macOS as local maintainer evidence, keep Windows deferred, and keep
optional solver execution manual-only until a specific maintainer decision
changes those boundaries.
