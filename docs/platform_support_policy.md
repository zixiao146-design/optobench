# Platform Support Policy

## Current platform evidence

- Linux CI coverage currently exists through ubuntu-latest / Python 3.11.
- macOS local maintainer evidence exists through local verification runs.
- Windows coverage is not currently guaranteed and remains deferred.

Platform support claims should not exceed tested evidence. Documentation and
release notes should distinguish automatic CI coverage from local maintainer
evidence and from deferred / not currently covered platforms.

## Scope boundaries

- Frontend platform behavior is separate from Python package runtime support.
- Optional solver platform support is environment-specific and not part of the
  default Python install.
- Gmsh, Optiland, Meep, and MPB evidence remains optional manual smoke evidence.
- Elmer remains deferred and not Level 3.
- PyPI publication, if ever approved, would not imply Windows support, solver
  availability, or production-grade validation.

Future Windows/macOS CI expansion requires an explicit maintainer decision and
should be recorded before support claims change.
