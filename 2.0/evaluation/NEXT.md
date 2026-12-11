# 决赛后续候选评测

`yyglm_final_next` 和 `botyy_v5_final_next` 是独立候选。已推送的 `yyglm_final` 和 `botyy_v5_final` 也是本轮冻结基线。

## 策略改动

| 开关 | 两套候选的处理 |
| --- | --- |
| `FINALS_CORE_RACE` | 在晶核已落地或即将刷新时，比较双方短程触达的小步时刻。优先从己方领地出发、拾取后可快速回到领地的路线，同时计入外露距离和平到风险。当前使用至多六回合的有界搜索，远端对手采用保守距离估计。 |
| `FINALS_LOSS_GUARD` | GLM 对首回合全部合法应手检查最坏失分，额外计入丢核时长。v5 对被切应手按可能的赏金和丢核代价加权。 |
| `FINALS_TACTICAL_BUDGET` | 短程会撞头、触线或争核时，从常规搜索预留时间。GLM 把预算用于逐步应手推演，v5 把预算用于检查下一回合的出口与敌方触达。 |

三项默认开启。单项消融仅关闭表中一项，其余沿用完整候选。两套候选开发赛各用固定对手，种子为 147211、258322、369433。留出赛种子为 513631、682557、749869，完整候选直接对各自的冻结基线，并与基线分别迎战同一固定第三方。每个组合均为三图换边六局。同图共用地图与晶核位置序列种子。两套新候选之间不互打。

## 开发赛消融

表中每项以六局总终局净分计。GLM 对 `teamyycpp`，v5 对 `botyy_v4`。

| 版本 | GLM 胜负 | GLM 净分 | v5 胜负 | v5 净分 |
| --- | ---: | ---: | ---: | ---: |
| 已推送版 | 6–0 | +5306 | 4–2 | +1404 |
| 完整候选 | 6–0 | +5633 | 4–2 | +1339 |
| 关闭抢核 | 6–0 | +5306 | 3–3 | +1023 |
| 关闭高损失防护 | 6–0 | +5633 | 4–2 | +1339 |
| 关闭战术预算 | 6–0 | +5633 | 4–2 | +1436 |

打开抢核后，GLM 的拾取次数从 8 增至 10，晶核闭合奖励从 777 增至 857。v5 拾取从 7 增至 10，晶核闭合奖励从 691 增至 950。关闭高损失防护时，两套候选的比分和胜负均原样重现，这批开发对手没有给出该功能的强度增益证据。v5 开启战术预算时，六局净分比关闭时低 97 分。

## 复现

完整和消融版均从仓库根目录构建。可通过第二个参数传入 Zig 0.14.1 的 `zig.exe` 路径，也可用 PATH 中的 `g++`。

```powershell
./2.0/evaluation/build.ps1 yyglm_final_next -Output glm_full
./2.0/evaluation/build.ps1 yyglm_final_next -Output glm_no_core_race -Define 'FINALS_CORE_RACE=0'
./2.0/evaluation/build.ps1 botyy_v5_final_next -Output v5_full
./2.0/evaluation/build.ps1 yyglm_final
./2.0/evaluation/build.ps1 botyy_v5_final
./2.0/evaluation/build.ps1 botyy_v4
./2.0/evaluation/build.ps1 teamyycpp
python 2.0/evaluation/run_next.py next-dev 2.0/evaluation/replay-dev glm_full:teamyycpp glm_no_core_race:teamyycpp --parallel 4
python 2.0/evaluation/run_next.py next-holdout 2.0/evaluation/replay-holdout glm_full:yyglm_final v5_full:botyy_v5_final glm_full:botyy_v4 yyglm_final:botyy_v4 v5_full:teamyycpp botyy_v5_final:teamyycpp --parallel 3
python 2.0/evaluation/report_next.py 2.0/evaluation/next-dev
python 2.0/evaluation/report_next.py 2.0/evaluation/next-holdout
```

其他消融以同样方式分别传入 `FINALS_LOSS_GUARD=0` 或 `FINALS_TACTICAL_BUDGET=0`，并设置独立的输出名。对局记录包含晶核拾取、易主、持有回合、闭合奖励、赏金和延迟。并发记录反映本机负载下的请求耗时，平台网络与官方运行环境仍待核验。

## 新留出赛与版本决定

| 对测 | 新版胜负 | 原版对同一固定对手 | 新版净分 | 原版对同一固定对手净分 |
| --- | ---: | ---: | ---: | ---: |
| GLM 新版 vs GLM 原版 | 5–1 | — | +3189 | — |
| GLM 对 `botyy_v4` | 5–1 | 6–0 | +6262 | +5092 |
| v5 新版 vs v5 原版 | 3–3 | — | +1624 | — |
| v5 对 `teamyycpp` | 5–1 | 6–0 | +3536 | +6391 |

v5 新旧交锋按整场规则由新版凭终局总分胜出。GLM 新版直面对测领先，但在固定第三方上胜局减少。v5 新版在固定第三方上胜局和净分都下降。本轮保持正式版和备选版的原指定，两套新候选供平台并行比较。

60 局开发赛和 36 局留出赛均打满 600 回合，双方零错误。留出赛中新 GLM、新 v5 的单次本地请求峰值分别为 77.499 毫秒和 30.183 毫秒。两套新策略源码与构建开关在留出赛前已固定。新抢核和接触判定通过七项 C++ 检查，GLM 另通过七项既有逐步规则用例。

| 候选源码 | SHA-256 |
| --- | --- |
| `yyglm_final_next/strategy.hpp` | `2D5E1F30B2B73E3F706B0C8DCCAB875329EFD575219753A467FC4A0FE2648097` |
| `botyy_v5_final_next/strategy.hpp` | `2DB61F9E96A9970B7F9EF735CF6CCB0801400E0E3DA72FDE4B903FE05150375B` |
| 各候选中的 `finals_tactics.hpp` | `4670684864E5A0C8120BE13FD7371B717F9C781750594A9491EEACA1CC6366B6` |
