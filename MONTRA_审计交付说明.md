# MONTRA 链上闭环审计 · 交付说明（给 Gemini 复核用）

分支：`claude/modest-turing-0djx3w`（未合 main）。日期：2026-12-17。

## 1. 前端公式 Bug
- 旧文案：「总手续费 × 50%（协议留存）× 70%（回购）= 70.0%」，算式与结果对不上。
- 底层实际计算：**DefiLlama 协议收入 × 70%**（`pipeline/出网站.py`，`cap = 回购比例`），从未乘 50%。
- 已改：按协议收入的规则（MONTRA、PONS）现在显示「DefiLlama 协议收入 × 70%（回购）= 收入的 70.0%」。
- 任务单里的 35%（50%×70%）**不是正确口径**，已作废。

## 2. 正确口径（官方文档转述，montramarkets.xyz/docs/protocol）
- Uni v4 协议费 = **交易额的 0.4%（40 bps）**，进 ProtocolFeeVault。
- 该协议费三分：**70% 回购销毁 / 25% 金库 / 5% 质押者**。
- 回购额 = 交易额 × 0.4% × 70% = **交易额的 0.28%** = 协议收入 × 70%。
- 注意：官方页面（montraxyz.com、montralaunch.com）我这边抓取返回 403/402，口径来自 Grok 转述，核验状态标「official_docs_secondhand」。

## 3. 合约地址（Elysium L2，Chain ID 99901；均已用 RPC 核对为链上合约）
| 名称 | 地址 | 备注 |
|---|---|---|
| MONTRA | `0x063F7Cc5339f92a5FD7BaF3D22233044FdA1F327` | 供应约 8.66 亿 |
| TokenBurner | `0x2b3220ac1a644dc74a5725dd1ea0f5116e617c45` | 链上查得：BuybackFiller 同笔交易转入 MONTRA，再转 0x0 销毁 |
| BuybackFiller | `0xd679C6D3946887A88A43787a9A957b96dC1598e6` | `Bought` topic0 `0x065896a8…2e02f` |
| ProtocolFeeVault | `0x775f596B9D78aDDC48cAf7fC5316D79d2D4Fa68E` | |
| FeeMarket | `0xdbB80C888F5653B24918711FA72C03F049289DD7` | |
| Registry | `0xF1E2FA75422F889e565F3142bdbf60B28dce2aa7` | |
| KNTQ | `0xe45a355d9e9cad2ad85f2d03e3ee3102a036acf0` | |
| 40% 巨鲸 | `0x85ef5add0140bb2c8dd752655d7d2694bff6d235` | 余额 369,997,500，占供应 42.7%；是否 Safe 多签**未验证**；「疑似 25% 空投 + 15% 运营聚合多签」**未证实**，官方无公开说明 |
| S2 空投 Vault | `null` | `pending_tge_claim`，未公布 |

## 4. 链上闭环结果（近 30 日，`data/onchain/montra_audit.json`）
- 理论回购：$772,063（协议收入 × 70%）
- 链上实付：$758,448（TokenBurner→0x0 销毁枚数 × 当日收盘价）
- 兑现率 E_30 = **98%**，`data_quality: onchain`
- 最大回购间隔 43.2 小时；巨鲸 7 日变化 0
- 状态：**黄灯**，唯一原因：日协议收入连续 7 日 < $25K（近日约 $4–6K/天）
- `pool_kntq_depth_usd`、`s2_airdrop_claimed_pct`：暂为 `null`
- 降级规则保留：缺地址 / 缺收盘价 / 链上读取失败 → `gray` + `unknown` + 「待接入」

## 5. 代码与测试
- `config/protocol_rules.montra.json`（规则与地址）
- `pipeline/montra_audit.py`（理论 → 实付 → E，红黄绿状态机，R1 巨鲸转出、R2 连续 7 日零回购）
- `tests/test_montra_pipeline.py`：9 项 pytest 全过（70% 口径、0.28% 交易额、分账之和必须为 1、缺地址降级、R1/R2 红灯、黄绿灰）

## 6. 已知局限，请复核
1. 区块时间用每 25,000 块采样 + 线性插值，只用于归日和间隔，误差分钟级。
2. `ProtocolFeeVault.owed` 是 view 函数不是事件；`FeeMarket.Take` 未接；只核对了链上可见的 `Bought` 与 `Burned`。
3. 「$25K 日协议费」阈值是否应对协议收入而非交易额，请确认；按现值会长期黄灯。
4. 尚未挂进每日调度（`跑日更.py`）、前端徽章未接。
5. 巨鲸是否多签、阈值多少，需 Elyscan 验证。
