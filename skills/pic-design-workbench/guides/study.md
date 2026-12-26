# 求值与局部修改

先看目标和余量。只取响应时加 `--only response`，之后用普通 evaluate 重判。NOT_COMPUTED 没有结论。负余量表示该网格没过。

```sh
pic-workbench --work "$work" evaluate
pic-workbench --work "$work" candidate save initial
pic-workbench --work "$work" study sensitivity --metric mean
pic-workbench --work "$work" study sweep --count 9
pic-workbench --work "$work" project update "$control" "$trial" rad
pic-workbench --work "$work" evaluate
pic-workbench --work "$work" study optimize
```

从 project show 取 control.id。根据扫描和预算选界内 trial，仅首段理想 rad 可调。扫描不改工程，优化生成子修订。极值切换或导数近零时检查扫描。优化未收敛与目标不满足分别报告。禁用绝对功率和电压解释。
