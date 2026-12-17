# uncleonchain · 给 Claude 的项目说明

链上大叔研究台（uncleonchain.com）：个人 web3 链上数据情报终端。大叔（仓库主人）给方向，Claude 操盘：自己判断、做完、提交推送，少回头问人。

## 工作方式（每条都要做到）

1. **动页面 / 样式 / 文案前，先读**：`docs/UI规范.md`、`docs/SEO规范.md`「板块约定」、`docs/表达规范.md`、要改的板块的 `docs/板块/<板块>.md`。发预览前按 `docs/改版自查.md` 逐条过，结果附在截图后面。
2. **看得见的改动（版面、交互、导航、文案）先推工作分支、发预览截图，大叔说「上」才进 `main`**。数据、管线、修 bug、文档直接 commit + push `main`，不开 PR。Cloudflare Pages 从 `site/` 部署，1～2 分钟上线。
3. 推送前本地跑 `LP_DATA=$PWD/data LP_OUT=$PWD/build python3 pipeline/出网站.py`（末尾 SEO 检查基线 0 条警告），Playwright 截图自查（Chromium 在 /opt/pw-browsers/chromium）：桌面 + 手机 390 宽 + 浅色。
4. 先方案后代码；先做减法再加东西；新东西和已有模块重复就不加。
5. 数字先核对再说；拿不到真实数据标「待接入」，不编、不拿近似值冒充。
6. 只给数据和过程记录，不写买卖建议；文案言简意赅，第一层只放结论和一句话，解释进 ⓘ / 折叠。**例外（大叔 12-05 定）：龙头选币「核心标的决策台」（/core/#leaders）是大叔自用实盘看盘，北极星 = 让大叔挣钱，不面向客户，文案直接用仓位 / 分批加 / 止盈 / 冻结加仓等操作词；其余板块照旧。**
7. 用中文沟通，回复也要短。
8. 新增不可再生数据（自录历史、人工登记）、新 secret、新放行域名，同步 `docs/备份方案.md`。Notion 每个板块一个独立入口页，登记在备份方案 §1.1。
9. 上线新功能 / 改口径：`content/changelog.json` 最前面加一条（`notify: true` 才弹窗；`data` 类带 `corrections_anchor` 并在 `RULE_CHANGES` 写原因）。

## 全站约定

- **视觉**：变量唯一来源 `网站样式.py` 顶部 tokens，新代码只用新名。涨跌色只给价格 / 收益 / 净流入出；状态用 `--status-*`：用标签 + 加粗 / 文字色区分，**不用左侧竖色条、不整卡着色**，大面积强调会压视觉；图表序列 `--chart-*`；青柠只给导航当前项、主按钮、焦点环、页签选中。
- **层级硬规则**：一屏里总结论最醒目（抬升底 + 强边框 + 最大最粗）；层结论 / 卡片二级；说明、入口、依据不许和结论同框同字号。
- **时间**：后端一律 UTC 完整日、收盘价；前端中文站新加坡时间、英文站美东。钟点 `出网站.TT`，收盘 `TCLOSE`，UTC 日截止 `TDAY`；别写裸「UTC hh:mm」或「北京时间」。
- **页面**：一律走 `出网站.emit` / `page()`（head、sitemap、JSON-LD 统一在出网站做）；实体要有真实路径；首屏数字写进 HTML。中英双语 `T(中, 英)`，英文挂 /en/。
- **冻结**：解读日志、各板块 `*_history.json` / 台账 / 冻结事件只追加不回改；错了改规则、写更正记录。「当前读数」一律读本次构建最新值（`G["RS"]`）。
- **定时**：总调度 `refresh.yml`（Cloudflare Worker 准点 dispatch：UTC 00:05 / 08:30 / 09:50 补跑）；大叔交易程序新加坡 19:00 读 `/data/status.json`，pm 档别加重活。改钟点要同时改 wrangler.toml、worker.js 的 SLOTS、`config/site.json`。
- **并发**：所有 workflow 共用 concurrency 组 `daily-pipeline`（refresh、agent-id 各自单独组）。本地出网站会删 `site/data/launchpad/*`，提交前 `git checkout -- site/data/launchpad`。别用 git stash。
- **协作**：Codex 推 `codex/review` 分支，Claude 审核后并 `main`（AGENTS.md）。全站待办 `pipeline/任务清单.py` → `data/tasks.json`；Claude 每周会话 session_01C74RrhK6YMDJjQGM6VVKh4（定时 trig_01K7j1VLXJoeurE6WEtvNvCX，每周一新加坡 17:23；含 SOL 决策台 DAT mNAV 补录，待办 `core:mnav-weekly:*`）。
- **不许用**：CoinMarketCap data-api（安全审查拦过）。

## 板块索引（细节在 `docs/板块/`）

| 板块 | 代码 → 产出 | 页面 | 红线 / 要点 |
|---|---|---|---|
| 调度与发布 | `refresh.yml`、`pipeline/跑日更.py` | — | 见 `调度与发布.md` |
| 宏观仪表盘 | `pipeline/宏观规则.py`、`l2/` `l3/` `l4/` `coil/` → `data/l*/`、`data/coil/` | /macro/ | L2 规则别在网站重写；L3 只有三条过了检验，其余只描述；变盘预警没有预测力，档位不许用预测词；综合研判措辞只改 `config/composite.json` |
| 涨跌腿 | `leg/leg_data.py`、`leg/alt_caps.py` → `data/leg/` | 宏观页卡片、/leg-tracker/ | 设计稿的字段 / 文案 / 统计不许改；不出现挂单 / 仓位 / 止损 |
| 事件日历 | `cal/cal_daily.py` → `data/cal/` | /calendar/ | 每条要官方来源；REG 的 type 值别改（交易系统读） |
| 发射台矩阵 | `pipeline/拉日度.py` → `发射台预警.py` / `拉平台深度.py` / `平台质量.py` → `data/` | /launchpad/（赛道大盘）、/launchpad/radar/（新币挖掘）、/launchpad/platforms/<slug>/ | 北极星 = 新台起量 + 它的币；预警事件首次出现冻结；只描述不建议 |
| 龙头选币 | `core/core_daily.py` → `data/core/`；决策台 `core/leaders/` → `data/leaders/` | /core/（Tab 1 核心标的决策台、Tab 2 海选排行榜） | 海选榜：评分没验证前不打分不排名，不写买入 / 卖出；决策台：大叔自用，可直接写操作词，阈值标「初值·未回测」 |
| Alpha 雷达 | `alpha/alpha_daily.py`、`alpha/opps.py` → `data/alpha/` | /alpha/ | 只研究正规项目，不做打狗；综合分标「未经回测检验」；不写买卖 / 仓位 / 止损 |
| AI Agent | `aiagent/aiagent_daily.py`、`tools/agent-id-cloud` | /ai-agent/ | 手续费 ≠ 服务收入；U = 没取到，不当 0 |
| 聪明钱 | `smartmoney/`（只有立项书） | /smart-money/（暂放板块轮动） | S0 定稿前不写采集、不出页面 |
| 网站结构 | `pipeline/出网站.py`、`网站样式.py`、`config/`、`content/` | 全站 | 菜单、呈现原则见 `网站.md` |

## 待办（按优先级）

1. 核对 2026-10-02 L1 改版后的 Actions 首跑：FRED 新序列、DefiLlama 稳定币分组、ETF（haturatu 镜像）、CME 升水；乐观度 z 在 2026-09-25 应约 +0.49、净流动性约 $5.77T，对不上就查口径。
2. 宏观 v2：Coinglass（多空比 / 爆仓，需 key）、Deribit 期权 P/C 与 IV。2026 年底复核净流动性闸门（规格 D1）。
3. Alpha 雷达：等 Codex T4（`alpha/review/t4_checks.json`）和 T5（Bybit / Upbit 替代源）。
