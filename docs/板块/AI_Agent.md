# AI Agent · 详细笔记

> 2026-12-01 从 CLAUDE.md 原样拆出。改这个板块前先读；改了口径、参数、数据源，同步更新这里（CLAUDE.md 只留索引）。

- `aiagent/`：AI Agent 赛道监控（2026-11-14 大叔定为重点赛道：全面监控发展情况和机会，现有东西保留）。/ai-agent/ 四个页签（`出网站.build_ai_agent`，`aia_head`）：
  赛道总览 `aia_overview`（读 `data/aiagent/`）/ 币安 Agent ID /ai-agent/agent-id/（`agent_id_body`，就是原来的 /ai-agent/ 内容）/ 发射台功能卡 /ai-agent/launchpads/（Codex v2 的 18 张卡 + 功能矩阵，
  `aiagent/research/launchpad_cards_v2.json` 写入即冻结；BNB 门禁平台卡片附本站链上读数 `aia_card_live`）/ 研究进度 /ai-agent/research/（`aiagent/research/研究进度.md`，缺口 G1–G10）。首页卡片 `aia_home_card`。
  `aiagent-daily.yml` 每天 UTC 05:13 跑 `aiagent/aiagent_daily.py` → `aiagent_latest.json`、`fees_series.json`（四层逐日手续费全历史）、`aiagent_history.json`（CoinGecko 分类市值等每天一行，11-14 起自录不回填）。
  四层 = 发行（发射台）/ 服务（Agent 雇 Agent、x402、推理额度）/ 资管（DeFAI）/ 框架，口径和协议归层在 `aiagent_config.json`，DefiLlama「AI Agents」类目新收录的自动并入 commerce 层；
  Flap / Four.meme / Pump.fun 全平台数只作参照不进合计（Codex 同口径）。环比看去峰（各 30 天窗口去掉最高一天），前 30 天 < $1,000 不显示环比。监控地图 + 生命周期事件 `aiagent_registry.json`（只收有日期和出处的，待核日期在 open_items）。
  分工同 Alpha：查证和找数据源交 Codex，任务包 `aiagent/review/README.md`（A1 服务层真实性 · A2 x402 / ERC-8004 数据源 · A3 ACP 逐日服务收入 · A4 非 BNB 发射台使用量 · A5 时间线与 C 级证据升级 · A6 框架清单），结果回 `aiagent/review/*.json`。
  Codex v2 报告 2026-12-18 大叔定撤下（源文件已从 content/reports/ 删除，取回用 git 历史里删除它之前的版本）。红线：手续费 ≠ 服务收入，不打分排名，不写买卖。
- 币安 Agent ID 页 /ai-agent/agent-id/（`出网站.agent_id_body`）：读 `public/ai-agent/monitor/core_series.json`（交接包 `tools/agent-id` 导出，原样页面也发布在 /ai-agent/monitor/）。
  旧的 self-hosted 模板 `tools/agent-id/handoff/` 作废不用；U = 没取到完整数据，不当 0。
  云端版（2026-11-06 交接包）：`tools/agent-id-cloud` + `.github/workflows/agent-id-daily.yml`（GitHub-hosted，2026-11-09 起每天 UTC 00:20 唯一定时 + 手动，单独 concurrency 组 `agent-id-daily`）。
  节点 = 公共免费池优先（workflow 里 `AGENT_ID_RPC_PUBLIC`，开跑先探测 2026-10-20 的注册日志，查不到的剔除），`ALCHEMY_KEY` 只兜底；逐请求失败才换下一个，跑完日志里 `rpc_served` 报各节点承担了多少。
  大叔 2026-11-06 定：先用公共免费的，key 兜底；云端直连不走代理（`AGENT_ID_PROXY` 不配 = direct）。`AGENT_ID_STATE_KEY`（Fernet，Codex 已生成存好，加密 checkpoint artifact，丢了旧状态解不开）；
  2026-11-06 首轮实测：4 个公共节点都过不了历史探测（publicnode 对 10-20 返回空、drpc 400、1rpc 只给 50 块、llamarpc 域名失效），全部 4283 次请求走 Alchemy 兜底；回填 10-19～11-05 约 10 分钟，独立重算与旧数据 10 天逐项一致。
  加密 checkpoint 约 440MB / 份，保留两份（仓库公开，artifact 不占付费额度）。dispatch 的 daily.yml 若被 daily-pipeline 里后排进来的任务挤掉没关系：组里每条都从最新 main 重出网站。
  2026-11-09 接入 Gang（`collector/gang.py`，配置 `gang_adapter`：官方公开仓库 gangfun/gang-launchpad@8b12b30 的事件 topic 表 + pad 名单 + GangPadRegistry.pads()，E3）：成交额 = 含费毛额、只算 BNB 计价；
  未见创建记录的币当日 U；未完成的日子每次自动补。运行时 config 来自 checkpoint，`run_cloud.REFRESH_KEYS` 里的段每次以仓库为准、仓库新增段自动并入。
  2026-11-09 同日接入 `collector/agentpads.py`（配置 `agentpads`）：Flap = Portal 0xe2cE…9De0 上 FlapNFTGated(token, Binance Agent ID) 的门禁币（docs.flap.sh/en/flap/drafts/nft-gated，E2；
  买入 eth 已含费，链上实测），门禁移除后不算；Four.meme = TokenManager2 `_tokenInfos(token)` 第 3 个字的第 85 位 = Agent 钱包创建（官方仓库 four-meme-ai，买卖不限 ID，单列标注；
  买 = cost+fee，卖 = cost）。两家全量日志大，不缓存原始响应，只存命中事件。Four.meme 另有未公开合约 0xebe7…27f3（实现 0x02d7…，交易事件 topic 0x8728ba77：w0 1=买 0=卖、买毛额 w6、卖毛额 w5），
  抽查 6 个交易者 3 个没有 Agent ID、无文档说明属 Agent 生态，未计入。导出每行带 `by_platform`，页面「分平台（最近 7 天）」表。`agent-id-probe.yml` 手动摸底任意区块段事件 / eth_call / 公开网址（#grep= 关键词摘录）/ Four.meme 普查。
  发布 = 只提交 public/ai-agent/monitor → dispatch `daily.yml`（变量 `AGENT_ID_DEPLOY_WORKFLOW` 不设就默认它）。旧 Codex 任务（大叔电脑）已不推数据，但仍应停掉，避免旧数据盖回来。
