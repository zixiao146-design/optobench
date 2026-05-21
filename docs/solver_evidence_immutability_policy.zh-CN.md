# Solver 证据不可变策略

当前公开候选版本：v0.9.0rc8。
当前 main 开发版本：`0.9.0rc9.dev0`。

可选 solver evidence records 是历史事实。它们记录哪个 solver 被批准、使用了哪个
环境、实际执行了什么、观察到哪些 artifacts，以及明确没有做出哪些声明。

## 历史记录

已记录的 Gmsh、Optiland、Meep 和 MPB micro-benchmark evidence 不应被编辑来改变
execution status、pass/fail status、review status 或 accepted evidence type。仅当
保留历史 decision 并说明事实依据时，才允许 typo 或事实性修正。

## 状态变更

- 不得在没有新 review record 的情况下改变 executed/passed/reviewed/accepted 状态。
- 不得把历史记录中的 `execution_authorized` 从 false 改为 true。
- 不得用旧 approval record 覆盖未来 rerun。
- Rerun 需要新的 solver-specific approval record。
- Rerun 需要新的 evidence record。
- Rerun 需要新的 review decision。

## Elmer 保护

Elmer 保持 deferred，并且不是 Level 3。没有实际 validation path、可维护安装路径、
approval record、execution record、evidence record 和 review decision 时，不得把
Elmer 标为 Level 3。

## 默认执行边界

默认 tests、smoke scripts、release checks、quality gates 和 API fixtures 不得执行
solver。可选 solver 执行必须保持 explicit、manual、opt-in。

## 非声明项

Solver evidence 不声明 production-grade physical validation、production-grade solver validation、
production-grade FDTD validation、production-grade MPB validation、production band-structure
validation、formal convergence proof 或 optical correctness。
