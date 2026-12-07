# Alpha 雷达 · 详细笔记

> 2026-12-01 从 CLAUDE.md 原样拆出。改这个板块前先读；改了口径、参数、数据源，同步更新这里（CLAUDE.md 只留索引）。

- `alpha/`：Alpha 雷达（2026-11-14，替换「叙事埋伏」，/narrative/ 跳 /alpha/）。和核心选币互补：核心 = 币安上有连续读数的成熟代币；Alpha = 没成熟的机会（无币协议、新协议 / 产品 / 机制、升级、上所）。
  **大叔 11-14 定：只研究正规项目，不做部署后 0–6 小时 / 纯 MEME 打狗**（要做另起一套，不上网站）；Codex 的分钟级 alpha-worker 搁置。
  `alpha-daily.yml` 每天 UTC 04:43 跑 `alpha/alpha_daily.py`（DefiLlama 协议列表 + dailyRevenue）→ `data/alpha/alpha_latest.json`（无币协议收入榜：本协议和母协议都没登记代币、30 天收入 ≥ 10 万美元、按母协议合并；新上架：listedAt 近 14 天）、
  `alpha_leads.json`（线索台账，只追加不删，首日 11-14 = 基线；每天回查发币）、`alpha_history.json`（每天一行）。参数和剔除名单 `alpha/alpha_config.json`。
  页面 `出网站.build_alpha`：/alpha/ 雷达、/alpha/cases/ 案例库、/alpha/method/ 方法论、/alpha/progress/ 研究进度，文档在 `alpha/research/*.md`（`core_md` 渲染）；首页卡片 `alpha_home_card`。
  方法论 = Codex 交付《Alpha标的筛选研究体系》全面版，网站版去掉执行纪律（执行卡 / 固定止损止盈参数）。红线：不打分排名、不公开「执行评估」档、不点名没有协议级读数的小市值币、不写买卖 / 仓位 / 止损。
  **Codex 一律推分支 `codex/review`，Claude 审核后并进 main（大叔 11-16 定，AGENTS.md 第 2 节）**。分工（大叔 11-14 定）：代码和推送网站 Claude 做，查证和出数据交 Codex，任务包 `alpha/review/README.md`（T1 发现源验收、T2 10-16 冻结评分 D30 复查、T3 无币协议前 30 补证），结果回到 `alpha/review/*.json` 再由 Claude 并入。
  11-14 三个任务已交回并入：候选池 /alpha/pool/（`出网站.alpha_pool`，读 `alpha/review/*_checks.json`；`alpha_daily.py` 把 verdict 写进台账 `status` / `status_history`，只追加）；研究观察 12、待核验 18。
  A4 判定标准已写死在 `研究进度.md`（研究观察组 vs 对照组 90 天收入保持率，各 ≥ 20 个才判），`alpha_history.json` 每天的 `rev30` 就是它的数据，**别删这个字段**。T2 九个全部待判（原卡没冻结合约 / 发现价）。
  A2 事件流（11-14 接）：`alpha_daily.py` 的 `feed_ethresearch` / `feed_snapshot` / `feed_binance` → `data/alpha/alpha_feed.json`（只追加，记原始发布时间 + 首次抓到时间 = 发现延迟，首跑为基线），过滤词在 `alpha_config.json` 的 `feeds`；雷达页 `alpha_feed_html`。
  **11-14 改版（大叔：要功能型网站，主角是新东西，框架维度和流程都做进网站）**：框架单一来源 `alpha/framework.json`（方法论逐节结构化 + 资金参与方式 entry + 自动打分规则 auto_rules + 类目映射 category_map + 历史量级 outcomes）；
  机会卡 `alpha/opps.py`（日更末尾自动跑）→ `data/alpha/opps.json` + `opp_series.json`；分栏 invest（有资金参与方式）/ watch（暂无，预警观察）/ reject；研究结论优先于自动规则，自动分标「系统」。
  历史案例 `alpha/cases.json`（25 个，含 3 个对照组；分数是 Claude 回溯 T+90 视角，待 Codex 盲评）+ `alpha/case_metrics.py`（手动跑，价格 coins.llama.fi + 缺日用 Coin Metrics 补、P0 取最早源、首周后倍数、BTC 用 Coin Metrics）→ `case_metrics.json` / `case_series.json`。
  页面：/alpha/ 机会看板、/alpha/opp/#id 机会卡、/alpha/radar/ 雷达、/alpha/cases/ 案例库（同一卡片）、/alpha/framework/ 框架（`出网站.alpha_framework_html` 从 framework.json 生成）、/alpha/eval/ 评估器、/alpha/progress/；前端 `alpha/web/alpha.js` + `alpha.css`。/alpha/pool/ 跳 /alpha/。
  大叔 11-14 定的两点（Claude 定）：团队可识别度、代币经济作为「投资补充」单列（还没进 framework.json，待加）；需求独立性自动打 2 的门槛 = 30 天收入 ≥ 10 万美元，攒满 4 周周复盘数据再决定要不要调。
  Notion「Alpha 雷达」入口页 https://app.notion.com/p/418b72fc8cae8152b4c2f062d2ac389c（11-14 建，私有草稿，大叔可移动）：机会卡 / 线索台账 / 历史案例库 / 周复盘 / 数据源台账 / 规则版本 六个数据库 + 备份附件；行数据用 `alpha/notion_rows.py` 生成，数据源 ID 写在脚本头。
  Notion 同步走服务器（11-14）：`alpha/notion_sync.py`（Notion REST API，repo secret `NOTION_TOKEN`，入口页要连接该集成）在 alpha-daily 里每天同步机会卡 + 线索，每周一出 weekly 并同步周复盘；没 token 跳过，失败不影响日更。
  周复盘的「结论」由复盘会话写进 **`data/alpha/weekly/<周>.结论.md`**（流水线从不写它；11-23 W47 写在 .md 末节被 pm 档产物盖掉过），`weekly.py` 生成 .md 时并进末节，同步时只在 Notion 为空才带入（不覆盖人写的）；每档 Notion 同步带 `weekly --recent`，最近 3 周有结论文件的都补一次。本仓库 NOTION_TOKEN 11-14 已配好，首跑实测：机会卡更新 34、线索更新 33（按键找到已有行就更新，不重复新建）。
  weekly.py（12-07）：已出过的周重跑只并入 `<周>.结论.md`，不再用当天数据重算门槛 / 看板 / A4 快照；要重算加 `--force`。W49 门槛复核满 4 周，结论维持 $100K（依据见 data/alpha/weekly/2026-W49.结论.md），A4 可判时再复核。
  看板（大叔 11-14 定：没补证的也要马上能看到，不能藏）：最上面「新发现」（3 天内新进、不分状态）→ 已补证 → 待补证，全部展开；卡上标补证来源（Claude 自动 / Codex）。
  **每日自动补证 11-15 起改用 Grok API**：`alpha/grok_research.py` 在 alpha-daily 里跑（alpha_daily → 补证 → opps 并入），key = repo secret `XAI_API_KEY`，预算 `alpha_config.grok`（每天 daily_usd、每月 monthly_usd = 5，大叔定超过 5 美元要告诉他：到线就停、工作流最后一步标红），花费账本 `data/alpha/research_cost.json`，结果 `alpha/review/grok_<日期>_checks.json`（reviewer = grok-auto），机器检查拒绝要一手证据、分数要来源。手动试跑 `alpha-research-try.yml`（只打印）。
  补证队列 `data/alpha/research_queue.json`（opps.py 每天生成：新发现 → 可投资 → 收入高，含提示词和交付格式）；交回 `alpha/review/<来源>_<日期>_checks.json` 后推 main 触发 alpha-daily 重算。研究文件可直接带 `scores`（M A F E G T TM TE，每个带 why / src）和 `entry`，opps.py 优先采用。
  想加快就把 research_queue.json 交给 Codex，交回 `<日期>_checks.json` 放 alpha/review/ 即可（同一格式）。
  给 Fable 的检查清单 `alpha/review/fable_checklist.md`。
  页面布局（11-14 大叔定）：看板 / 案例库是左列表右详情（`boardList` / `boardDetail`，`caseDetail`），核心信息在上；**改版时收起来的参数一律放进底部「完整拆解」/ 折叠区，不许删**（大叔要自己看哪些被藏了）。
  官网链接 = DefiLlama `url` 只留域名首页（`opps.home`，不带推荐码），logo = DefiLlama `logo`（加载失败显示首字母）；案例的官网 / logo 手写在 `cases.json`。
  **11-15 Fable 复核后改动（大叔点头）**：复核结果 `alpha/review/fable_findings_20261115.md`。发现来源加两个：`alpha_daily.py` ①b「有币 · 收入新起量」（key `s:`，参数 `alpha_config.surge`）、①c 手动线索 `alpha/manual_leads.json`（key `m:`，卡片 id `m-…`；大叔在推特看到的新玩法写这里，当天上看板）。
  自动规则 v2：D 不再自动打分（只记事实）；母协议有币的新上架未研究前进预警观察；相似度不用自动分（`alpha.js` `analogs`），没有研究分时只列同类目案例、给范围不给中位数。
  投资补充：TM 团队 -1–3（-1 = 有已证实不良记录，`penalty`）；TE 更名「解锁与抛压」（只看流通比例和解锁，不评分配设计）。卡片顶部 `mTile`（创新级别 M）+ `radar`（八维雷达图）。大叔：炒新不炒旧，M 最重要，补证优先查 M。
  案例指标：日期标签按「最近 0 点的前一天」（= 当日收盘），主口径 `mult_p7_365`；估值两种口径都含未解锁份额，流通口径待补（要在 cases.json 手工登记峰值日流通量）。
  **来源体系（大叔 11-15 定：不天天扫合约，找关键人和关键信息；本站板块的数据自己用；Alpha 自己维护一份来源）**：来源台账 `alpha/sources.json`（type = site / manual / people / data / feed，状态 on / planned / building / paused），
  战绩 `opps.py` 每天算到 `data/alpha/sources_stats.json`，雷达页最上面 `出网站.alpha_sources_html`。站内板块 `alpha/site_sources.py`（发射台矩阵 lp_new / lp_accel / lp_chain、AI Agent ai_new / ai_spike，参数 `alpha_config.site_sources`；key `x:<板块>:<slug>`，卡片 id `x-…`）；
  和已有行同一协议时不另开卡，行上记 `boards`，台账记 `board_seen`，基线日就在榜的也出卡。RWA、聪明钱板块上线后在 site_sources.py 各加一个函数并把 sources.json 的状态改 on。
  关键人名单任务包 `alpha/review/sources_task.md`（S1 Grok 查 X 原帖 → S2 Codex 核对 → 交 `alpha/review/sources_people.json`；入选 = 2 个以上案例有已核实的早期实质帖），并入后每人在 sources.json 单列一行。
  上线天数与看盘（大叔 11-15 定）：`alpha/tokens.py`（opps.py 调用）写卡片 `data.age`（最早的 DefiLlama 收录 / 协议收入首日 `data/alpha/rev_first.json` / 板块 since / 手动 launched，注明 basis）和 `data.tok`（gecko / sym / address，本协议 + 母协议 lite/protocols2 + 同组合并；首个价格日缓存 `data/alpha/token_meta.json`，CoinGecko 优先、llama 兜底每周重试；links = CoinGecko / DexScreener 按地址搜索 / DefiLlama）。看板静态兜底 `出网站.alpha_board_static`。
  看 K 线（大叔 11-15 定：按交易思路先引到第三方看走势 / 市值 / 成交量）：`tokens.market` 写 `tok.chart`（币安现货——CoinGecko tickers 核对是同一个币，每周查一次缓存在 token_meta——优先，其次 DexScreener 流动性最大的对，再 CoinGecko，只有代码就 DexScreener 搜索）和 `tok.snap`（DexScreener 市值 / FDV / 24h DEX 成交 / 24h 涨跌，日更快照）。
  卡片头部（大叔 11-15 定：常规信息最小展示，数字下划线、悬停解释）：`factLine`（上线 / 币天数 / 市值 / 24h 量 / 涨跌，用站点 `.term` 悬停）、参与方式依据和来源 / 补证都进悬停；K 线链接 `klineLink` 放在官网 / X 那排，顺序 币安 → CMC（`alpha/cmc_slugs.json`，Codex 核对后登记，不猜）→ DexScreener → CoinGecko。
  **11-15 卡片改版（Codex 审阅 + 大叔点头）**：每张卡回答 量从哪来 / 量是不是真的 / 激励后还剩多少。`alpha/money.py`（opps 调用）写 `data.money`（DefiLlama summary dexs→derivatives 成交、fees / revenue / holders、take、share7、上线 < 30 天 short_history）和 `data.lpq`（发射台板块 `data/onchain/平台质量.json`）；
  前端 `moneyBlock` / `flowTile` / `qualityBox` / `eventsBlock`，研究字段 `flow`（airdrop / newchain / subsidy / organic）、`events`、`capture`、`next_review`（补证格式已加）。分栏 invest 显示名「有参与入口」（不代表研究过）；历史对照默认收起；雷达页搜索 / 只看出卡 / 折叠，台账 `by_source` 写口径。
  **综合分 v3（11-17 大叔定：按综合分排名，改掉原「不打分排名」红线）**：`framework.json` 的 `composite`（创新 0–40 非线性 / 资源导入 0–10 / 流量起势 0–15 系统按收入环比自动 / 团队 −20～15 按实名人数 + 成员水平、不良记录 −20 / 真实需求 0–10 / 可参与与公平 0–10 / 解锁抛压 −15～0；资源和起势只在创新 ≥ 15 时全额计入），`opps.composite` 算卡片 `comp`（lo 保守分 / hi 最高可能 / cov / parts），看板按 lo 排名；每天追加 `data/alpha/comp_history.json`（不回改，留作检验）。看板分类只留无币 / 有币两类（`alpha.js` `grpOf`），其它来源是币名旁标签。补证新字段：`scores.R`、`team.public_n / caliber / bad_record`。页面写明「研究评分，未经历史回测检验」。
  协议独立页（11-16，SEO 规范实体路径）：`出网站.alpha_entity_pages` 给有 money 或 research 的卡出 `/alpha/<slug>/`（`alpha_entity_slug`：DefiLlama slug 优先，否则卡片 id；kind=dataset，读数全写进 HTML）；看板静态兜底的链接指向它，交互卡链接排有「单页」。
  **补证主力 = Codex（大叔 11-15 定，Grok 贵）**：`alpha_config.grok.enabled = false`，Codex 每天按 research_queue 交 `alpha/review/codex_<日期>_checks.json`（AGENTS.md 第 4 节任务 1）。
  补证合并顺序：`grok_*` 先读，Codex / 人工的盖过它（opps / alpha_daily / 出网站三处同一规则）；Grok 跳过 Codex 30 天内核过的。Codex 协作说明在根目录 `AGENTS.md`，需要配合的事记 `docs/协作记录.md`。
  数据管理：原始层（data/alpha 接口原样）→ 清洗层（线索台账、案例指标）→ 应用层（机会卡、周复盘）。每周复盘 `alpha/weekly.py` → `data/alpha/weekly/<周>.json/.md`；Notion 单独的「Alpha 雷达」入口页（大叔：每个板块各自一个入口，不和别的板块混放）。
  **交易所上币线（11-16，大叔要求必须做完）**：Binance 完整事件 `alpha/listings.py` → `data/alpha/listings.json`（公告 / 修订 / 计划开盘 / 首笔成交各一个字段，首笔 = 第一根 1 分钟 K 线；窗口 30m / 1h / 4h / 24h + 24h 高低，参考价 = 第一根开盘价，是事后读数不是可成交价；满 24 小时冻结；只追加；12 个月回填 114 个、107 个有窗口；`--recheck` 重看规则改动后被跳过的公告）。
  其它所 `alpha/exch_announce.py` → `data/alpha/exch_announce.json`（公告层：标题 / 链接 / 公告时间 / 首次抓到 / 粗分类 / 代码），来源台账 `alpha/exch_sources.json`（**不限数量，按质量准入**，标准写在文件的 `_准入`；大叔 11-16 定去掉 MEXC：上币太多、全是噪音；KuCoin / HTX 是候选，state = candidate 不抓取）：
  OKX / Bitget / Kraken（RSS）官网通 = on；Bybit / Coinbase / Upbit / Bithumb / Gate 在 Actions 被拦 = blocked，走官方 X 账号（`X_BEARER_TOKEN` 已验通，按次付费），等 Codex / Grok 按 `docs/提示词_交易所公告源.md` 交 `alpha/review/x1_exchange_sources.json` 核实用户名后填 `x_user_id` 再开。两者都在 alpha_daily.py 末尾调用。探测工作流 `probe-exchanges.yml`（手动）。KuCoin、HTX 官网接口也通，没接。页面还没做（大叔要先看本地截图再上线）。
  **OKX 事件库（11-16）**：`alpha/listings_x.py`（alpha_daily 在 exch_announce 之后调用）把 OKX 公告正文（`alpha/okx_parse.py`，三种写法，自测 `python3 alpha/okx_parse.py`）解析成开盘时间 + 交易对，用官方 `/api/v5/market/history-candles` 1 分钟 K 线（每次 100 根、降序、至少回溯 5 个月）算窗口，复用 `listings.windows`，并进同一个 `listings.json`（key `okx:<slug>:<BASE><QUOTE>`，`by_exchange` 分所计数）。
  **OKX 公告 pTime 是发布时间，不是开盘时间**（GRVT：pTime 03:00，正文开盘 15:00 UTC），只能解析正文；第一根 1 分钟 K 线就是开盘那一分钟。「OKX will launch X/USD」是 OKX US 的 USD 对，全球站接口没有（51001），只记公告（`venue=okx_us`，`w_note` 说明），不算窗口。`listings.py` 的窗口与统计已改为只处理 Binance。
  **Bitget 暂不收事件**：公告接口每页最多 10 条（`limit` > 10 返回 400），只有 `cursor=<上一页最后一个 annId>` 能翻页（`pageNo`、`beforeId` 无效），10 条只覆盖约 12 小时，近期全是跟单和 TradFi 永续，没有现货上币；日更一两次会漏掉大部分。要接得换思路（比如每天比对 `/api/v2/spot/public/symbols` 发现新交易对，那样没有计划开盘时间，只有首次发现时间）。Bitget 现货 K 线用 `/api/v2/spot/market/history-candles`（startTime / endTime，升序，`/candles` 取不到旧数据）。
  **Kraken 只有公告层**：博客「X is available for trading!」是上线后发的，没有计划开盘时间，公开 OHLC 只给最近 720 根，窗口算不了；RSS 偶尔 403（Cloudflare），失败沿用上次并标 stale。
  云端环境 uncleonchain 11-14 已放行 ethresear.ch、hub.snapshot.org、www.binance.com、api.bybit.com、api-manager.upbit.com；Bybit（CloudFront 按国家拦）、Upbit（Cloudflare 人机验证）实测不通，没接。Binance pageSize 超过 20 会 400。
