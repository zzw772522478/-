# 决赛本地选拔

本地提交候选选定为 `2.0/yyglm_final`，备选为 `2.0/botyy_v5_final`。初赛目录均保留。评测使用按决赛规则文档实现的 Python 裁判、生成地图及本地 C++17 适配器。主办方 SDK、正式地图与平台往返延迟尚待验证。

## 独立开发

- `botyy_v5_final` 保留大小圈模式，以实际闭合分差、截断赏金、返家安全和晶核拾取机会排序。对 `botyy_v4` 的初期规则基线及抢核版本均为 5 胜 1 负。冻结前加入的抢核路线版本对 `botyy_v4` 为 5 胜 1 负，对 `teamyycpp` 为 6 胜 0 负。开发结果未显示抢核路线的稳定增益。
- `yyglm_final` 保留在线对手模型和逐小步推演。加入晶核方向特征，并把闭合奖励、赏金和易主计入战术结果。两轮对 `teamyycpp` 都为 6 胜 0 负，加入晶核策略后一轮的净终局分差从 2,897 增为 3,537。最终源码另统一了重启时序，并检查了旧字段结构的编译兼容性。
- 开发对局仅使用 `dev` 地图。两套决赛策略之间首次直接对测使用预先固定的 `holdout` 地图。六局完成后未再按留出结果调参。

## 留出赛

| 地图种子 | v5 在座位 0，比分 v5／GLM | v5 在座位 1，比分 v5／GLM |
| --- | ---: | ---: |
| 701913 | 951／1753 | 2282／380 |
| 821541 | 437／1262 | 1019／626 |
| 930871 | 499／1152 | 584／882 |

GLM 以 **4 胜 2 负**获胜，总比分 **6055 比 5772**，累计领先回合数 **2070 比 1256**。全部六局结算 600 回合，双方零错误。GLM 本地单回合请求峰值 51.454 毫秒，v5 为 22.287 毫秒。六局按顺序运行。两边使用相同地图、同图同晶核序列种子并交换座位。原始结果见 `holdout.jsonl`。

| 候选 | 冻结策略源码 SHA-256 |
| --- | --- |
| `botyy_v5_final` | `CAC98155AD3A7E1DF4F67276D9AEBC93C685FD504F93ACD465E7B3C68B51B783` |
| `yyglm_final` | `2D38DC84D63597A162C9A79B62A7A867566BCDF082389CC936B58EA899621705` |

## 复现

从仓库根目录运行。默认编译器为 PATH 上的 `g++`，也可将 Zig 0.14.1 的 `zig.exe` 路径作为第二个参数传入。

```powershell
python -m unittest discover -s 2.0/evaluation
./2.0/evaluation/build.ps1 botyy_v5_final
./2.0/evaluation/build.ps1 yyglm_final
python 2.0/evaluation/match.py botyy_v5_final yyglm_final holdout 2.0/evaluation/replay.jsonl
python 2.0/evaluation/summarize.py 2.0/evaluation/replay.jsonl
```

16 项自动测试涵盖逐步结算、晶核生命周期、闭合与重启、地图约束和整场同分结算。另用缺少 `TurnState.finals` 的本地 C++ 状态声明对两套策略执行了目标文件编译。若平台 C++ SDK 不提供兼容的晶核字段，策略按晶核状态未知处理。此路径的实战成绩仍待平台验证。
