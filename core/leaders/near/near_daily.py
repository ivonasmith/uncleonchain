"""NEAR 单币监控页（/core/near/，V2.1）采集 + 计算：只写数值，不碰 AI 文本。
每小时随 leaders-hourly.yml 跑一次：
  每小时：币安现货 NEARUSDT 现价、±2% 盘口深度；OKX 永续资金费率 / 未平仓（币安 fapi 在美国机房 451）
  每 UTC 日一次（缓存在 data/leaders/near/daily_cache.json）：币安 NEAR / BTC / SOL / TAO 日 K 与周 K、
      DefiLlama near-intents 逐日收入 / 手续费 / 持有人收入、NEAR 主网 RPC 验证者
产出 data/leaders/near/：supply / yields / valuation / signals / red-team / microstructure 六份 API JSON（/api/near/* 改写到这里）+ page.json（页面用）。
降级规则（规格 §4）：任何一路取数失败，沿用上一份有效数值并标 stale: true、data_status = "unknown_pending_refresh"；不编、不拿近似值、AI 摘要不许覆盖数值。
人工 / 半自动字段（Bitwise NRR、SVRN、NEAR AI 事件、Oct 1 追回、HSP-029、实体中本聪）只读基线 near_baseline_v2.1.json，各自带 as_of 与来源。"""
import datetime as dt, hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEADERS = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(LEADERS))
sys.path.insert(0, HERE)
sys.path.insert(0, LEADERS)
import near_model as M            # noqa: E402
import leaders_sources as S       # noqa: E402
sys.path.insert(0, os.path.join(LEADERS, "unified"))
import core_unified_calc as U     # noqa: E402
UP = json.load(open(os.path.join(LEADERS, "unified", "core_unified_params.json"), encoding="utf-8"))

DATA = os.environ.get("LP_DATA") or os.path.join(ROOT, "data")
OUT = os.environ.get("NEAR_OUT") or os.path.join(DATA, "leaders", "near")
BASE = json.load(open(os.path.join(HERE, "near_baseline_v2.1.json"), encoding="utf-8"))
SPOT = ["https://data-api.binance.vision", "https://api.binance.com"]
LLAMA = "https://api.llama.fi/summary/fees/near-intents?dataType={}"
NEAR_RPC = ["https://rpc.mainnet.near.org", "https://free.rpc.fastnear.com"]
SINCE = "2023-01-01"          # 「2023 AI 周期以来」视图起点；24 个月分位只用最近 730 天
ERR = []


def utcnow():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def spot(path):
    err = None
    for b in SPOT:
        try:
            return S.http(b + path)
        except Exception as e:  # noqa
            err = e
    raise RuntimeError(str(err)[:160])


def klines(sym, interval, start):
    """已收盘 K 线 → [(UTC 日期, 收盘)]；分页取全。"""
    ms = int(dt.datetime.fromisoformat(start).replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
    now_ms = int(utcnow().timestamp() * 1000)
    out = []
    while True:
        rows = spot(f"/api/v3/klines?symbol={sym}&interval={interval}&limit=1000&startTime={ms}") or []
        out += rows
        if len(rows) < 1000:
            break
        ms = rows[-1][0] + 1
    return [(dt.datetime.fromtimestamp(r[0] / 1000, dt.timezone.utc).strftime("%Y-%m-%d"), float(r[4])) for r in out if r[6] < now_ms]


def llama_daily(kind):
    d = S.http(LLAMA.format(kind), timeout=90)
    rows = (d or {}).get("totalDataChart") or []
    today = utcnow().strftime("%Y-%m-%d")
    out = [(dt.datetime.fromtimestamp(int(t), dt.timezone.utc).strftime("%Y-%m-%d"), float(v or 0)) for t, v in rows]
    return [x for x in out if x[0] < today]            # 当天没收完的点丢掉


def near_validators():
    err = None
    for u in NEAR_RPC:
        try:
            r = S.http(u, {"jsonrpc": "2.0", "id": "uc", "method": "validators", "params": [None]}, timeout=60)["result"]
            st = sorted((int(v["stake"]) for v in r["current_validators"]), reverse=True)
            tot, acc, k = sum(st), 0, 0
            for s in st:
                acc += s
                k += 1
                if acc > tot / 3:
                    break
            return {"active_validators": len(st), "account_level_nakamoto": k, "top5_stake_pct": round(sum(st[:5]) / tot * 100, 2),
                    "epoch_start_height": r.get("epoch_start_height"), "rpc": u}
        except Exception as e:  # noqa
            err = e
    raise RuntimeError(str(err)[:160])


def depth_2pct(p0):
    d = spot("/api/v3/depth?symbol=NEARUSDT&limit=5000")
    bid = sum(float(p) * float(q) for p, q in d["bids"] if float(p) >= p0 * 0.98)
    ask = sum(float(p) * float(q) for p, q in d["asks"] if float(p) <= p0 * 1.02)
    return {"bid_usd": round(bid), "ask_usd": round(ask)}


def load(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:  # noqa
        return default


def daily_cache(now):
    """每 UTC 日只拉一次重数据；某一路失败就保留缓存里的旧值并记 stale。"""
    p = os.path.join(OUT, "daily_cache.json")
    old = load(p, {}) or {}
    day = now.strftime("%Y-%m-%d")
    if old.get("day") == day and not old.get("errors"):
        return old
    c = {"day": day, "generated_at_utc": iso(now), "errors": [], "stale": {}, "asof": dict(old.get("asof") or {})}

    def take(key, fn):
        try:
            c[key] = fn()
            c["asof"][key] = iso(now)
        except Exception as e:  # noqa
            c["errors"].append(f"{key}: {str(e)[:140]}")
            if key in old:
                c[key] = old[key]
                c["stale"][key] = True
    for sym in ("NEARUSDT", "BTCUSDT", "SOLUSDT", "TAOUSDT"):
        take("d_" + sym, lambda s=sym: klines(s, "1d", SINCE))
    for sym in ("NEARUSDT", "BTCUSDT"):
        take("w_" + sym, lambda s=sym: klines(s, "1w", "2022-12-26"))
    for k in ("dailyRevenue", "dailyFees", "dailyHoldersRevenue"):
        take("llama_" + k, lambda k=k: llama_daily(k))
    take("validators", near_validators)
    os.makedirs(OUT, exist_ok=True)
    json.dump(c, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    ERR.extend(c["errors"])
    return c


def regime_history():
    """上游 /macro/ 的 L1 档位（解读日志，只读）→ 每日 BTC 代理状态。不在本页重算宏观。"""
    import glob
    mp = {"顺风": "EXPANSION", "中性": "NEUTRAL", "逆风": "CONTRACTION"}
    out = []
    for f in sorted(glob.glob(os.path.join(DATA, "解读日志", "日", "*.json"))):
        lg = load(f, {}) or {}
        l1 = next((x for x in lg.get("层", []) if x.get("层") == 1), {}).get("结论") or ""
        st = "CONTRACTION" if "警戒" in l1 else next((v for k, v in mp.items() if l1.startswith(k)), None)
        if st:
            out.append([lg.get("日期") or os.path.basename(f)[:10], st])
    return out


def upstream():
    s = load(os.path.join(DATA, "leaders", "current", "radar_summary.json"), {}) or {}
    m = s.get("macro_ref") or {}
    mp = {"HEADWIND_ALERT": "CONTRACTION", "NEUTRAL": "NEUTRAL", "EXPANSION": "EXPANSION"}
    return {"source_route": "/macro/", "macro_regime": m.get("btc_regime"), "label": m.get("label"),
            "btc_proxy_state": mp.get(m.get("btc_regime")), "beta_gate": m.get("budget_multiplier"),
            "data_freshness": m.get("observed_at_utc"), "stale": bool(m.get("stale", True)) if m else True,
            "override_flag": False, "note": "只读上游 /macro/ 的 L1 档位（与 SOL 决策台同一份）；本页不重算、不覆盖。宏观站没有 OVERHEAT 档，四态里这一档暂不出现。"}


def envelope(body, source, stale, now):
    raw = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    env = {"schema_version": M.SCHEMA, "as_of_utc": iso(now), "stale": bool(stale), "source": source,
           "raw_hash": "sha256:" + hashlib.sha256(raw).hexdigest()}
    if stale:
        env["data_status"] = "unknown_pending_refresh"
    return dict(env, **body)


def main():
    now = utcnow()
    today = now.strftime("%Y-%m-%d")
    os.makedirs(OUT, exist_ok=True)
    prev = load(os.path.join(OUT, "page.json"), {}) or {}
    cfg = BASE["model_parameters_v2_1"]
    bad = M.check_params(cfg)
    if bad:
        raise SystemExit("基线参数不是 V2.1：" + "; ".join(bad))
    C = daily_cache(now)
    lu = BASE["live_verified_updates_2026_12"]
    ms = BASE["market_snapshot"]

    # ---- 现价（每小时）
    live = {}
    try:
        t = spot("/api/v3/ticker/price?symbol=NEARUSDT")
        live = {"p0_usd": float(t["price"]), "observed_at_utc": iso(now), "source": "Binance Spot NEARUSDT", "stale": False}
    except Exception as e:  # noqa
        ERR.append(f"price: {str(e)[:140]}")
        pv = (prev.get("live") or {})
        live = dict(pv, stale=True) if pv.get("p0_usd") else {"p0_usd": None, "observed_at_utc": None, "source": "Binance Spot NEARUSDT", "stale": True}
    p0 = live.get("p0_usd")

    # ---- 杠杆 / 盘口（每小时）
    lev, dep = {}, {}
    try:
        lev = S.okx_leverage("NEAR-USDT-SWAP", "NEAR-USDT")
        lev = {k: lev.get(k) for k in ("funding_8h_pct", "funding_ann_pct", "oi_usd")}
    except Exception as e:  # noqa
        ERR.append(f"okx: {str(e)[:140]}")
        lev = dict((prev.get("signals") or {}).get("N5", {}).get("okx") or {}, stale=True)
    try:
        dep = depth_2pct(p0) if p0 else {}
    except Exception as e:  # noqa
        ERR.append(f"depth: {str(e)[:140]}")
        dep = dict((prev.get("signals") or {}).get("N5", {}).get("depth_2pct") or {}, stale=True)

    dd = {k: dict(C.get("d_" + k) or []) for k in ("NEARUSDT", "BTCUSDT", "SOLUSDT", "TAOUSDT")}
    near_d, btc_d = dd["NEARUSDT"], dd["BTCUSDT"]
    kl_stale = any(C["stale"].get(k) for k in C["stale"] if k.startswith(("d_", "w_"))) or not near_d

    # ---- 估值（模型 A）
    val = M.valuation(p0, cfg, today) if p0 else None
    audit = M.valuation(ms["audit_price_usd_2026_11_21"], cfg, BASE["timestamps"]["audit_baseline_utc"])

    # ---- Intents 收入（DefiLlama 逐日）
    rev_d = C.get("llama_dailyRevenue") or []
    hr_d = C.get("llama_dailyHoldersRevenue") or []
    fee_d = C.get("llama_dailyFees") or []
    roll = M.rolling_90d(rev_d)
    roll_h = M.rolling_90d(hr_d)
    q_rev = M.quarterly(rev_d)
    llama_stale = bool(C["stale"].get("llama_dailyRevenue")) or not rev_d
    s30 = lambda xs: round(sum(v for _, v in xs[-30:]), 2) if len(xs) >= 30 else None
    s7 = lambda xs: round(sum(v for _, v in xs[-7:]), 2) if len(xs) >= 7 else None

    # ---- 汇率 / β / 脉冲（模型 B）
    fx = {"near_btc": M.fx_block(near_d, btc_d), "near_sol": M.fx_block(near_d, dd["SOLUSDT"]), "near_tao": M.fx_block(near_d, dd["TAOUSDT"])}
    ma200 = M.sma([near_d[d] for d in sorted(near_d)], 200) if len(near_d) >= 200 else None
    pk = M.pulse(p0, "2026-10-12", ms["pulse_peak_usd_2026_10_12"], today)
    beta = M.asym_beta(C.get("w_NEARUSDT") or [], C.get("w_BTCUSDT") or [])
    beta["rolling_90d"] = M.rolling_beta(near_d, btc_d)
    up = upstream()
    lo90 = min([near_d[d] for d in sorted(near_d)][-90:]) if len(near_d) >= 90 else None
    oh = [{"id": "pulse_clock", "name": "脉冲时钟：现价 ≥ 近 90 日最低收盘的 2 倍", "state": (p0 >= 2 * lo90) if (p0 and lo90) else None},
          {"id": "catalyst_window", "name": "催化剂窗口：AI 大会（GTC 等）前后 14 天", "state": None, "note": "待接入（事件日历未登记 NEAR 相关大会）"},
          {"id": "derivatives_heat", "name": "衍生品热度：永续资金费率年化 ≥ 30%", "state": (lev["funding_ann_pct"] >= 30) if lev.get("funding_ann_pct") is not None else None}]
    mcap = p0 * ms["supply_s0_2026_11_21"] if p0 else None

    # ---- R1–R5：基线冻结灯 + 能自动算的复核
    rem = []
    rt = []
    qc = [q for q in q_rev if q["days"] >= 89]                     # 只比完整季度
    for r in BASE["red_team_r1_r5_frozen"]:
        x = {"id": r["id"], "name": r["name"], "light": r["current_light"], "frozen_light": r["current_light"], "gate_status": r["gate_status"],
             "yellow_trigger": r["yellow_trigger"], "red_trigger": r["red_trigger"], "evidence": r["evidence_2026_12_17"], "as_of": "2026-12-17", "auto_checks": []}
        if r["id"] == "R1" and roll:
            falling2 = len(qc) >= 3 and qc[-1]["sum_usd"] < qc[-2]["sum_usd"] < qc[-3]["sum_usd"]
            below = roll["annualized_usd"] < 15e6
            x["auto_checks"].append({"name": "滚动 90 日年化收入 vs $15M", "value_usd": roll["annualized_usd"], "below_15m": below,
                                     "two_quarters_falling": falling2, "stale": llama_stale})
            if below and falling2 and not llama_stale:
                x["light"] = "RED"
            elif below:
                rem.append(f"R1：滚动 90 日年化收入 ${roll['annualized_usd'] / 1e6:.2f}M 已低于 $15M（还没连续两个季度下滑，未触红），请复核")
        if r["id"] == "R3":
            a, b = fx["near_tao"], fx["near_sol"]
            if a and b:
                both = a["at_24m_low"] and b["at_24m_low"] and a["dev_ma200_pct"] < 0 and b["dev_ma200_pct"] < 0
                x["auto_checks"].append({"name": "NEAR/TAO 与 NEAR/SOL 同时 24 个月新低且在 200 日均线下", "value": both, "stale": kl_stale})
                if both:
                    rem.append("R3：NEAR/TAO、NEAR/SOL 同时创 24 个月新低且在 200 日均线下（红灯还要求持续两个季度 + Intents 份额下滑），请复核")
        if r["id"] == "R4":
            v = C.get("validators")
            ua = UP["assets"]["NEAR"]
            color, _disc, nk_red = U.client_grade(ua["client"], UP["global"]["client_rule"])       # U2：nearcore 唯一实现，c = 100% ≥ 2/3 → 结构红
            x["structural"] = True
            x["auto_checks"].append({"name": "单客户端集中度（U2）：最大单一实现质押权重 vs 本链终局门槛", "value": ua["client"]["c"], "threshold": ua["client"]["finality_threshold"],
                                     "impl": ua["client"]["impl"], "light": color.upper(), "discount": UP["global"]["client_rule"]["discount"][color]})
            if color == "red":
                x["light"] = "RED"
            if nk_red:
                x["auto_checks"].append({"name": "实体级中本聪 < 15（红灯子触发）", "value": ua["client"]["nakamoto"], "triggered": True})
            if v:
                x["auto_checks"].append({"name": "账户级中本聪系数（RPC 实时，实体级 ≤ 账户级）", "value": v["account_level_nakamoto"],
                                         "top5_stake_pct": v["top5_stake_pct"], "entity_level_manual": BASE["governance_and_security_metrics"]["entity_clustered_nakamoto"],
                                         "stale": bool(C["stale"].get("validators"))})
                if v["account_level_nakamoto"] < BASE["governance_and_security_metrics"]["account_level_nakamoto"]:
                    rem.append(f"R4：账户级中本聪系数从 10 降到 {v['account_level_nakamoto']}，实体级（人工 9）需要重新合并核对")
        x["gate_status"] = "BLOCKING" if x["light"] == "RED" else "NON_BLOCKING"
        rt.append(x)
    gate = M.gate(rt)

    # ---- 统一价格尺（core-unified-1.0）：压力底 D 按冻结快照，现价驱动区位；许可 = U6
    uc = U.scenario_card("NEAR", UP["assets"]["NEAR"], UP, UP["global"], live=p0) if p0 else None
    up_ = upstream()
    reds = [r for r in rt if r["light"] == "RED"]
    perm = U.permission(up_.get("macro_regime") == "HEADWIND_ALERT", [f"{r['id']} 结构红" for r in reds if r.get("structural")], 0, len(reds))

    # ---- 六份 API
    supply = {"s0": ms["supply_s0_2026_11_21"], "s0_as_of": "2026-11-21", "s2029_path_a": ms["supply_s2029_path_a"],
              "gas_burn_rate_annual": cfg["gas_burn_rate_annual"], "gas_burn_usd_annual_ref": cfg["gas_burn_usd_annual_ref"],
              "hsp029_status": lu["hsp_029_inflation"]["status"], "hsp029_ratified_date": lu["hsp_029_inflation"]["ratified_date"],
              "hsp029_vote_passed_date": lu["hsp_029_inflation"]["vote_passed_date"], "measured_sep_2026_rate": lu["hsp_029_inflation"]["measured_sep_2026_rate"],
              "path_a_inflation_curve": {"net": cfg["hsp029_path_a_net_inflation"], "gross": cfg["hsp029_path_a_gross_issuance"]},
              "source_urls": lu["hsp_029_inflation"]["source_urls"]}
    yields = {"holder_classes": ["unstaked", "native_5pct", "lst_overlay_5pct", "etf_nrr_9952"], "path": "HSP-029 Path A",
              "by_year": M.holder_yields(cfg), "basis_note": "相对全网供给份额的年变化；NRR 每份额 NEAR 数增长单列（未扣全网稀释），两者不是一回事。",
              "nrr_as_of": {"holdings": lu["bitwise_nrr_etf"]["holdings_as_of"], "staking": lu["bitwise_nrr_etf"]["staking_as_of"], "nav": lu["bitwise_nrr_etf"]["product_details_as_of"]}}
    valuation = {**(val or {"p0_usd": None}), "p0_observed_at_utc": live.get("observed_at_utc"), "price_levels": M.price_levels(cfg, p0, uc) if uc else None,
                 "unified": uc and {**U.chips(uc), "permission": perm, "ev": uc["ev"], "ev_multiple": uc["ev_multiple"], "odds_w_d": uc["odds_w_d"], "tail_cover": uc["tail_cover"],
                                    "ann_arith": uc["ann_arith"], "ann_geo": uc["ann_geo"], "D": uc["D"], "D_deep": uc["D_deep"], "sensitivity": uc["sensitivity"], "implied_shares": uc["implied_shares"], "scenarios": uc["scenarios"], "take_profit": uc["take_profit"],
                                    "client": uc["client"], "model_version": UP["schema_version"], "macro_label": up_.get("label")},
                 "scenarios_2029_04": [{k: s.get(k) for k in ("id", "label", "prob", "target_usd", "target_range_usd", "revenue_bridge_2029", "non_cf_premium_share")} for s in cfg["scenarios_2029_04"]],
                 "audit_2026_11_21": {k: audit[k] for k in ("p0_usd", "ev_multiple", "odds", "model_a")},
                 "disclaimer": BASE["compliance"]["disclaimer"]}
    nrr, svrn = lu["bitwise_nrr_etf"], lu["svrn_inc_dat"]
    vd = C.get("validators") or {}
    signals = {
        "N1": {"name": "Intents 收入与捕获率", "revenue_7d_usd": s7(rev_d), "revenue_30d_usd": s30(rev_d), "fees_30d_usd": s30(fee_d),
               "capture_rate_30d": round(s30(rev_d) / s30(fee_d), 4) if s30(rev_d) and s30(fee_d) else None,
               "bridge_volume_30d_usd_manual": lu["near_intents_defillama"]["bridge_volume_30d_usd"], "bridge_volume_as_of": lu["near_intents_defillama"]["as_of"],
               "stale": llama_stale, "source": "DefiLlama near-intents"},
        "N2": {"name": "Gas 销毁与回购托管", "gas_burn_rate_annual": cfg["gas_burn_rate_annual"], "buyback_custody_note": lu["near_intents_defillama"]["buyback_custody_note"],
               "holders_revenue_30d_usd": s30(hr_d), "permanent_burn_verified": "unknown"},
        "N3": {"name": "ETF 持币与 DAT", "nrr_near_in_trust": nrr["near_in_trust"], "nrr_holdings_as_of": nrr["holdings_as_of"],
               "nrr_audit_baseline_near": nrr["audit_baseline_2026_11_20_near"], "svrn_status": svrn["status"], "svrn_hearing_update": svrn["hearing_update_date"]},
        "N4": {"name": "三组汇率与脉冲周数", "fx": fx, "weeks_since_pulse_peak": pk["weeks_since_peak"], "stale": kl_stale},
        "N5": {"name": "杠杆与盘口", "okx": lev, "oi_to_mcap_pct": round(lev["oi_usd"] / mcap * 100, 3) if lev.get("oi_usd") and mcap else None,
               "depth_2pct": dep, "stale": bool(lev.get("stale") or dep.get("stale"))},
        "N6": {"name": "验证者与去中心化", "active_validators": vd.get("active_validators"), "account_level_nakamoto": vd.get("account_level_nakamoto"),
               "entity_nakamoto_manual": BASE["governance_and_security_metrics"]["entity_clustered_nakamoto"], "entity_as_of_block": BASE["governance_and_security_metrics"]["snapshot_block"],
               "mpc_threshold": BASE["governance_and_security_metrics"]["mpc_threshold"], "stale": bool(C["stale"].get("validators")) or not vd},
    }
    red = {"overall_gate_status": gate, "rules": rt}
    micro = {"asymmetric_beta": beta, "pulse_alert": pk, "r3_fx": fx, "btc_proxy_state": up["btc_proxy_state"], "near_ma200_usd": round(ma200, 4) if ma200 else None}

    st_price = bool(live.get("stale"))
    apis = {"supply": envelope(supply, "near_baseline_v2.1.json (HSP-029, gov.near.org)", False, now),
            "yields": envelope(yields, "near_baseline_v2.1.json + near_model.holder_yields", False, now),
            "valuation": envelope(valuation, "Binance Spot NEARUSDT + V2.1 scenarios", st_price or not p0, now),
            "signals": envelope(signals, "DefiLlama / Binance / OKX / NEAR RPC + manual as_of fields", llama_stale or kl_stale or signals["N5"]["stale"] or signals["N6"]["stale"], now),
            "red-team": envelope(red, "near_baseline_v2.1.json frozen R1–R5 + auto checks", llama_stale or kl_stale, now),
            "microstructure": envelope(micro, "Binance Spot daily/weekly klines", kl_stale or st_price, now)}
    for k, v in apis.items():
        json.dump(v, open(os.path.join(OUT, k + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # ---- 页面数据（图表序列抽稀到 2 位有效，按日）
    r6 = lambda x: float(f"{x:.6g}")
    ser = lambda d: [[k, r6(d[k])] for k in sorted(d)]
    ratio = lambda a, b: {k: a[k] / b[k] for k in a if k in b and b[k]}
    page = {"schema_version": M.SCHEMA, "generated_at_utc": iso(now), "valid_until_utc": iso(now + dt.timedelta(hours=2)), "errors": ERR,
            "live": live, "upstream": up, "gate_status": gate, "reminders": rem,
            "model_b": {"btc_proxy_state": up["btc_proxy_state"], "pulse": pk, "overheat": oh, "overheat_count": sum(1 for o in oh if o["state"]),
                        "overheat_known": sum(1 for o in oh if o["state"] is not None), "fx": fx},
            "intents": {"rolling_90d_revenue": roll, "rolling_90d_holders_revenue": roll_h, "quarterly_revenue": q_rev,
                        "baseline_quarterly": lu["near_intents_defillama"]["quarterly_usd"], "stale": llama_stale,
                        "asof": C["asof"].get("llama_dailyRevenue"), "r1_line_usd": 15e6,
                        "daily_revenue": [[d, round(v)] for d, v in rev_d if d >= "2025-10-01"]},
            "series": {"near": ser(near_d), "btc": ser(btc_d), "near_btc": ser(ratio(near_d, btc_d)), "near_sol": ser(ratio(near_d, dd["SOLUSDT"])),
                       "near_tao": ser(ratio(near_d, dd["TAOUSDT"])), "regime": regime_history(), "stale": kl_stale, "asof": C["asof"].get("d_NEARUSDT")},
            "fingerprint": BASE["historical_fingerprint_2020_10_to_2026_11"], "dims": BASE["dimensions_d0_d5"],
            "ledger": {k: lu[k] for k in lu}, "governance": BASE["governance_and_security_metrics"],
            "compliance": BASE["compliance"], "coi": BASE["compliance"].get("conflict_of_interest_statement"),
            "anchor_ev": round(sum(s["prob"] * s["fundamental_anchor_usd"] for s in cfg["scenarios_2029_04"]), 4),
            "market_snapshot": ms, "api": apis}
    json.dump(page, open(os.path.join(OUT, "page.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    v = val or {}
    print(f"[NEAR V2.1] {iso(now)}  P0={p0}  EV/P0={v.get('ev_multiple')}  弱牛/尾部={v.get('odds', {}).get('weak_bull_vs_tail')}:1  "
          f"Z1 上沿=${(uc or {}).get('lines', {}).get('z1_top')}  滚动 90d 年化={roll and roll['annualized_usd']}  gate={gate}")
    print("  R1–R5:", ", ".join(f"{r['id']}={r['light']}" for r in rt), "| 模型 A:", v.get("model_a", {}).get("status_label"))
    if val:
        print("  双口径年化:", json.dumps(val["horizon_annualized_dual_basis"], ensure_ascii=False))
    if ERR:
        print("  取数失败（已沿用旧值并标 stale）:", *ERR, sep="\n   - ")


if __name__ == "__main__":
    main()
