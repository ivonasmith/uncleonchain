"""NEAR V2.1 验收：① 模型与部署包基准输出逐项对账 ② 离线假数据跑通采集管线（含取数失败降级）③ 合规扫描。
python3 core/leaders/near/test_near.py           # 只跑 ①③ 和离线管线，不联网
"""
import json, math, os, re, sys, tempfile, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import near_model as M     # noqa: E402

BASE = json.load(open(os.path.join(HERE, "near_baseline_v2.1.json"), encoding="utf-8"))
REF = json.load(open(os.path.join(HERE, "near_v2.1_validation_reference.json"), encoding="utf-8"))
CFG = BASE["model_parameters_v2_1"]
OK = []


def check(name, got, want, tol=1e-9):
    ok = (got == want) if not isinstance(want, float) else (got is not None and abs(got - want) <= tol)
    OK.append(ok)
    print(("✓ " if ok else "✗ ") + name + ("" if ok else f"  got={got} want={want}"))


# ① 参数与基准
check("V2.1 参数锁定", M.check_params(CFG), [])
check("实体中本聪 = 9", BASE["governance_and_security_metrics"]["entity_clustered_nakamoto"], M.ENTITY_NAKAMOTO)
for key, p, ref in (("audit", 2.893, "2026-11-21T23:59:59Z"), ("live", BASE["market_snapshot"]["live_price_usd"], "2026-12-17T13:18:00Z")):
    got = M.valuation(p, CFG, ref)
    want = REF["audit_2026_11_21" if key == "audit" else "live_2026_12_17"]
    check(f"{key} EV", got["ev_2029_usd"], want["ev_2029_usd"])
    check(f"{key} EV/P0", got["ev_multiple"], want["ev_multiple"])
    check(f"{key} 3:1 线", got["review_line_3to1_usd"], want["review_line_3to1_usd"])
    check(f"{key} 弱牛/尾部", got["odds"]["weak_bull_vs_tail"], want["odds"]["weak_bull_vs_tail_0_75"])
    check(f"{key} 基准/尾部", got["odds"]["base_vs_tail"], want["odds"]["base_vs_tail_0_75"])
    check(f"{key} 状态", got["model_a"]["status_label"], want["model_conditions" if False else "model_a_conditions"]["status_label"])
    for h, v in want["horizon_annualized_dual_basis"].items():
        check(f"{key} {h} 算术", got["horizon_annualized_dual_basis"][h]["arithmetic_ev_annualized_pct"], v["arithmetic_ev_annualized_pct"])
        check(f"{key} {h} 几何", got["horizon_annualized_dual_basis"][h]["geometric_log_annualized_pct"], v["geometric_log_annualized_pct"])
check("EV = $5.0335", M.valuation(2.0, CFG, "2026-12-17")["ev_2029_usd"], 5.0335)
check("3:1 线 = $1.47", M.valuation(2.0, CFG, "2026-12-17")["review_line_3to1_usd"], 1.47)
check("≤ $1.47 时弱牛/尾部 ≥ 3:1", M.valuation(1.47, CFG, "2026-12-17")["odds"]["weak_bull_vs_tail"] >= 3.0 - 1e-9, True)
check("现价 ≤ 尾部 → 赔率不计算", M.valuation(0.7, CFG, "2026-12-17")["odds"]["weak_bull_vs_tail"], None)
y = M.holder_yields(CFG)
ry = REF["holder_real_share_yields_path_a"]
for yr in ("2027", "2028", "2029"):
    check(f"{yr} 不质押份额", y[yr]["unstaked_share_chg_pct"], ry[yr]["unstaked_share_chg_pct"])
    check(f"{yr} 原生质押份额", y[yr]["native_5pct_share_chg_pct"], ry[yr]["native_stake_5pct_share_chg_pct"])
    check(f"{yr} LST 份额", y[yr]["lst_overlay_5pct_share_chg_pct"], ry[yr]["lst_overlay_5pct_share_chg_pct"])
    check(f"{yr} NRR 份额", y[yr]["etf_nrr_9952_share_chg_pct"], ry[yr]["etf_nrr_9952_share_chg_pct"])
    check(f"{yr} NRR 每份额币数", y[yr]["etf_nrr_per_share_near_growth_pct"], ry[yr]["etf_nrr_9952_per_share_near_growth_pct"])

# 滚动 90 日：Sep–Nov 月度 → $22.32M（部署包口径）
days = []
for m, tot in (("2026-09", 1.84e6), ("2026-10", 2.19e6), ("2026-11", 1.55e6)):
    n = {"2026-09": 30, "2026-10": 31, "2026-11": 30}[m]
    days += [(f"{m}-{d:02d}", tot / n) for d in range(1, n + 1)]
r = M.rolling_90d(days[1:])            # 10-02…11-30 不够 90 天 → 去掉 09-01 后正好 90 天窗口末端 11-30
check("滚动 90 日窗口 = 90 天", r["days"], 90)
check("不足 90 天返回 None", M.rolling_90d(days[-30:]), None)
check("Sep–Nov ×4 = $22.32M", round(sum(v for _, v in days) * 4), 22320000)

# ② 离线管线：假数据 + 第二次运行模拟全部取数失败
import near_daily as N   # noqa: E402
tmp = tempfile.mkdtemp()
N.OUT = tmp
N.DATA = tmp
d0 = dt.date(2023, 1, 1)
mk = lambda f: [((d0 + dt.timedelta(days=i)).isoformat(), f(i)) for i in range(1440)]
fake = {"NEARUSDT": mk(lambda i: 2 + math.sin(i / 40)), "BTCUSDT": mk(lambda i: 40000 + 100 * i), "SOLUSDT": mk(lambda i: 100 + i / 10), "TAOUSDT": mk(lambda i: 300 + i / 5)}
N.klines = lambda s, iv, st: fake[s] if iv == "1d" else fake[s][::7]
N.llama_daily = lambda k: [(d, 60000.0) for d, _ in fake["NEARUSDT"][-400:]]
N.near_validators = lambda: {"active_validators": 300, "account_level_nakamoto": 10, "top5_stake_pct": 22.0}
N.depth_2pct = lambda p: {"bid_usd": 1, "ask_usd": 1}
N.spot = lambda path: {"price": "2.32525"}
N.S.okx_leverage = lambda *a: {"funding_8h_pct": 0.01, "funding_ann_pct": 10.95, "oi_usd": 1.5e8}
N.main()
pg = json.load(open(os.path.join(tmp, "page.json"), encoding="utf-8"))
check("离线：6 份 API 都写出", sorted(f[:-5] for f in os.listdir(tmp) if f.endswith(".json") and f not in ("page.json", "daily_cache.json")),
      sorted(["supply", "yields", "valuation", "signals", "red-team", "microstructure"]))
check("离线：EV/P0", pg["api"]["valuation"]["ev_multiple"], 2.1647)
check("离线：gate 枚举", pg["gate_status"] in ("BLOCKING", "NON_BLOCKING"), True)
check("离线：envelope", all(k in pg["api"]["signals"] for k in ("schema_version", "as_of_utc", "stale", "source", "raw_hash")), True)
check("离线：stale = false", pg["api"]["valuation"]["stale"], False)


def boom(*a, **k):
    raise RuntimeError("network down")


N.spot = boom
N.S.okx_leverage = boom
N.ERR.clear()
N.main()
pg2 = json.load(open(os.path.join(tmp, "page.json"), encoding="utf-8"))
check("取数失败：沿用上次现价", pg2["live"]["p0_usd"], 2.32525)
check("取数失败：stale = true", pg2["api"]["valuation"]["stale"], True)
check("取数失败：data_status", pg2["api"]["valuation"].get("data_status"), "unknown_pending_refresh")

# ③ 合规：禁用字段 / 指令词（部署包清单第 3 节同一组正则）
PAT = re.compile(r"position_pct|allocation_pct|target_weight|投委会|吃散户|主力拉盘|不买\s*NRR|严禁买入|建议买入|无条件清仓|驳回建仓|建仓|止盈|清仓")
blob = json.dumps(pg2, ensure_ascii=False) + json.dumps(BASE, ensure_ascii=False)
check("合规：页面数据零命中", PAT.findall(blob), [])
check("合规：gate 字段只用两种值", {r["gate_status"] for r in pg2["api"]["red-team"]["rules"]} <= {"BLOCKING", "NON_BLOCKING"}, True)

print(f"\n{sum(OK)}/{len(OK)} 通过")
sys.exit(0 if all(OK) else 1)
