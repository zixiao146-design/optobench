# Python Version Support Policy

## Source of truth

`pyproject.toml` `requires-python` is the package metadata source of truth.
The current main development version is `0.9.0rc9.dev0`, and the current
metadata floor is `>=3.11`.

## Evidence categories

Python support claims must distinguish:

- allowed by metadata
- CI tested
- locally tested
- not tested

The current automatic CI coverage is Python 3.11 on ubuntu-latest. Local
runtime and clean-install audits record the active maintainer Python version,
but that local evidence must not be described as broad platform or version
support.

## Expansion policy

Adding a Python version matrix requires an explicit maintainer decision. Before
expanding, maintainers should decide which Python versions are intended as
release-blocking support targets and which versions are only allowed by package
metadata.

PyPI publication should not overclaim untested Python versions. Any future
`v1.0.0` release decision should review Python version support explicitly,
including `requires-python`, CI coverage, local clean install evidence, and any
known dependency constraints.
