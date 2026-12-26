# 接收与核对

从外部工程开始。每个新任务给新的空目录，同一任务始终用同一目录。以下指南假设设置了 work、lib 和 file。

```sh
pic-workbench catalog list
pic-workbench catalog show AdanW_MZI1.A0
pic-workbench --work "$work" project import "$file"
pic-workbench --work "$work" project check
pic-workbench --work "$work" project show
```

比对实例顺序、输入与输出、模式 TE、归一化功率、参考面、波段 nm、目标和团队假设。温度与工艺缺失时保留 UNKNOWN。出现条件冲突就查输入来源。此工具不接受任意网表。确认模型值足以支持所问问题后才继续。
