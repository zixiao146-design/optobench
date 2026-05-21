# Python Version Support Policy

## Source of truth

`pyproject.toml` 的 `requires-python` 是 package metadata 的 source of truth。
当前 main development version 是 `0.9.0rc9.dev0`，当前 metadata floor 是
`>=3.11`。

## Evidence categories

Python support claim 必须区分：

- allowed by metadata
- CI tested
- locally tested
- not tested

当前 automatic CI coverage 是 ubuntu-latest 上的 Python 3.11。本地 runtime 与
clean-install audit 会记录 maintainer 当前 Python version，但该证据不能被描述成
广泛 platform 或 version support。

## Expansion policy

增加 Python version matrix 需要 explicit maintainer decision。扩展前应先决定哪些
Python 版本是 release-blocking support targets，哪些只是 package metadata 允许的
版本。

PyPI publication 不应 overclaim untested Python versions。未来任何 `v1.0.0`
release decision 都应明确 review Python version support，包括 `requires-python`、
CI coverage、本地 clean install evidence，以及已知 dependency constraints。
