# 复用与复核

仅在收敛优化和成功验证后记录。把 lib 保持为同一可信本地方法目录，换工程时换 work。方法名自定。

```sh
pic-workbench --work "$work" --library "$lib" memory record tune
pic-workbench --work "$work" --library "$lib" memory query
pic-workbench --work "$work" --library "$lib" memory apply tune
pic-workbench --work "$work" --library "$lib" memory review tune
```

只有 APPLICABLE 才能重绑当前变量、优化、独立复核。条件缺失先补元数据，冲突或模型变化先停用。应用后确认实际验证结果再 review，未达标反例进入暂停历史。暂停时仍能普通求值。记录限制与不利结果，不反复重跑挑选成功项。
