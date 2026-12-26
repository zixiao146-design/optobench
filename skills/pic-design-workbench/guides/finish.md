# 交付与恢复

```sh
pic-workbench --work "$work" task status
pic-workbench --work "$work" task resume
pic-workbench --work "$work" candidate list
pic-workbench --work "$work" candidate checkout "$name"
pic-workbench --work "$work" verify
pic-workbench --work "$work" candidate save final
pic-workbench --work "$work" candidate compare initial final
pic-workbench --work "$work" project export "$delivery"
```

仅在切换时 checkout，name 取现有候选。中断先 resume 核账，未知消耗保守保留，之后再决定是否重试。verify 总是重新计算。交付同一修订的工程、目标、模型身份、验证引用和成本，delivery 指向工作区外新 JSON 文件。保留工作区以便继续；仅导出工程不会携带任务历史。哈希不能替代数值核对。
