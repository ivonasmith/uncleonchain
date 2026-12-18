"""验收 4 组（方案 V1.2 §六）。运行：python3 core/leaders/test_leaders.py（不联网；第 4 组读 data/leaders/current/，先跑 leaders_daily.py）。"""
import datetime as dt, json, os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "unified"))
import leaders_engine as E, leaders_events as EV   # noqa: E402

CFGALL = json.load(open(os.path.join(HERE, "leaders_config.json"), encoding="utf-8"))
A = CFGALL["assets"][0]
CFG = dict(CFGALL, **{k: A[k] for k in ("anchors", "tier_trigger_prices", "base_cap_pct", "r_discount_per_red", "ev_cap_multiple", "ratio_7d_max_drop_pct", "overheat")})
a = A["anchors"]
OK = []


def check(name, cond, extra=""):
    OK.append(bool(cond))
    print(("✓ " if cond else "✗ ") + name + (f"  {extra}" if not cond else ""))


def inp(price, mult=0.8, regime="NEUTRAL", **kw):
    d = {"price": price, "close": price, "price_age_h": 0.1, "macro": {"available": True, "multiplier": mult, "age_h": 3}, "anchor_age_d": 14,
         "new_dynamic_reds": 0, "known_structural_reds": 1, "fatal": [], "ratio7_pct": 3.0, "above_ma50": True, "ratio_above_ma30": True,
         "buckets": {"FLOW": "NA", "LEVERAGE": "GREEN", "FUNDAMENTAL": "GREEN"}, "overheat": {"rsi": False, "ma50": False, "r7": False, "ratio30": False, "oi7": None, "stable7": None}}
    d.update(kw)
    return d


print("— 1 数学边界")
for p in (68.80, 60.74, 44.00, 43.07, 40.25, 30.00, 0):
    s, r = E.floor_status(p, a), E.rr_adj(p, a)
    print(f"  P={p}: {s} rr={r}")
check("44.00 不发散，受 0.20P 保护（≈7.88）", abs(E.rr_adj(44.0, a) - (113.75 - 44.0) / 8.8) < 1e-9 and E.rr_adj(44.0, a) < 10)
check("UI 封顶显示 >10:1", E.rr_display(E.rr_adj(44.0, a)) == "7.93 : 1" and E.rr_display(11.0) == ">10 : 1")
check("43.07 / 41.00 → FLOOR_BREACHED 且 rr=null", all(E.floor_status(p, a) == "FLOOR_BREACHED" and E.rr_adj(p, a) is None for p in (43.07, 41.0)))
check("FLOOR_BREACHED 另列压力底参考赔率", E.rr_stress_ref(41.0, a) is not None and E.rr_stress_ref(68.8, a) is None)
check("30.00 → STRESS_BREACHED 且 rr=null 且 P1", E.floor_status(30.0, a) == "STRESS_BREACHED" and E.rr_adj(30.0, a) is None and E.evaluate(inp(30.0), CFG)["state"] == "VETO_OR_BREACH")
check("P=0 不崩溃", E.rr_adj(0, a) is None and E.floor_status(0, a) == "INVALID_PRICE" and E.pct_to(0, 65.46) is None)
check("P>=113.75 目标达成，停用正向赔率", E.floor_status(113.75, a) == "TARGET_REACHED" and E.rr_adj(131, a) is None)
check("68.80 → rr 1.75；距第 1 档 -11.7%", round(E.rr_adj(68.8, a), 2) == 1.75 and round(E.pct_to(68.8, 60.74), 1) == -11.7)
check("三档触发价 = 60.74 / 54.85 / 50.92（对压力底的 3 / 5 / 8 : 1，与统一价格尺同源）", A["tier_trigger_prices"] == [60.74, 54.85, 50.92] and [E.tier_price(r, a) for r in (3, 5)] == [60.74, 54.85])
import core_unified_calc as U   # noqa: E402
UPAR = json.load(open(os.path.join(HERE, "unified", "core_unified_params.json"), encoding="utf-8"))
uc0 = U.scenario_card("SOL", UPAR["assets"]["SOL"], UPAR, UPAR["global"])
check("配置锚点 = 统一价格尺（压力底 / 深压力底 / 弱牛 / EV / 止盈 / 档位）", all(abs(x - y) < 0.011 for x, y in zip((a["bear_floor"], a["stress_floor"], a["weak_bull"], a["ev_target"], *a["take_profit_tiers"], *A["tier_trigger_prices"]),
      (uc0["D"]["used"], uc0["D_deep"]["used"], uc0["weak"], uc0["ev"], *[t["price"] for t in uc0["take_profit"]], *[t["price"] for t in uc0["tiers"]]))))
check("R4 阈值 = 60 / 33.3（U2）；止盈第 3 档是信号档", (A["r4"]["red_above_pct"], A["r4"]["yellow_above_pct"], a["take_profit_signal"]["price"]) == (60, 33.3, None))
check("止盈四档 = 163.10 / 203.88 / 262.50 / 459.38（EV÷1.25、EV、基准锚、乐观锚），之后下一动作 = 信号档", a["take_profit_tiers"] == [163.1, 203.88, 262.5, 459.38] and E.next_trigger(500.0, "TAKE_PROFIT_ZONE", a, [])[1] is None and "提前执行" in E.next_trigger(500.0, "TAKE_PROFIT_ZONE", a, [])[0])
check("兑现档规则：只有高于 EV 的情景锚能进档；弱牛 / 尾部（≤ EV）进档直接报错", E.validate_take_profit(a, {s["id"]: s["price"] for s in uc0["scenarios"]}) and all(t["price"] >= uc0["ev"] / 1.25 - 1e-9 for t in uc0["take_profit"]) and not any(abs(s["price"] - t["price"]) < 1e-6 for s in uc0["scenarios"] if s["id"] in ("tail", "weak") for t in uc0["take_profit"]))
try:
    E.validate_take_profit(dict(a, take_profit_tiers=[163.1, 113.75]), {"weak": 113.75}); check("弱牛价写进兑现档被拒", False)
except ValueError:
    check("弱牛价写进兑现档被拒", True)
check("Z5 内过热 ≥ 4/6 → 提前执行下一档（early_exec）；未过热不提前", E.evaluate(inp(210.0, overheat={"rsi": True, "ma50": True, "r7": True, "ratio30": True, "oi7": False, "stable7": False}), CFG).get("early_exec") is True and E.evaluate(inp(210.0), CFG).get("early_exec") is False)
check("统一价格尺·SOL：12-17 收盘 56.11 → Z1，距深水上沿 +8.3%，赔率 4.42 : 1", (lambda c: (c["zone"], round(c["pct_to_z1_top"] * 100, 1), round(c["odds_w_d"], 2)))(U.scenario_card("SOL", UPAR["assets"]["SOL"], UPAR, UPAR["global"])) == ("Z1", 8.3, 4.42))
bad = [{"base_weight_pct": 30}, {"base_weight_pct": 30}, {"base_weight_pct": 30}]
try:
    E.validate_weights(bad); check("非法权重（合计 ≠100%）被拒", False)
except ValueError:
    check("非法权重（合计 ≠100%）被拒", True)
check("配置权重合计 100%", E.validate_weights(A["left_tiers"]))
pg = E.position_guidance(CFG, 1, 0.5)
check("参考仓位上限 = 100×0.75^1×0.5 = 37.5", pg["effective_cap_pct"] == 37.5)

print("— 2 状态机与合规")
r = E.evaluate(inp(60.0, 0.5, "HEADWIND_ALERT"), CFG)
check("宏观逆风 + $60 → P3 左侧参考（不禁止）", r["state"] == "LEFT_VALUE_ZONE", r)
check("$380 保持 P2 🟠", E.evaluate(inp(380.0), CFG)["state"] == "TAKE_PROFIT_ZONE")
check("$163.10 / $203.88 / $260 均 P2（止盈挂区位线）", all(E.evaluate(inp(p), CFG)["state"] == "TAKE_PROFIT_ZONE" for p in (163.1, 203.88, 260)))
r = E.evaluate(inp(150.0, buckets={"FLOW": "GREEN", "LEVERAGE": "GREEN", "FUNDAMENTAL": "GREEN"}), CFG)
check("$150 + 3 桶全绿：超估值帽（203.88÷1.5=135.9）不亮 P4（WAIT）", r["state"] == "WAIT" and "EV_CAP_EXCEEDED" in r["reason_codes"], r)
r = E.evaluate(inp(120.0, buckets={"FLOW": "GREEN", "LEVERAGE": "GREEN", "FUNDAMENTAL": "YELLOW"}), CFG)
check("$120 宏观中性 + 2 桶绿 + 均线 → P4", r["state"] == "RIGHT_TREND_ZONE", r)
check("宏观逆风 $120 不亮 P4", E.evaluate(inp(120.0, 0.5, buckets={"FLOW": "GREEN", "LEVERAGE": "GREEN", "FUNDAMENTAL": "GREEN"}), CFG)["state"] == "WAIT")
W1 = {"FLOW": "NA", "LEVERAGE": "GREEN", "FUNDAMENTAL": "YELLOW"}   # 仅 1 桶为绿，不触发 P4
check("$68.80 → WAIT，下一动作左侧第 1 档", E.evaluate(inp(68.8, buckets=W1), CFG)["state"] == "WAIT" and E.next_trigger(68.8, "WAIT", a, [{"tier": i + 1, "trigger_price": p} for i, p in enumerate(A["tier_trigger_prices"])])[1] == 60.74)
check("Z5（P≥203.88）且过热 4/6 → P2（第 3 档信号档）；弱牛 113.75 以上不再单凭过热亮 P2", E.evaluate(inp(113.8, overheat={"rsi": True, "ma50": True, "r7": True, "ratio30": True, "oi7": False, "stable7": False}), CFG)["state"] != "TAKE_PROFIT_ZONE" and E.evaluate(inp(210.0, overheat={"rsi": True, "ma50": True, "r7": True, "ratio30": True, "oi7": False, "stable7": False}), CFG)["state"] == "TAKE_PROFIT_ZONE")
check("过热 3/6 → 不进 P2", E.evaluate(inp(150.0, overheat={"rsi": True, "ma50": True, "r7": True, "ratio30": False, "oi7": None, "stable7": None}), CFG)["state"] != "TAKE_PROFIT_ZONE")
check("新变红动态红灯 ≥2 → P1；已知结构红灯不占一票", E.evaluate(inp(60.0, new_dynamic_reds=2), CFG)["state"] == "VETO_OR_BREACH" and E.evaluate(inp(60.0, known_structural_reds=3), CFG)["state"] == "LEFT_VALUE_ZONE")
check("致命候选 → P1", E.evaluate(inp(60.0, fatal=[{"id": "x"}]), CFG)["state"] == "VETO_OR_BREACH")
check("7 日 SOL/BTC 跌 >15% 不亮 P3", E.evaluate(inp(60.0, ratio7_pct=-16, buckets=W1), CFG)["state"] == "WAIT")
check("5% 迟滞：已在 P3 时 $62（>60.74、<63.78）仍 P3；无历史则 WAIT", E.evaluate(inp(62.0, buckets=W1), CFG, "LEFT_VALUE_ZONE")["state"] == "LEFT_VALUE_ZONE" and E.evaluate(inp(62.0, buckets=W1), CFG)["state"] == "WAIT")
check("P2 迟滞：已在 P2 时 $157（≥163.10×0.95）仍 P2；无历史则不是 P2", E.evaluate(inp(157.0), CFG, "TAKE_PROFIT_ZONE")["state"] == "TAKE_PROFIT_ZONE" and E.evaluate(inp(157.0, buckets=W1), CFG)["state"] == "WAIT")
# 12-05 站长定：自用实盘看盘，直接用操作词；这里改验「文案和方案映射表一致 + 动作词到位」
check("状态文案与方案映射表一致", [E.PUBLIC[k][1] for k in ("INSUFFICIENT_DATA", "VETO_OR_BREACH", "TAKE_PROFIT_ZONE", "LEFT_VALUE_ZONE", "RIGHT_TREND_ZONE", "WAIT")] == ["数据过期 / 资料不足", "风险熔断 / 逻辑重审", "过热 / 兑现观察区", "深值赔率区（左侧参考）", "趋势共振区（右侧参考）", "观察等待"])
check("操作指导带动作（冻结加仓 / 分批止盈 / 补足仓位上限）", "冻结加仓" in E.PUBLIC["VETO_OR_BREACH"][2] and "分批止盈" in E.PUBLIC["TAKE_PROFIT_ZONE"][2] and "仓位上限" in E.PUBLIC["RIGHT_TREND_ZONE"][2])

print("— 数据源解析（固定样本）")
import leaders_sources as S, leaders_daily as D
f = {"data": [{"fundingRate": "-0.0001"}]}; o = {"data": [{"oiUsd": "100000000"}]}
now_ms = 1_800_000_000_000
liq = {"data": [{"details": [{"ts": str(int(now_ms - 3600e3)), "posSide": "long", "sz": "1000", "bkPx": "50"}, {"ts": str(int(now_ms - 7200e3)), "posSide": "short", "sz": "2000", "bkPx": "50"}, {"ts": str(int(now_ms - 30 * 3600e3)), "posSide": "long", "sz": "9999", "bkPx": "50"}]}]}
r = S.parse_okx_leverage(f, o, liq, 1.0, now_ms)
check("OKX：费率年化 = 8h×3×365；24h 清算只算窗口内；占 OI 比例", abs(r["funding_ann_pct"] - (-0.01 * 3 * 365)) < 1e-9 and r["liq_long_usd"] == 50000 and r["liq_short_usd"] == 100000 and abs(r["liq_pct_oi"] - 0.15) < 1e-9, r)
check("OKX：空响应不崩", S.parse_okx_leverage(None, None, None, 1.0, now_ms) == {})
etf = S.parse_etf_csv("Date,A,B,Total\nSeed,1,2,3\n01 Dec 2026,1.5,0.0,1.5\n02 Dec 2026,,,\n03 Dec 2026,-2.0,0.0,-2.0\n")
check("ETF CSV：跳过 Seed 与整行空（休市）", etf == {"2026-12-01": 1.5, "2026-12-03": -2.0}, etf)
rev = S.parse_rev({"protocols": [{"name": "pump.fun", "category": "Launchpad", "total30d": 60, "total60dto30d": 100}, {"name": "Jupiter", "category": "Dexs", "total30d": 30, "total60dto30d": 40}, {"name": "X", "category": "Lending", "total30d": 10, "total60dto30d": 10}]}, {"Launchpad"}, ["pump"])
check("非 Meme REV：占比 40%，环比 −20%", abs(rev["nonmeme_share"] - 40) < 1e-9 and abs(rev["nonmeme_chg30d"] - (-20)) < 1e-9, rev)
cn = [{"pubkey": "a", "version": "4.4.2"}, {"pubkey": "b", "version": "26.11.1"}, {"pubkey": "c", "version": "0.1.1"}, {"pubkey": "d", "version": None}]
va = {"current": [{"nodePubkey": k, "activatedStake": v} for k, v in (("a", 80), ("b", 15), ("c", 3), ("d", 2))]}
cl = S.parse_clients(cn, va)
check("客户端占比：4.x = Agave 系，26.x / 0.x = Firedancer 系，无版本单列", (round(cl["agave_pct"]), round(cl["firedancer_pct"]), round(cl["unknown_pct"])) == (80, 18, 2), cl)
check("桶合并：有红即红 / 全绿才绿 / 全缺 NA", D.combine(["GREEN", "RED"]) == "RED" and D.combine(["GREEN", None]) == "GREEN" and D.combine(["GREEN", "YELLOW"]) == "YELLOW" and D.combine([None, "NA"]) == "NA")

print("— 统一价格尺：许可与 BTC 卡")
check("许可：宏观逆风 + R4 结构红 → 受限（宏观逆风 · R4 结构红）", U.permission(True, ["R4 结构红"], 0, 1)["text"] == "受限（宏观逆风 · R4 结构红）")
check("许可：事件红或红灯 ≥2 → 暂停；全无 → 放行", U.permission(False, [], 1, 1)["level"] == "PAUSE" and U.permission(False, ["R4 结构红"], 0, 2)["level"] == "PAUSE" and U.permission(False, [], 0, 0)["level"] == "OPEN")
bc = U.run(UPAR)["BTC"]
check("BTC 卡：Z1 深水区，MVRV < 1，两年读数取 0.8–0.9 档", bc["zone"] == "Z1" and bc["current_band"]["band"] == "0.8–0.9" and bc["current_band"]["median_x"] == 7.07)

print("— 3 隔离与降级")
now = dt.datetime(2026, 12, 4, 12, 0, tzinfo=dt.timezone.utc)
tmp = tempfile.mkdtemp()
def card(body):
    p = os.path.join(tmp, "e.json"); open(p, "w").write(body); return EV.load_card(p, now)
check("Grok 429 / 非法 JSON / 缺文件 / 超时 → 事件扫描暂不可用（不报无事件）",
      all(c["scan_status"] == "UNAVAILABLE" and c["message"].startswith("事件扫描") for c in (card("{not json"), card('{"scan_status":"ERROR_429"}'), EV.load_card(os.path.join(tmp, "none.json"), now), card("[]"))))
check("成功扫描且无事件才显示近期无重大事件", card('{"scan_status":"OK","scanned_at_utc":"2026-12-04T00:30:00Z","events":[]}')["message"] == "近期无重大事件")
check("扫描结果过期 → 不可用", card('{"scan_status":"OK","scanned_at_utc":"2026-12-01T00:30:00Z","events":[]}')["scan_status"] == "UNAVAILABLE")
c = card('{"scan_status":"OK","scanned_at_utc":"2026-12-04T00:30:00Z","events":[{"event_title":"t","impact_type":"MACRO_BETA","triggered_at_utc":"2026-12-04T00:00:00Z","trigger_value":"24h 12%","source_urls":["https://x"]}]}')
check("事件卡仅 4 个只读字段、无 red_team_hit", c["active"] and "red_team_hit" not in c and c["impact_label"] == "大盘 Beta 拖累")
check("现价超 2h → P0 ⚪", E.evaluate(inp(60.0, price_age_h=2.5), CFG)["state"] == "INSUFFICIENT_DATA")
check("宏观超 14 天 / 估值锚超 120 天 → P0", E.evaluate(inp(60.0, macro={"available": True, "multiplier": .8, "age_h": 400}), CFG)["state"] == "INSUFFICIENT_DATA" and E.evaluate(inp(60.0, anchor_age_d=121), CFG)["state"] == "INSUFFICIENT_DATA")
check("宏观读数不可用 → P0（不假定档位）", E.evaluate(inp(60.0, macro={"available": False, "multiplier": 0, "age_h": None}), CFG)["state"] == "INSUFFICIENT_DATA")
g = lambda **k: EV.gate(k.get("ledger", {}), "SOL", now, k.get("trigger", "anomaly"), 100, k.get("spent", 0))
check("Grok 门控：每日合并 / 6h 冷却 / 单币日上限 3 / 月预算硬顶",
      g(trigger="daily")[0] and not g(ledger={"SOL": {"last": "2026-12-04T09:00:00Z", "day": "2026-12-04", "n": 1}})[0]
      and not g(ledger={"SOL": {"last": "2026-12-04T01:00:00Z", "day": "2026-12-04", "n": 3}})[0] and not g(spent=100)[0] and g(ledger={"SOL": {"last": "2026-12-04T01:00:00Z", "day": "2026-12-04", "n": 2}})[0])
check("异动阈值 max(10%, 2.5σ)", EV.anomaly(12.4, 4.0, 0) and not EV.anomaly(9, 4.0, 0) and EV.anomaly(11, 6.0, 0) is False and EV.anomaly(1, 1, 7.5))

print("— 4 单源一致性")
cur = os.path.join(os.path.dirname(os.path.dirname(HERE)), "data", "leaders", "current")
if os.path.isdir(cur):
    s = json.load(open(cur + "/radar_summary.json", encoding="utf-8"))
    cc = json.load(open(cur + "/coins/solana.json", encoding="utf-8"))
    it = s["items"][0]
    check("同一 snapshot_id", s["snapshot_id"] == cc["snapshot_id"])
    check("现价 / rr / 灯态 / 有效期一致", (it["current_price"], it["rr_adj"], it["decision_state"], it["valid_until_utc"]) == (cc["valuation"]["current_price"], cc["valuation"]["computed"]["rr_adj"], cc["decision_switch"]["state"], cc["valid_until_utc"]))
    check("总表条数 ≤ 10（白名单封顶）", len(s["items"]) <= 10)
else:
    print("  （data/leaders/current 不存在，跳过；先跑 leaders_daily.py）")
site = os.path.join(os.path.dirname(os.path.dirname(HERE)), "site", "core", "index.html")
if os.path.exists(site):
    h = open(site, encoding="utf-8").read()
    check("页面默认 Tab 1，Tab 2 懒加载（#core 带 data-lazy）", 'id="leaders"' in h and 'data-lazy="1"' in h)
print(f"\n{sum(OK)}/{len(OK)} 通过")
sys.exit(0 if all(OK) else 1)
