# 选计算

有目标评价后再计划。先用 task status 确保给最终验证留出成本。

```sh
pic-workbench --work "$work" budget registry
pic-workbench --work "$work" budget plan
pic-workbench --work "$work" budget execute "$plan"
```

plan 取本修订计划哈希。首次探针收费。看排名、cap、blocked、活动约束及局部影响。无合格动作就停止追加，不能执行空计划。可显式用 --action 指定已报价的合格项。HEURISTIC 不给概率界。模型比较保留原设计和新分支，比较同条件余量后再决定是否切换。额外计算没有新增物理标定。
