# 给 Gemini 的提示词：核心标的决策台（SOL）论证过程与证据补全

> 复制「===」之间的全部内容发给 Gemini。回来的 JSON 存成 `core/leaders/research/sol_evidence.json`，Claude 原样并进网站「证据抽屉」。

===
你是《龙头选币决策台 V1.2》的总指挥。方案的结论我已经有了，网站上缺的是「论证过程和证据」：站长和用户都看不到这些数字是怎么来的。请把你手里的全部过程材料补出来，要求如下。

【总规则】
1. 只写你真实做过、能追溯的东西。没有成文过程的项，写 "process": "人工判断，未回测"，不要事后编推导。
2. 每条事实带：数据口径、时间范围、来源链接、核对日期（UTC）。查不到写 "U"，说法冲突写两边链接，不估算、不拿近似值冒充。
3. 数字必须能让我用公开数据复算；给出算式和输入值。
4. 不写买卖建议性的客套话，只写依据。

【A. 估值锚（SOL，当前：stress_floor 30、bear_floor 43.95、weak_bull 130、base_bull 300、ev_target 233、止盈三档 260/300/340，模型版本 sol-v2.2-2026-11-20，复核日 2026-11-20）】
对每一个锚点分别回答：
- 它的含义（一句话）。
- 推导方法属于哪一类：历史周期（哪一轮、哪个高低点、跌幅或涨幅多少）/ 估值倍数（用哪个指标、倍数从哪来、乘什么基数）/ 情景假设（假设条件是什么、概率权重多少）。
- 完整算式和每个输入值（含数据日期和来源链接）。
- ev_target 233：给出各情景的价格与概率权重，以及加权算式。
- 这些锚点的下次复核条件和证伪条件（什么发生了就要改锚点）。
- 同类对照：SOL 过去几轮周期的底部价、底部相对前高的回撤幅度、从底到顶的涨幅（BTC 同口径对照），给出具体日期和价格。

【B. 触发台阶与仓位】
- 修正赔率公式 RR_adj = (P_weak − P) / max(P − floor, 0.20P) 的来历：为什么分母要有 0.20P 的保护，0.20 怎么定的。
- 为什么台阶是赔率 3:1 / 5:1 / 8:1，对应触发价 65.46 / 58.29 / 50.00；为什么权重是 30% / 30% / 40%。
- 仓位上限公式：每个已知结构红灯折 0.75、宏观预算系数 扩张 1.0 / 中性 0.8 / 逆风警戒 0.5，这三组数的依据是什么（回测、经验、还是风险预算反推）。

【C. 6 态状态机的阈值】
对每个阈值给出依据（回测结果或经验理由）：
- 7 日 SOL/BTC 跌幅 ≤ 15% 排除专属崩盘；估值帽 EV/P ≥ 1.5x；5% 迟滞；P2 的 $260/$300/$340 分档比例 1/3、1/3、余下 1/2。
- 「过热信号 ≥ 4/6」：这 6 条信号具体是哪 6 条、各自阈值是多少（我现在用的是自拟初值：日线 RSI14≥75、现价高于 50 日线≥40%、7 日涨幅≥40%、SOL/BTC 30 日涨幅≥40%、OI 7 日增幅≥50%、稳定币 7 日增≥5% 且价格 7 日涨≥25%；如果你的原版不同，请给原版）。
- 3 个信号桶（资金流 / 杠杆 / 基本面）各自的子指标与阈值，以及「有红即红、全绿才绿」之外你原本的合并规则。

【D. 论点层 R1–R5】
给出 R1–R5 每一条的：名称、数据源、绿 / 黄 / 红的阈值、为什么这条能代表 SOL 的论点、季度复核的做法。特别说明 R4（客户端多样性，Agave 占比 >70% 为红，基线 81.28%，来源 validators.app）怎么读数、哪一天读的、链接；以及 R1（非 Meme REV 占比）原版口径。

【E. 回测或复盘】
这套状态机和仓位规则在 2021–2026 的 SOL 上的表现：每次触发的日期、价格、之后 30/90/180 天的最大回撤和收益；胜率、盈亏比、最差一次。没有做过回测就明确写「未回测」，并给出你建议的回测方案（数据源、区间、判定标准），不要编结果。

【F. 数据源清单】
决策台用到的每个数据源：名称、接口或页面链接、更新频率、免费还是付费、已知缺陷（延迟、口径变动、限流）。特别是：SOL 现货 ETF 净流入、DAT mNAV（哪几家公司、持币量与股本从哪取）、资金费率与清算额、稳定币净铸造、非 Meme REV。

【输出格式】
只输出一个 JSON 对象，字段如下（缺的写 null 并在 "gaps" 里说明原因）：
{
 "asset": "SOL", "model_version": "sol-v2.2-2026-11-20", "prepared_utc": "YYYY-MM-DD",
 "anchors": [ {"key": "bear_floor", "value": 43.95, "meaning": "", "method": "cycle|multiple|scenario", "formula": "", "inputs": [ {"name": "", "value": "", "asof": "", "source_url": ""} ], "invalidation": "", "next_review": "YYYY-MM-DD", "process": "" } ],
 "ev_scenarios": [ {"name": "", "price": 0, "probability": 0, "basis": ""} ],
 "cycle_comparison": [ {"cycle": "", "peak_date": "", "peak_price": 0, "trough_date": "", "trough_price": 0, "drawdown_pct": 0, "source_url": ""} ],
 "tiers": { "rr_formula_origin": "", "tier_rationale": "", "weights_rationale": "", "r_discount_rationale": "", "macro_budget_rationale": "" },
 "state_machine_thresholds": [ {"name": "", "value": "", "basis": "backtest|experience|assumption", "detail": ""} ],
 "overheat_signals": [ {"id": "", "name": "", "threshold": "", "basis": ""} ],
 "buckets": [ {"bucket": "FLOW|LEVERAGE|FUNDAMENTAL", "sub_signals": [ {"name": "", "green": "", "red": "", "basis": ""} ], "combine_rule": "" } ],
 "r_layer": [ {"rule_id": "R1", "name": "", "source": "", "green": "", "yellow": "", "red": "", "why": "", "review": "", "latest_reading": {"value": "", "asof": "", "source_url": ""} } ],
 "backtest": { "done": false, "period": "", "events": [ {"date": "", "price": 0, "state": "", "ret_30d_pct": 0, "ret_90d_pct": 0, "ret_180d_pct": 0, "max_drawdown_pct": 0} ], "summary": {"win_rate": 0, "avg_rr": 0, "worst": ""}, "proposed_plan": "" },
 "data_sources": [ {"name": "", "url": "", "frequency": "", "cost": "free|paid", "known_issues": ""} ],
 "gaps": [ "哪些项没有成文过程 / 查不到 / 说法冲突，原因" ]
}
===
