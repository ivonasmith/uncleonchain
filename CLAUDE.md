# uncleonchain · 给 Claude 的项目说明

链上大叔研究台（uncleonchain.com）：个人 web3 链上数据情报终端。大叔（仓库主人）只给方向，
Claude 是这个产品的操盘手：自己判断、自己做完、自己提交推送，尽量不回头问人。

## 工作方式

- **动页面 / 样式 / 文案前，先读三份规范，不读不许开工**：`docs/UI规范.md`（颜色语义、两层 ⓘ、三态左轨）、`docs/SEO规范.md`「板块约定」、`docs/表达规范.md`。
  说明文字言简意赅：页面第一层只放结论和一句话，口径 / 解释进 ⓘ 或折叠，不平铺大段（12-01 大叔批评过）。
- 用中文沟通。改完直接 commit + push 到 `main`，不开 PR。Cloudflare Pages 从 `site/` 自动部署，1～2 分钟上线。
- 推送前本地跑一遍 `LP_DATA=$PWD/data LP_OUT=$PWD/build python3 pipeline/出网站.py`，用 Playwright 截图自查（Chromium 在 /opt/pw-browsers/chromium）。
- 数字先自己核对再说；拿不到真实数据的指标标「待接入」，绝不编数字或拿近似值冒充。
- 只给数据和过程记录，不写买卖建议。
- **SEO（2026-11-15 起，所有会话都要遵守）**：新建 / 改页面前先读 `docs/SEO规范.md` 的「板块约定」——页面一律走 `出网站.page()`、实体要有真实路径、
  首屏数字写进 HTML 不能只有「读取中…」、description 不写操作性措辞。head / sitemap / 结构化数据的基建只在 `出网站.py` 统一做，板块里别另写一套。
  基建 11-15 已上线（`seo_head` / `write_sitemap` / `leg_static`，`pipeline/seo_check.py` 出网站末尾自动跑，基线 0 条警告，`pipeline/indexnow.py` 在 daily.yml 定时推送）：`page()` 新参数全可不传，按路径自动推。
- **表达（2026-11-15 大叔认可，所有会话都要遵守）**：`docs/表达规范.md`——给观点不给指令。三档：状态（大白话；11-29 起不要求每个板块第一句都是它，板块各自独立）/ 条件 + 历史（必须带分母和检验等级）/ 指令（不追高、加减仓、风险预算、止损止盈、抄底、不开新空——结论句、首屏、卡片、首页一律不出现；
  方法论页引用研究框架原文要标「作者自用规则」）。下一步是战绩页（冻结结论 30 / 90 天后对账）；待改清单 E2–E8 在规范 §5。
- **备份**：方案和恢复手册在 `docs/备份方案.md`；新增不可再生的数据（自录历史、人工登记）或新 secret / 放行域名，同步更新其中的资产清单和环境清单。
  Notion 每个板块一个独立顶层入口页（像「Alpha 雷达」），本板块的数据库 / 复盘 / 备份附件都放自己入口页下，不挂在别的文档下；新建入口页登记到 `docs/备份方案.md` §1.1。

## 结构

- **定时 = 总调度 `refresh.yml`（2026-11-15 大叔定方案 A）**：GitHub 自带 schedule 实测晚 6～10 小时，各板块 workflow 的定时已全部撤掉（只留推送 / 手动触发）。
  Cloudflare Worker `uncleonchain-refresh`（`tools/refresh-trigger/`，secret `GH_TOKEN`）准点 dispatch：am UTC 00:05、pm 08:30、retry 09:50（只在交易数据没齐时真跑）；refresh.yml 自己的 schedule 只兜底。
  并行 job：btc（L2→L3→L4）/ legcore（涨跌腿→核心）/ side（日历、AI Agent、RWA）/ alpha（Grok 补证只 am 档）/ launchpad（跑日更.py 不带 --site）→ publish 解包 → 出看板 → 拉宏观 → 写日志 → `pipeline/数据状态.py --write` → 出网站 → 推一次。
  单独 concurrency 组 `refresh`（不进 daily-pipeline，免得被挤掉）；am 档顺带 dispatch agent-id-daily.yml。改钟点要同时改 wrangler.toml、worker.js 的 SLOTS、`config/site.json` 定时任务的「时间」。
  **大叔的交易程序新加坡 19:00（UTC 11:00）取数、20:00 发推**：取数前读 `/data/status.json`（`ready_for_trading`、`not_ready`、各模块 `data_date`），pm 档要在这之前跑完，别把重活加进 pm 档。
- `pipeline/跑日更.py --site`：日更主脚本（推送 pipeline/content/assets 时 daily.yml 也会跑）。
  拉日度 → 读销毁 → 拉估值 → 拉Arc → 出看板 → 拉宏观 → 写日志 → 出网站，结果提交回 `data/` 和 `site/`。
- `pipeline/宏观规则.py`：四层框架（L2 除外，见 `l2/`）（流动性 / 周期 / 筹码 / 情绪）的指标注册表、区间规则、层结论、预警、日志与周月复盘生成。
  每个指标 = 一条「判定序列」（原始或派生，如 13 周变化，W-FRI 对齐）+ 一张 cuts 区间表，卡片、详情页全历史图、正常波动范围都用它。
  L1 按《L1 宏观层数据维度规格》（2026-10-02，10-04 修订）：乐观度 / 信用 / 实际利率四态 / 情境格 / 净流动性闸门；
  L1-B 加密资金通道（只确认不预测）：稳定币主线（去重）/ 交易子弹（剔除 Tron + 含 Tron 并列）/ ETF / 升水 / 资金轮动矩阵；
  判定 = 顺风 / 中性 / 中性偏谨慎 / 逆风。规则改动写进 `RULE_CHANGES`（更正记录页自动展示），已写入的历史日志不改。
  日志里中英文字段并存（…EN），英文站直接读。
- `l2/`：L2 周期状态机（大叔给的方案，和《BTC周期层L2研究》§7 同一份代码，**规则别在网站里重写**）。`.github/workflows/l2-daily.yml`
  每天 UTC 02:17 跑 `l2/l2_daily.py`（Coin Metrics + bitview.space，需要 pandas）→ `data/l2/l2_latest.json` + `l2_history.json` → 出看板 → 出网站。
  缓存 `l2/cache/` 走 actions/cache，不进仓库。宏观页 L2 段、日志里的 L2 层结论 / 「L2」快照 / 状态切换预警都只读这两个 json；
  原 L2 单指标卡（MVRV / MVRV Z / Realized Price / NUPL / Mayer / Puell / Pi Cycle）2026-10-08 撤掉，旧链接 `_redirects` 301 到 /macro/#layer-2。
  云端会话用个人环境「uncleonchain」（放行 bitview.space、community-api.coinmetrics.io），本地能直接跑 L2 / L3 验证；Default 环境仍连不上。
  bitview 2026-10-31 前后升到 v0.13：参数 from→start、分龄 utxos_X_old_* → age_X_*、地址 addrs_* → balance_*、URPD 无 /dates，接口说明 bitview.space/openapi.json。
- `l3/`：L3 筹码层（依据《BTC筹码层L3研究》《L3网页数据维度规格》，2026-10-11）。`.github/workflows/l3-daily.yml` 每天 UTC 02:47 跑 `l3/l3_daily.py`
  （Coin Metrics + bitview，含 URPD `/api/urpd/all/{date}?agg=log500`）→ `data/l3/l3_latest.json`、`l3_history.json`（样本外，每天一行不回填）、`l3_series.json`（全历史）、
  `l3_conc.json`（筹码集中度：2012 年起每周日一张种子，每次最多补 14 分钟，之后每天追加）。只有三条通过检验：STH 成本 +1σ 压力区、STH 成本参考支撑、
  低波动 + 集中 = 大波动预警（只说幅度不说方向）；其余（筹码分布、STH 状态、交易所 / 大户 / 散户）只作描述，不许叫支撑 / 压力 / 信号。
  L3 层结论 = 价格位置 + 预警（`宏观规则.l3_verdict`），宏观页 L3 段 `出网站.l3_tab`，卡片指标读 `R.attach_l3`。参数在 `l3_daily.py` 顶部，改参数前先改研究文档。
- `l4/`：L4 情绪衍生品（《L4网页数据维度规格》，2026-10-22）。`l4-daily.yml` 每天 UTC 03:17 跑 `l4/l4_daily.py` → `data/l4/l4_latest.json` / `l4_history.json`。
  层结论读 `conclusion.level`（过热 / 偏热 / 中性 / 偏冷）+ 信号；`data_status` 非 ok 或 funding stale 时「今天不判断」。资金费率要 repo secret `COINALYZE_KEY`（BitMEX 在 Actions 里 403）。
  fng / hl_funding / hl_oi 已 retired；altseason、btc_dom 降为 L4 观察。宏观页 `l4_tab`。
- `coil/`：变盘预警 Volatility Coil（2026-11-30，PRD v1 + 回测任务单）。口径唯一实现 `coil/coil_core.py`：横盘 = 方案 B（截至当天最长连续多少天收盘振幅 ≤ 10%），合成 = 0.5 × 横盘天数分位 + 0.5 × 现价 ±5% 筹码集中度分位，再取合成值的扩张窗口历史分位；0–50 常规波动 / 50–75 波动收窄 / 75–90 压缩明显 / ≥90 压缩超九成。
  回测 `coil/coil_backtest.py`（手动，研究升版才跑）→ `coil/research/回测报告.md` + `data/coil/coil_backtest.json`：**压缩程度没有预测力**（首次进入 ≥75 后 30 天 ≥15% 单边 56%，普通日子 60%，分年代不稳），等级 = 描述读数，档位名不许用「变盘在即 / 一触即发」这类预测词。
  日更 `coil/coil_daily.py`（总调度 publish 里出看板之前跑，收盘 = 涨跌腿同源，取不到退回 l3_series）→ `data/coil/coil_latest.json` + `coil_history.json`（样本外，只追加）。页面：宏观页涨跌腿卡下 `出网站.coil_card`、详情 /macro/breakout-watch/ `build_coil`，全部静态直出，L3 预警单列、L4 资金费率只作独立方向参考不合成。
- `cal/`：事件日历。`cal-daily.yml` 每天 UTC 00:37 跑 `cal/cal_daily.py` → `data/cal/cal_latest.json`；页面 /calendar/、首页卡片、宏观页综合研判下「下一个：…」。CoinMarketCal / Coindar 没 key 就「未接入」。
  监管 / 立法二元表决（type=REG，`origin` = auto:sec / manual）。只收有官方日期、结果二元的表决 / 最终决定日，每条必须有官方来源，没钟点就不写 time_utc。
  ① SEC 对加密产品的最终批准 / 否决期限：`cal/reg_sec.py` 每天自动扫 Federal Register 官方接口（全文走 govinfo，federalregister.gov 全文链接会转人机验证），
  只认「designates … approve or disapprove」且没有「or institute proceedings」的；之后出了批准 / 否决令或撤回（FR 文件头 File No. 对上，或 SEC 页 WITHDRAWN）就不出。失败用上次结果并标 stale。
  ② 国会委员会表决会 + 总统签署期限：`cal/reg_congress.py` 每天自动扫 api.congress.gov（repo secret `CONGRESS_API_KEY`；云端环境 uncleonchain 存了同一个 key，代理注入 X-Api-Key，本地跑设 `CONGRESS_API_KEY=proxy-injected`）。
  只收参院 Business Meeting / 众院 Markup、Meeting（不收听证），会议标题或关联法案标题含加密关键词；签署期限 = 呈送总统后 10 天（星期日除外）。
  ③ 院会表决 / 外国议会表决：手工维护 `cal/reg_events.json`（每周一个定时云端会话核对一次），核对后改 `checked_utc`，不收的写进 excluded。超过 14 天没核对 data_status 提示。
  `btc.reg_status` = 各来源最后成功核对日（manual / sec_auto / congress_auto）。大叔的交易系统读 btc.events 里的 REG（48 小时叠加、事件窗口），别改 type 值。
- `leg/`：涨跌腿追踪 + 山寨轮动窗口（站长交付 `leg_data.py` + 设计稿；11-09 升 v3 / schema 3：BTC 永远在涨腿或跌腿之一，`direction` = up / down）。`leg-daily.yml` 每天 UTC 00:53 跑 `leg/leg_data.py`
  （2017-08-17 起币安现货 BTCUSDT 已收盘日线，data-api.binance.vision 优先，云端环境 uncleonchain 已放行币安三个域名；之前读仓库里的 `leg/leg_early_cache.csv` = Coin Metrics PriceUSD）
  → `data/leg/leg_latest.json`（schema 3）+ `leg_history.json`（全部腿逐条 + 分布 + 牛熊周期口径，详情页「全部行情」）→ 出网站复制到 `/data/`。历史核对：截至 09-27 共 5,916 天、305 条腿、牛涨 103 / 牛跌 99 / 熊涨 49 / 熊跌 54。
  11-09 升 schema 4：`alt_leg` = 山寨整体涨跌腿（币安成交额前 50～75 山寨币等权指数，每月 1 日重排，ALT_THR=15%；大叔定「简单逻辑」，按校准结果只加一条：
  B 结尾且 2026-06-11 起上市的代币化股票不入篮 `ALT_STOCK_FROM`，其余参数用脚本默认）。700 来个币的日线缓存 `leg/leg_alt_cache.csv`（~30MB，gitignore，走 actions/cache）。
  **11-30 大叔定：篮子改成固定 50 个**（`ALT_FIXED_N`，环境变量 `LEG_ALT_FIXED_N=0` 可回到旧版 50 进 / 75 留作对照）：每月 1 日按 30 日成交额中位取前 50（≥ 50 万美元/天），月中停牌 / 崩盘剔除后第二天由下一名补上，缺 K 线的日子沿用上一收盘；等权、链式，换币不跳点。按市值选没有历史市值（CoinGecko 免费只给一年），所以仍按成交额选。
  校准（11-30，同一份数据）：15% 阈值下完整腿 132 条（旧篮子 128），涨腿中位 15 天 / +26%、跌腿 16 天 / −28%，和旧篮子几乎一样，ALT_THR 不变。
  市值加权指数并行记录：`leg/alt_caps.py`（总调度 legcore、leg-daily 在 leg_data 前跑）→ `data/leg/alt_caps_history.json`（CoinGecko 流通市值，日期 = 当天收盘，自录只追加；**早于一年的补不回来**）；代码 → gecko id 先比币安价格、对不上不猜，人工改的在 `OVERRIDE`（TON = the-open-network，EPIC = epic-chain）。
  `leg_data.build_alt_index(..., caps)` 同时算等权和市值加权（单币封顶 10% `ALT_CAP_MAX`，成员有市值的 ≥ 80% 才算）→ `data/leg/alt_index.json`；详情页 /leg-tracker/ #altidx `出网站.alt_index_chart` 画两条线 + 从这一腿低点量的对标线（+15% 反转线、同阶段涨腿一半 / 九成）。卡片和换腿只用等权。
  卡片里的「山寨整体」模块是站点自写（`leg.js` 的 `altLegModuleHTML` / 文案 `LT`），只用百分比，不展示指数点位。校准用 `--alt-calib --alt-scan`（结果 `leg/leg_alt_report.txt`，不进仓库）。
  宏观页顶部（大叔 11-10 定）：「周期里的涨跌腿」图 `leg_cycle_chart`（价格按涨 / 跌腿分色，背景 = L2 状态，价格线用 l2_series 的 Coin Metrics 收盘）→「短期 · 波段」读数卡（只放 BTC 涨跌腿 + 山寨整体，
  山寨轮动窗口 11-13 起连详情页的读数卡也去掉，11-14 规律说明一节也撤掉；转换脚本 gen_leg.py 里有对应规则，设计稿换版不会带回来）→「长期 · 周期」四层综合研判 → 紧接「结合短期」`leg_short_context`（11-11 大叔定 A 方案：只摆历史位置和剩余空间，**不写买入 / 止盈等动作**；位置对比用 2010 起全部同类腿，剩余空间只用 2017-08 起的；长短期方向相反时多一句「不矛盾」）。卡片配色 11-10 起全用站点变量，不再用设计稿海报色。
  宏观页周期图下的「美联储与宏观泳道」（11-29）：`出网站.leg_cycle_lanes`（`fomc_load` / `fomc_phases` / `lane_series`）→ `chart.js` 的 `events` / `lanes`（和主图同一个 SVG、同一条横轴，只用灰度）；议息表 `data/macro/fomc_decisions.json`，每次议息后手动追加一行 [日期, bp, 区间]，区间自动推算核对；实际利率 = FRED DFII10，纳指 = 管线里的 NASDAQ100（不是 NASDAQCOM）。
  读数卡放宏观页最上面、四层综合研判之上（`leg_macro_card`，大叔 11-08 定：这是用户最直观的结论）+ 首页卡片（`leg_home_card`）；详情页 /leg-tracker/（`出网站.build_leg_tracker`，挂在宏观下，不单独占导航），都由 `leg/web/leg.js` 取数渲染（样式 `leg/web/leg.css`，全收在 `.lg` 下，变量 `--g-*`）。
  **数据字段、文案（T.zh / T.en）、STATS / ALT 统计数字、状态规则照设计稿，不许改**；统计只在研究文档升版时改并同步 `STATS_ASOF` + 更新日志。停更 = asof 比今天早 3 天以上（浏览器里判断）。
  卡片刻度（大叔 11-14 定）：`出网站.leg_scale` 按 L2 当前状态（L2_BULLISH 偏多 → 牛市阶段，否则熊市阶段，和「结合短期」同口径）取同阶段已走完的腿——BTC 2017-08 起、山寨整体指数 2018-08 起——写进站点版 `site/data/leg_latest.json` 的 `site_scale`（分位 + 全部天数 / 幅度，原始 data/leg 不动），`leg.js` 的 `dnScaleHTML` / `upScaleHTML` / `altScaleHTML` 画：幅度 = 四条分位线（只标「一半」「九成」，英文 Half / 9 in 10，不写 P90 这类行话）+ 一句「比 N 条里的 M 条走得久 / 跌得深」；天数 = 提示线（BTC 涨腿 89 天照设计稿；BTC 跌腿 45 天 `DN45`，假设级，证据是 2017 起 9 条，作废条件在详情页 #d45；山寨不画线）。配色照原回撤条（冷色渐深，超 P90 = 越界色 `--status-alert`，11-29 起不再用跌红 / 琥珀）。45 天线不进交易计划，要进先让 project 写进《操作规格》。
  换腿过渡期（11-28 大叔需求）：`leg_data.transition_outputs` → leg_history.json `transition`（每条腿 lag_days / band_days / revisit + dir×regime×era 统计表，剔除 2010-08-01 前 3 条伪腿，BTC 303 条）
  + leg_latest.json `transition_now`（当前极值已过 k 天的历史条件样本：确认比例 / 再等天数 / 再创新极值幅度，五组；当前腿同阶段排名）。只加字段、schema 不动；逐日状态 `daily_state` = scan_legs 逐步版（selftest 核对）。
  **页面 11-28 已下线**（大叔：信息没重点，要做成像涨跌腿卡那样放在卡片旁辅助判断，讨论定方案、大叔看过预览截图再上）；`leg_transition_html` / `leg_transition_method` 代码保留但不调用，json 字段照常生成。验收基准（11-27 收盘）已全部对上。
  设计稿换版时照原样拆：pure 函数 + STATS/T + 渲染片段原样搬进 leg.js，只改取数 / 预览删除 / 颜色变量。三个口径常量（THR_EQ / D0_INCLUDE_IGNITION / IGN_GAP）用脚本默认值，上线前 ACCEPTANCE 四个回放（--asof 2026-09-25～28）已全部对上；改规则先跑 `--selftest` 和回放。红线：不出现挂单 / 仓位 / 止损，不给个币名单。
- `core/`：核心选币观测台（大叔 2026-11-14 交付：Notion《核心标的基本面与叙事追踪》+ 原型 obs.html + volume_rank.py）。`core-daily.yml` 每天 UTC 04:13 跑 `core/core_daily.py`
  → `data/core/core_latest.json`（当前读数）、`series/<币>.json`（详情页走势）、`core_history.json`（评分 / 成交额排名每天一行，不回填）→ 出网站复制到 `/data/core/` 并注入 `gates`（`出网站.core_gates`：L2 状态熊底区 / 熊末→牛初才过、L1 净流动性闸门）。
  页面 /core/（`出网站.build_core`，hash 路由 #home / #rank / #coin/UNI / #volume / #market / #alerts / #findings / #method），由 `core/web/core.js` + `core.css` 渲染；首页卡片 `core_home_card`。
  来源：DefiLlama（手续费 / 收入 / 持有人收入 / DEX 成交额 / TVL）、币安现货日线（data-api）、U 本位永续 = data.binance.vision 公开归档（fapi 在美国 451；缓存 `core/cache/` 走 actions/cache，首次回填约 5 分钟）、CoinGecko 供给（云端环境已放行 api.coingecko.com）。
  人工登记全在 `core/core_config.json`（12 个观测池 T1–T3 + 18 个观察标的 W、叙事阶段、解锁、事件、证伪条件、风险记录、重大发现），Notion 有新核对就改这里。
  **评分研究立项（11-14 大叔定：没验证的不能用，但要立项研究、公开进度，不能静默撤掉）**：立项书 `core/research/评分研究立项.md`（页签 #research 原样渲染，`出网站.core_md`），阶段 M0–M5、判定标准写死在里面；研究出结论前页面不打分、不按分数排名，只摆读数 + 检验结论，分数只在后台记（`core_history.json`）。
  六问卡 = 《核心选币方法论》第 4 层 §5：一句话价值 / 商业竞争（反向逻辑）/ 价值捕获 / 筹码 / 驱动类型与阶段（1a/1b/1c、T0/T1/T2）/ 注意力与认知差；卡片十栏。核对过的答案写 `core_config.json` 的 `cards`，自动带入的只算草稿。
  建仓条件判定只用已验证 / 流程规则（`core.js` 的 `GRADE` / `HARD`：闸门 1/2/3、R1、R4）；R2 / R3 / R6 只作提示。页面只说「条件齐备 / 条件未齐 / 有硬条件未过」和风险提示，**不写买入 / 卖出**。
  数据请求的缓存版本号用 `generated`（不是数据日，同日重跑会被 CDN 缓存一小时，11-14 出过「篮子读不到」误报）。
  大叔 11-14 定：美股和黄金直接去掉——现货剔除 B 结尾且 2026-06-11 起上市的代币化股票 / ETF，合约只算币安现货有交易对的币（归档没有标的类型，SNDK、XAU 这类分不出来）。
  11-14 第二轮（大叔反馈）：成交额 = 币安全口径（`core/binance_vol.py`：全部现货交易对按当天收盘折美元，无 USDT 对的法币走 BTC 交叉；U 本位 USDT/USDC 保证金永续 + 交割；币本位 × 收盘），
  缓存 `core/cache/spot_pairs.json`、`fut_all.json`；榜单一张表，标签 regular / entrant / exit / new。等权篮子 = `leg_latest.json` 的 `alt_leg.basket.members`（和宏观页同一个）。
  评分回测 `core/score_backtest.py`（每周一在 core-daily 里跑，判定标准写在文件头，**跑完不许改标准**）→ `data/core/score_backtest.json`；第一轮 38 个币全部「未通过」（R、V 方向对不显著，C、D 无区分力）。
  外部复核包 `core/review/README.md`（给 Codex / Gemini / Grok 的分工和提示词）。拉盘复盘 = 大叔的龙头与轮动研究，原件 `core/research/`，`core/rotation_import.py` → `data/core/rotation.json`（静态快照，不日更）。
  待补维度：供给侧收入 / 日活（DefiLlama active-users，同接口带 GitHub 组织名和国库适配器）/ 国库（每周，`weekly.json` 缓存）/ 核心开发者（GitHub，Actions 的 GITHUB_TOKEN，沙盒 403）已接；代币激励只有付费源，待接入。
  「六问卡」原文在大叔的《核心选币方法论》里，网站还没有，等大叔给。
  选币规则 v1（11-14 大叔定，`core/research/选币规则_v1.md`，口径页公开）：`core/core_universe.py` + 配置 `core/core_classes.json` → `data/core/universe.json`、`universe_history.json`（每天冻结一份，不回改；错了改规则）。
  五大类 共识储备 / 主流公链 / 现金流有用（7 个子类）/ 博弈控盘（叙事 / 反身性 / 控盘）/ 注意力情绪；入场 = 币安上市 + 90 日成交额排名中位 ≤ 100，每类（子类）流动性前 3，共识全列，原观测池保留。页签 #list，首页摘要卡替换原「埋伏仓候选」。
  机制拆解卡（博弈控盘型，先 TAO / WLD）：`tools/core_mech/mech.py`（只在 Actions 跑：taostats 要原始 Authorization 头、Etherscan key 在 URL 里）→ `data/core/mech.json`，页面 #mech/TAO。静态事实出自 `core/research/TAO_WLD供给与排放核查_20261114_codex.md`。
  **CoinMarketCap data-api 不许用**（安全审查拦过）。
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
  每周复盘定时任务 trig_01Us4KZPynk7ohXsPbGAoFLN（每周一新加坡 09:47，新会话）：跑 weekly.py → 写结论 → 推 main（Notion 交给 Actions；会话有 Notion 工具也可以直接写）。
  看板（大叔 11-14 定：没补证的也要马上能看到，不能藏）：最上面「新发现」（3 天内新进、不分状态）→ 已补证 → 待补证，全部展开；卡上标补证来源（Claude 自动 / Codex）。
  **每日自动补证 11-15 起改用 Grok API**：`alpha/grok_research.py` 在 alpha-daily 里跑（alpha_daily → 补证 → opps 并入），key = repo secret `XAI_API_KEY`，预算 `alpha_config.grok`（每天 daily_usd、每月 monthly_usd = 5，大叔定超过 5 美元要告诉他：到线就停、工作流最后一步标红），花费账本 `data/alpha/research_cost.json`，结果 `alpha/review/grok_<日期>_checks.json`（reviewer = grok-auto），机器检查拒绝要一手证据、分数要来源。手动试跑 `alpha-research-try.yml`（只打印）。
  原定时会话（下一行）挂不上仓库、推不上去（11-15 实测 403），已停用：
  每日自动补证 trig_01T8oc3EhUfm7KVqLxWzcdhM（每天新加坡 13:47，Sonnet，新会话）：按 `data/alpha/research_queue.json`（opps.py 每天生成，排序 新发现 → 可投资 → 收入高，含给 Codex 的提示词和交付格式）取前 8 个，
  交 `alpha/review/auto_<日期>_checks.json`（reviewer = claude-auto），推 main 触发 alpha-daily 重算。研究文件可直接带 `scores`（M A F E G T TM TE，每个带 why / src）和 `entry`，opps.py 优先采用。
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
- 左侧菜单（大叔 11-29 定，`出网站.NAV_MAIN` / `NAV_SUB` / `NAV_PARENT`）：终端总览 / 宏观仪表盘 / 发射台矩阵 / 龙头选币 / Alpha 雷达（下挂「选币来源」：聪明钱 / AI Agent / RWA）/ Web3研报（原「分析报告」，/reports/ 不变）/ 解读日志。
  聪明钱、AI Agent、RWA 是 Alpha 雷达的选币来源，不占一级，面包屑挂在 Alpha 雷达下；事件日历并进终端总览（首页「未来 7 天」卡片点进 /calendar/，在页时高亮终端总览）。URL 都不变。
  聪明钱 /smart-money/ 先放原板块轮动（`build_rotation` 输出到这里，/rotation/ 留 meta refresh 跳转页，轮动文章面包屑指向聪明钱）；聪明钱自己的数据源上线后加在同一页。
- `smartmoney/`：聪明钱板块（2026-11-15 立项，**大叔定先立项做框架、暂不开发网站**）。立项书 `smartmoney/research/立项书.md`（S0 待大叔确认）：定位 = 可核验地址组的链上行为追踪，不是钱包榜；
  不叫任何地址「聪明」（H1 样本外检验通过前不出「信号」、不排序），个人钱包只收本人公开认领的，第三方标签只作线索（E3 只进候选）。S0 定稿前不写采集代码、不出本板块页面（/smart-money/ 目前放原板块轮动，见上条），`alpha/sources.json` 的 `site_smartmoney` 保持 planned。
- 发射台活动温度（`pipeline/周期观察.py` 数据与热潮识别、`周期仪表盘.py` 展示）：每日更新。序列 = 研究快照 `content/cycle/snapshot.json`（截至 2026-10-17，sha256 在 manifest）+ 之后接 `发射台矩阵.json`「历史」的类目合计；热潮规则重算快照区间 27 轮逐字段对上（对不上会打 ⚠️）。
  仪表盘 `周期仪表盘.hero` 放在矩阵页最上面（先看温度再看细节），周期页 /launchpad/cycle/ 看这一轮、各阶段时长、历史；全站统一叫「发射台活动温度」，颜色用 `--cyc-*` 变量，文案要大白话。「钱在哪」= `出网站.money_where`。
- **发射台北极星（大叔 12-01）= 尽早发现新台子起量 + 它的币**（起因：Montra 11-26 第二波放量、MONTRA 几天涨几倍，页面没提醒）。
  起量预警 `pipeline/发射台预警.py`（跑日更在 拉平台深度 之后）→ `data/发射台预警.json`：起量 = 近 3 天日均手续费 ≥ $5K 且 ≥ 前 14 天日中位 3 倍；连续 10 天没起量且 7 日均 < 峰值一半 = 一波结束，再起量 = 第 N 波；
  重点 = 上线 ≤ 180 天平台的第 2、3 波，提醒 = 第 1 波 / 老平台超上一波峰值，观察 = 其余；单日尖峰（前后 2 天只有 1 天 ≥ $5K）降为观察；币价异动 = own 币 7 天 ≥ +100% 且手续费没起量。
  **v2（12-01 同日）级别 = 波次类型 × 规模档**（`LEVEL` 表；规模 = 这一波峰值 3 日均占全赛道同期份额：手续费 大 ≥3% / 中 ≥1% / 小 ≥0.2% / 微，链上新币 ≥5% / 1% / 0.3%）。
  链上发币起量：`发射台名录.collect()` 实体合并各链工厂逐日新币（0 当没扫到），门槛 300 个/天；老平台（> 180 天）链上「首波」按老平台；同 slug 手续费也在起量就并进那条（字段 `链上`），没上 DefiLlama 的单列（id `oc:<key>`）。
  **页面（12-01 大叔定稿）**：两个页签做成信息卡（`出网站.lp_head`，像 Alpha 雷达）——「赛道大盘」/launchpad/（温度 hero 原样，只把底部说明收进 ⓘ `tidy=True` → 全网手续费汇总趋势（前 12）→ 跨链排行）、
  「新币挖掘」/launchpad/radar/（`build_launchpad_radar`：起量预警 → 链上新币监控 → 新上榜 → Arc）。卡上直接写重点 / 提醒条数和第一条。起量卡 `lpa_item`：左平台起量大数字 + 45 天小图（序列色），右平台币现价 + 30 天价格图（涨跌色），虚线 = 起量日，卡片底色静默只留左轨。
  关注池 12-01 上线当天撤掉（和汇总趋势图重复）。手机上长周期图默认滚到最右（UI_JS）。
  `事件` 第一次出现时冻结（当时读数 + 币价，只追加，之后 30 / 90 天对账），`回看` = 历史起量后 own 币 +7 / +30 天 / 至今（样本小，只作描述）。改规则升 `RULES_VERSION`。
  `出网站.lpa_card`：终端总览 full=False 前 4 条，新币挖掘页 full=True 带规则和回看。
  平台深度 `pipeline/拉平台深度.py` → `data/平台深度.json`：有二级页的平台拉 DefiLlama dailyRevenue / dailyHoldersRevenue；平台币 = DefiLlama 协议详情的 symbol / gecko_id / address，人工修正 `config/launchpad_tokens.json`
  （kind own / parent / eco / none，只有 own 算市盈率）；行情 DexScreener 最深池，逐日收盘 CoinGecko（有 id）或 GeckoTerminal 同池；`快照` 每天一行只追加。
  平台二级页 `出网站.platform_deep_html` = 原日更看板维度的通用版（当日 / 7 日均 / 收入与分账 / 矩阵份额 / 距峰值 / 近 7 天表 / 走势 / 今日异常 / 平台币与估值 / 起量记录）；PUMP / STONK / PONS 估值仍用 拉估值.py 的 burn-adjusted。
  矩阵页 12-01 减法：去掉 KPI 卡、生态份额条、当日变化拆解、深度追踪表和走势；汇总趋势前 12（`LP_TOP_N`，颜色 s1–s8、s10–s12，s9 = 其他）；排行加「平台币 · 7 天」列和平台币筛选；链上新台监控 + 新上榜移到底部「新台子线索」。
  拉日度.FOCUS 5 家和 /launchpad/report/ 文字解读不动（出看板.py 原样）。
- 发射台长周期（2026-10-29）：`周期观察.long_view` / `coverage`。全部历史 2021-09-18 起只作背景，比高低只用可比段（`COMPARABLE_FROM` = 2024-03-01，pump.fun 开始报数；之前只有 1–6 家融资型平台报数）；
  长周期读数只作描述（距最高、常态下沿 Q05 的倍数、可比段最低），不合成分数、不贴季节。近期温度仍是 730 天 Q05–Q95（≥365 天）。覆盖 < 95% 时第一屏提示。
- 发射台「量的质量」（2026-11-15，发射台板块 → Alpha 接口，约定见大叔给的《接口约定：发射台板块 → Alpha 雷达》）：`pipeline/平台质量.py`（日更，名录之后）→ `data/onchain/平台质量.json`（按 DefiLlama slug：发币 / 发币人 / 存活 / 交易者 / 事件，拿不到 null）
  + `平台质量_history.json`（存活批次查过不再查，只追加）。工厂 → slug 用 `发射台名录.collect()` 的合并结果；存活 = `拉链上新台.py` 每工厂每天留的 30 个 `存活样本`（11-15 起，之前用 3 个样本拼 7 天），
  7 天后逐个币查 GeckoTerminal `/tokens/{a}/pools`（批量接口和 DexScreener 都看不到 Four.meme 曲线池）。GeckoTerminal 限速狠：日更里只给 2 分钟（`SURV_TIME`），
  总调度 refresh.yml 另开 `lpquality` job 新机器跑 20 分钟，publish 里 `SURV_TIME=0` 用本次链上数据重算发币数；最久没查的平台先查，查完一个落盘一次。事件人工登记 `config/launchpad_events.json`（必须带官方出处）。平台页 `出网站.platform_quality_html`；交易者 / 刷量待接入。
  交易者 / 发币人试点（11-16）：`pipeline/平台交易者.py`（总调度 lpquality job，先于存活查询，限 8 分钟）读 Four.meme TokenManager2 / Flap BSC Portal 的买卖 + 创建事件（BSC 公共节点 publicnode，一天 ~19 万块），合约下单的换成 tx.from（7702 委托钱包算钱包）→ `data/onchain/平台交易者.json`（逐日只追加），逐日地址集合在 `pipeline/cache/traders/`（actions/cache）算 7 天去重，攒满 7 天才出 7d。
  **公共节点日志只留 25～30 小时（11-23 实测）、更早的块静默返回空**：空段改走 Alchemy（`ALCHEMY_KEY`，只取日志，按哈希查发起钱包仍走公共节点），两边都空整天不记；有 key 往回补 7 天，新的日子先扫、两家的昨天都扫完再回补；逐笔查发起钱包 8 路并发（`TRADERS_WORKERS`，11-30 实测约 2300 笔 / 秒；Flap 一天已约 30 万笔），剩余预算不够扫一整天（按 `耗时秒` 估）就不开扫。11-16～11-22 因 am 档没跑、pm 档 08:30 扫昨天时前半天已被清，缺了 11-16 / 19 / 21 / 22。只算内盘，毕业后 DEX 成交不算；前 10 按笔数，成交额口径待接入。
- `aiagent/`：AI Agent 赛道监控（2026-11-14 大叔定为重点赛道：全面监控发展情况和机会，现有东西保留）。/ai-agent/ 四个页签（`出网站.build_ai_agent`，`aia_head`）：
  赛道总览 `aia_overview`（读 `data/aiagent/`）/ 币安 Agent ID /ai-agent/agent-id/（`agent_id_body`，就是原来的 /ai-agent/ 内容）/ 发射台功能卡 /ai-agent/launchpads/（Codex v2 的 18 张卡 + 功能矩阵，
  `aiagent/research/launchpad_cards_v2.json` 写入即冻结；BNB 门禁平台卡片附本站链上读数 `aia_card_live`）/ 研究进度 /ai-agent/research/（`aiagent/research/研究进度.md`，缺口 G1–G10）。首页卡片 `aia_home_card`。
  `aiagent-daily.yml` 每天 UTC 05:13 跑 `aiagent/aiagent_daily.py` → `aiagent_latest.json`、`fees_series.json`（四层逐日手续费全历史）、`aiagent_history.json`（CoinGecko 分类市值等每天一行，11-14 起自录不回填）。
  四层 = 发行（发射台）/ 服务（Agent 雇 Agent、x402、推理额度）/ 资管（DeFAI）/ 框架，口径和协议归层在 `aiagent_config.json`，DefiLlama「AI Agents」类目新收录的自动并入 commerce 层；
  Flap / Four.meme / Pump.fun 全平台数只作参照不进合计（Codex 同口径）。环比看去峰（各 30 天窗口去掉最高一天），前 30 天 < $1,000 不显示环比。监控地图 + 生命周期事件 `aiagent_registry.json`（只收有日期和出处的，待核日期在 open_items）。
  分工同 Alpha：查证和找数据源交 Codex，任务包 `aiagent/review/README.md`（A1 服务层真实性 · A2 x402 / ERC-8004 数据源 · A3 ACP 逐日服务收入 · A4 非 BNB 发射台使用量 · A5 时间线与 C 级证据升级 · A6 框架清单），结果回 `aiagent/review/*.json`。
  Codex v2 报告在 /reports/2026-11-12-ai-agent-launchpad-v2/。红线：手续费 ≠ 服务收入，不打分排名，不写买卖。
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
- 时间口径（2026-11-06 定）：后端统计一律 UTC+0，数据按 UTC 完整日（UTC 0 点收盘）对齐，价格用收盘价（L2 / L3 只取 < 今天的日子）；
  前端显示按语言区域换算：中文站新加坡时间（UTC+8，`SG_TZ`），英文站美东时间。钟点用 `出网站.TT`，收盘 `TCLOSE`，UTC 日截止 `TDAY`，日历列表 `TLOC`。别写裸「UTC hh:mm」或「北京时间」。
- 交易所 + ETF 持币：`拉宏观.fetch_etf_hold`（TFTC data.json，`totalNetAssetsUsd / btcCloseUsd`）→ `etf_btc`；注册表 `etf_hold` / `exetf_sum` 在 L3「交易所与现货 ETF 持币」组，只作描述。
- **全站协作闭环（大叔 11-15 定：一边一个定时任务）**：`pipeline/任务清单.py`（总调度 publish、alpha-daily 里跑）→ `data/tasks.json`（全站待办：各板块 `BOARDS` 函数出，标 who = codex / claude / 大叔、deliver、ref、items、P1–P3）、
  `data/check_report.json`（已交补证 / 登记文件的机器检查）、`data/tasks.md`（人读版）。Codex 定时任务（提示词在 `AGENTS.md` 第 4 节）每天先修检查问题、再做 who=codex 的待办、推 main；
  who=claude 的由 Claude 每周会话处理：专用会话 session_01C74RrhK6YMDJjQGM6VVKh4（挂了仓库，能推），定时任务 trig_01K7j1VLXJoeurE6WEtvNvCX 每周一新加坡 17:23 唤醒，顺带写 Alpha 周复盘结论（原周复盘定时 trig_01Us4KZPynk7ohXsPbGAoFLN 挂不上仓库，已停用）。
  推送补证后「补证检查」工作流（review-validation.yml，单独并发组，只提交 tasks / check_report 三个文件）马上重算；check_report 的 summary 区分 已查证 / 证据不足 / 缺来源 / 格式错 / 过期。新板块接入 = 在 BOARDS 加函数；任务包 README 里 `## 标题 → \`交付文件\`` 自动进待办、文件出现即完成。
- **所有 workflow 共用 concurrency 组 `daily-pipeline`**：排队中的会被新排进来的取消，手动触发一次只排一个。
  提交步骤在 `pull --rebase -X theirs` 之后会比对：运行期间 main 上 pipeline / leg / config / content / assets 有改动，就用最新代码重出一次网站再推（2026-11-10 出过旧代码出的页面盖掉新版的事）。本地出网站会删掉 `site/data/launchpad/*`，提交前 `git checkout -- site/data/launchpad`。别用 git stash（出过丢改动的事）。
- **指标注册表**（M12）= `宏观规则.REGISTRY`：每条带 层 / 组 / 序 / 状态（live · pending · retired；自录的满 90 天前自动「记录中」）/ cuts（tone 即 bias：up 顺风 · neutral · dn 逆风 · warn 留意）/
  fmt / 出处 / 界（边界文字）/ 解读。宏观页各 Tab 的卡片分组、待接入占位卡、详情页、上一个 / 下一个、口径页指标表、停用说明页全部从它生成——改层的数据维度只改注册表 + 数据。
  L2 六个「估值与持有者」指标读 `data/l2/l2_series.json`（`R.attach_l2` 挂到 S 上）。
- `config/`：`composite.json` 综合研判短句表（附录 D，四层合成，`pipeline/综合研判.py` 拼接）、`site.json`（定时任务说明；时间从 workflow cron 读）、
  `glossary.json` 术语表与标签定义（G7）、`l1_rules.json`（宏观总文档 §10.2 逐条照抄）。改措辞只改配置。
- `content/changelog.json`：更新日志（附录 B）。**每次上线新功能 / 改口径都在最前面加一条**（`notify: true` 才弹窗；`data` 类带 `corrections_anchor` 并在 `RULE_CHANGES` 里加原因）。
- 全历史数据：`site/data/series/<id>.json`（归档，截至上月末，每月 1 日重写；数据源回改时重写）+ `<id>.recent.json`（本月）。
  构建时和上一版比较，7 天以前的数据变动 > 0.5% 记进 `data/data_revisions.json`（更正记录页展示）。`site/data/latest.json` = 全站当前读数唯一来源。
- 页面上的「当前读数」一律读本次构建的最新值（`G["RS"]`），日志只在日志页和标「日志 · 冻结」的位置出现；统计窗口规则在 `宏观规则.stats_window`（D3）。
- `pipeline/出网站.py` + `pipeline/网站样式.py`：中英双语（英文挂 /en/，`T(中, 英)` 包所有文案）、深 / 浅主题（CSS 变量，
  别写死颜色）、面包屑、交互走势图（`chart_div` + /data/*.json）。指标详情页 /macro/<key>/。
- `data/解读日志/{日,周,月}/`：写入即冻结。同日重跑且核心缺失变少才覆盖并标「补录」。
- `content/posts/<macro|rotation|narrative>/`：手写文章（.md 或整篇 .html）；`content/journal/<日期|周|月>.md`：人工点评。
- `content/reports/`：分析报告（新报告放进来后跑 `python3 pipeline/出报告PDF.py` 生成浅色 PDF，报告页「下载 PDF」按语言给）。大叔给排好的浅色 HTML（中文 `<slug>.html`，英文 `<slug>.en.html`），iframe 原样嵌入、不加摘要框；
  深色版出网站时自动生成（颜色明度翻转），不用手调。元信息写 `<!--meta-->`（含 `分类:` BTC / MEME / RWA / AI Agent，报告页按它筛选），流程见目录 README。
- `assets/`：头像、favicon、og 卡（`pipeline/做图标.py` 生成），`assets/vendor/html2canvas.min.js` 由 Actions 自托管。
- 呈现原则（2026-10-22 减法）：方法论放使用指南或 ⓘ 悬浮说明（页头 `p.lede` 自动变 ⓘ，要平铺的写 `lede keep`；图表 `note` 也变 ⓘ）。
  各层卡片按注册表 level 分层：核心 = 大卡 + 青柠左边线；辅助 = 虚线小卡无走势；没有核心的组折进「辅助与观察（不进本层判定）」。
- **视觉层级硬规则（大叔 11-30，记牢，别再犯）**：一屏里**总结论**（如宏观页「综合研判」）必须是最醒目的那个框——加框、加左色条、字号最大最粗，像一级标题；层结论 / 卡片是二级；说明、入口、研究依据这类辅助文字**不许和结论用同一种框和字号**（11-30 出过「四层框架来源」入口框和综合研判框长得一样的错）。改版前先问：用户第一眼看哪？第二眼？没有分层的就是没做完。
- **宏观页结构（11-30 改版）**：BTC 宏观仪表盘 = ①价格周期图（单行控件：范围 / 复位 /「美联储与宏观」开关默认关，打开出泳道 + `fed_btc_compare` 各美联储阶段 BTC 同期涨跌表 /「图例与说明」弹窗 `cyc_dialog`，文案大叔定稿）→ ②短期 · 波段：BTC 涨跌腿 / 变盘预警 / 山寨整体一排三卡（`.st3`，CSS order 排位，leg.js 渲染两张）→ ③BTC 四层框架：研究依据一行 `method_entry` → 综合研判主框 `.fhero` → 四张层卡片 `framework_cards`（结论 / 两个关键读数带位置条 / 次要读数 / 进完整指标）→ 结合短期 → 页签完整指标（L1 卡片流 `cards_flow`，判定明细 / FAQ 默认折叠；L2 只保留状态机卡，不再叠 layer_head）。
  涨跌腿卡 11-30 大叔要求破例改了设计稿文案：BTC 卡去掉英文小字和「45 天提示线」那行字（超同阶段九成的天数改成进度条紫色斜纹，45 天标记悬停看说明）；山寨卡副标题一行「币安成交额前 50～75 名山寨币等权 · 今日 N 个」，剔除说明进悬停。中文站页头小标题自动去掉纯英文段（`zh_eyebrows`）。
- **综合研判一句话（11-30 大叔定）**：「大周期定调」+ 连接词（宏观与大周期反向「但」、同向「且」、其余「不过」）+ 宏观 / 筹码 / 短期里有信号的几条；宏观中性只在已有别的补充时放句末；没有补充就只说大周期。不写「方向偏多 / 向上 / 向下」，L4 统一叫「温度」，L1「·警戒」不进一句话和标签（只在 L1 依据 / 分段里）。措辞全在 `config/composite.json`，拼接在 `pipeline/综合研判.py`。
- **视觉 = `docs/UI规范.md`（UI 规范 v2.1，2026-11-29 定稿，改样式前先读）**：变量唯一来源 `网站样式.py` 顶部 tokens 块，新代码只用新名（`--bg-surface` `--text-primary` `--signal-up` `--status-alert` …），旧名只是别名。
  底 #05070c、卡片 #0b0e17、涨 #12e5b8、跌 #ff456e、越界 #cf6bff（刻度超九成专用，不用跌红）、品牌青柠 #a3e635（只用于导航当前项、主按钮、焦点环、页签选中）。
  浅色主题（太阳 / 月亮按钮切换）的配色在 `网站样式.py`。左侧常驻导航，每个板块独立 URL（方便推特直链）；子页面顶部有面包屑。

## 待办（按优先级）

1. 核对 2026-10-02 L1 改版后的 Actions 首跑：FRED 新序列（NASDAQ100 / VIXCLS / T10YIE / BAA10Y / NFCI / BAMLH0A0HYM2 / WTREGEN）、
   DefiLlama 稳定币分组（附注里有实际匹配到的币）、ETF（haturatu 镜像）、CME 升水（Yahoo 合约代码能否取到）是否都通；
   乐观度 z 在 2026-09-25 应约为 +0.49、净流动性约 $5.77T（研究报告 §7.1），对不上就查口径。
2. 宏观 v2：Coinglass（多空比 / 爆仓，需 key）、Deribit 期权 P/C 与 IV。2026 年底复核净流动性闸门（规格 D1）。
3. Alpha 雷达：等 Codex T4（待核验 18 个补缺口 → `alpha/review/t4_checks.json`）和 T5（Bybit / Upbit 替代源）；EIPs / GitHub 版本源要 key（可用 Actions 的 GITHUB_TOKEN）。
