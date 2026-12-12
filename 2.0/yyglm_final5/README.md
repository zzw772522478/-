# yyglm_final5

独立的无日志决赛候选，沿用 final3 的晶核输入和座位转换。默认策略对应开发记录 `f5_area_tempo`，完整结论见[final5 评测报告](../evaluation/FINAL5.md)。

候选结合三个改动。预告期六拍短搜只接受在刷新准备阶段占点或在刷新后合法经过的路线。按对手触及我方领地所需的回合数切换扩张节奏（近处缩短投入，远处允许大圈）。若封口时间比预计最早切带至少早三拍，已核算的内部地块可参与路线排序，位置价值随安全余量增加，上限为路线收益的 40%。裁判计分使用原规则。

默认开启 `FINAL5_TIMED_RACE`、`FINAL5_TEMPO`、`FINAL5_AREA` 和原有的 `FINAL4_FORECAST`。其他实验开关默认关闭，包括 `FINAL4_DEFENSE`、`FINAL5_ZONE_CONTROL`、`FINAL5_SAFE_CUT`、`FINAL5_RETURN_SEARCH` 和 `FINAL5_PREFIX_RETURN`。末端战术搜索仍检查高损失应手。
