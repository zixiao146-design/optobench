# CI Coverage Decision Matrix

## Current state

- Current public prerelease: v0.9.0rc8
- Current main development version: 0.9.0rc9.dev0
- Automatic CI coverage: ubuntu-latest / Python 3.11
- Local maintainer evidence: macOS
- Windows: not currently covered / deferred
- PyPI: not published
- TestPyPI: only 0.9.0rc6.dev0 uploaded/verified
- v0.9.0rc9 tag: not created
- v1.0.0: not released

## Decision matrix

| Coverage decision | Current recommendation | Required approval | Expected value | Maintenance cost | Risk | Blockers | Next action |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Keep current Linux/Python 3.11 CI | yes | none beyond current maintainer direction | Preserves the current automatic regression baseline | low | Limited platform breadth | none | Keep as the default automatic CI lane |
| Add Python version matrix | candidate for future decision | explicit maintainer CI expansion approval | Better evidence across allowed Python versions | medium | Longer CI runtime and dependency variance | Decide which versions are supported versus merely allowed by metadata | Review before a future rc9 or v1.0 release decision |
| Add macOS CI | candidate / optional | explicit maintainer CI expansion approval | Turns local macOS evidence into repeatable CI evidence | medium | macOS runner availability and runtime cost | Decide whether macOS is a release blocker | Keep local macOS evidence for now |
| Add Windows CI | deferred until compatibility scope is decided | explicit maintainer platform support approval | Exposes path, shell, and console-script assumptions | medium/high | Platform-specific failures may require design decisions | Windows support scope is not yet guaranteed | Keep Windows documented as not currently covered |
| Add clean install matrix to CI | candidate if runtime install evidence becomes release blocker | explicit maintainer CI expansion approval | Automates wheel/sdist install confidence | medium | More network/install flake and runtime | Decide whether clean install evidence must be automatic | Keep local clean install audit as pre-PyPI/pre-v1.0 evidence |
| Add frontend build to automatic CI | optional, maybe keep smoke/manual if heavy | frontend-scope maintainer approval | Guards Agent Studio build drift | medium | Node cache/runtime cost and frontend scope creep | Current task does not add frontend UI or CI expansion | Keep frontend checks separate unless approved |
| Add optional solver CI | no, keep manual opt-in only | separate explicit solver CI approval | Could catch solver-environment drift | high | Solver install fragility, platform variance, accidental execution risk | Optional solver execution remains approval-gated | Do not add default solver CI |
| Add TestPyPI/PyPI workflows | manual only, separately approved | explicit TestPyPI/PyPI approval for exact version | Controlled publication path when approved | high impact | Accidental publication or misleading maturity signal | PyPI remains deferred and TestPyPI rc9 upload is not approved | Keep no-upload preflight and manual workflow boundaries |

## Boundary

This matrix does not expand the actual GitHub Actions matrix. It records the
current decision state so future maintainers can separate automatic Linux/Python
3.11 evidence from local macOS evidence, deferred Windows coverage, manual clean
install evidence, and separately approved publication workflows.

No optional solver execution, TestPyPI upload, PyPI publication, tag creation,
or GitHub release creation is approved by this matrix.
