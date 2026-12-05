"""验收 4 组（方案 V1.2 §六）。运行：python3 core/leaders/test_leaders.py（不联网；第 4 组读 data/leaders/current/，先跑 leaders_daily.py）。"""
import datetime as dt, json, os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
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
for p in (68.80, 65.46, 44.00, 43.95, 40.00, 30.00, 0):
    s, r = E.floor_status(p, a), E.rr_adj(p, a)
    print(f"  P={p}: {s} rr={r}")
check("44.00 不发散，受 0.20P 保护（≈9.77）", abs(E.rr_adj(44.0, a) - 86 / 8.8) < 1e-9 and E.rr_adj(44.0, a) < 10)
check("UI 封顶显示 >10:1", E.rr_display(E.rr_adj(44.0, a)) == "9.77 : 1" and E.rr_display(11.0) == ">10 : 1")
check("43.95 / 40.00 → FLOOR_BREACHED 且 rr=null", all(E.floor_status(p, a) == "FLOOR_BREACHED" and E.rr_adj(p, a) is None for p in (43.95, 40.0)))
check("FLOOR_BREACHED 另列压力底参考赔率", E.rr_stress_ref(40.0, a) is not None and E.rr_stress_ref(68.8, a) is None)
check("30.00 → STRESS_BREACHED 且 rr=null 且 P1", E.floor_status(30.0, a) == "STRESS_BREACHED" and E.rr_adj(30.0, a) is None and E.evaluate(inp(30.0), CFG)["state"] == "VETO_OR_BREACH")
check("P=0 不崩溃", E.rr_adj(0, a) is None and E.floor_status(0, a) == "INVALID_PRICE" and E.pct_to(0, 65.46) is None)
check("P>=130 目标达成，停用正向赔率", E.floor_status(130, a) == "TARGET_REACHED" and E.rr_adj(131, a) is None)
check("68.80 → rr 2.46；距第 1 档 -4.85%", round(E.rr_adj(68.8, a), 2) == 2.46 and round(E.pct_to(68.8, 65.46), 2) == -4.85)
check("三档触发价由公式反推 = 65.46 / 58.29 / 50.00", [E.tier_price(r, a) for r in (3, 5, 8)] == [65.46, 58.29, 50.0] == A["tier_trigger_prices"])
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
check("$260 / $300 / $340 均 P2", all(E.evaluate(inp(p), CFG)["state"] == "TAKE_PROFIT_ZONE" for p in (260, 300, 340)))
r = E.evaluate(inp(200.0, buckets={"FLOW": "GREEN", "LEVERAGE": "GREEN", "FUNDAMENTAL": "GREEN"}), CFG)
check("$200 + 3 桶全绿：超估值帽不亮 P4（WAIT）", r["state"] == "WAIT" and "EV_CAP_EXCEEDED" in r["reason_codes"], r)
r = E.evaluate(inp(120.0, buckets={"FLOW": "GREEN", "LEVERAGE": "GREEN", "FUNDAMENTAL": "YELLOW"}), CFG)
check("$120 宏观中性 + 2 桶绿 + 均线 → P4", r["state"] == "RIGHT_TREND_ZONE", r)
check("宏观逆风 $120 不亮 P4", E.evaluate(inp(120.0, 0.5, buckets={"FLOW": "GREEN", "LEVERAGE": "GREEN", "FUNDAMENTAL": "GREEN"}), CFG)["state"] == "WAIT")
W1 = {"FLOW": "NA", "LEVERAGE": "GREEN", "FUNDAMENTAL": "YELLOW"}   # 仅 1 桶为绿，不触发 P4
check("$68.80 → WAIT，下一动作左侧第 1 档", E.evaluate(inp(68.8, buckets=W1), CFG)["state"] == "WAIT" and E.next_trigger(68.8, "WAIT", a, [{"tier": i + 1, "trigger_price": p} for i, p in enumerate(A["tier_trigger_prices"])])[1] == 65.46)
check("P≥130 且过热 4/6 → P2", E.evaluate(inp(140.0, overheat={"rsi": True, "ma50": True, "r7": True, "ratio30": True, "oi7": False, "stable7": False}), CFG)["state"] == "TAKE_PROFIT_ZONE")
check("过热 3/6 → 不进 P2", E.evaluate(inp(140.0, overheat={"rsi": True, "ma50": True, "r7": True, "ratio30": False, "oi7": None, "stable7": None}), CFG)["state"] != "TAKE_PROFIT_ZONE")
check("新变红动态红灯 ≥2 → P1；已知结构红灯不占一票", E.evaluate(inp(60.0, new_dynamic_reds=2), CFG)["state"] == "VETO_OR_BREACH" and E.evaluate(inp(60.0, known_structural_reds=3), CFG)["state"] == "LEFT_VALUE_ZONE")
check("致命候选 → P1", E.evaluate(inp(60.0, fatal=[{"id": "x"}]), CFG)["state"] == "VETO_OR_BREACH")
check("7 日 SOL/BTC 跌 >15% 不亮 P3", E.evaluate(inp(60.0, ratio7_pct=-16, buckets=W1), CFG)["state"] == "WAIT")
check("5% 迟滞：已在 P3 时 $67（>65.46、<68.73）仍 P3；无历史则 WAIT", E.evaluate(inp(67.0, buckets=W1), CFG, "LEFT_VALUE_ZONE")["state"] == "LEFT_VALUE_ZONE" and E.evaluate(inp(67.0, buckets=W1), CFG)["state"] == "WAIT")
check("P2 迟滞：已在 P2 时 $250 仍 P2", E.evaluate(inp(250.0), CFG, "TAKE_PROFIT_ZONE")["state"] == "TAKE_PROFIT_ZONE" and E.evaluate(inp(250.0, buckets=W1), CFG)["state"] == "WAIT")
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
