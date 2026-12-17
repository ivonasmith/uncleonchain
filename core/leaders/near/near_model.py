"""NEAR V2.1 估值 / 份额收益 / Intents 收入：纯计算（只用标准库，不联网）。
口径来自部署包 near_dashboard_baseline_v2.1.json（大叔 + Gemini 12-17 交付，Codex 一审 + Claude/Grok 二审定稿）：
  情景目标 TARGETS = [0.75, 3.63, 7.00, 15.00]（2029-04，已扣 nearcore 12.5% 单客户端折价），概率 20/45/25/10
  GAS_BURN_RATE = 0.00024（年化，占供给）；双口径年化 = 算术期望（EV 先行）与几何期望（对数期望）并列
  Intents 收入门禁 = 滚动 90 日年化；实体级中本聪 = 9（区块 #225,626,526，合并 Figment 两节点）
公式与部署包 near_v2.1_valuation_calc.py 逐项一致（test_near.py 用部署包的基准输出对账）。"""
import math
import datetime as dt

TARGETS = [0.75, 3.63, 7.00, 15.00]
GAS_BURN_RATE = 0.00024
ENTITY_NAKAMOTO = 9
SCHEMA = "near-dashboard-v2.1.0"


def years_between(d1, d2, basis=365.25):
    a = dt.date.fromisoformat(d1[:10])
    b = dt.date.fromisoformat(d2[:10])
    return (b - a).days / basis


def _sc(cfg, sid):
    return next(s for s in cfg["scenarios_2029_04"] if s["id"] == sid)


def check_params(cfg):
    """基线参数必须是 V2.1 锁定值，不许被改回 V2.0。"""
    tg = [s["target_usd"] for s in cfg["scenarios_2029_04"]]
    probs = [s["prob"] for s in cfg["scenarios_2029_04"]]
    errs = []
    if tg != TARGETS:
        errs.append(f"TARGETS {tg} != {TARGETS}")
    if abs(cfg["gas_burn_rate_annual"] - GAS_BURN_RATE) > 1e-12:
        errs.append(f"GAS_BURN_RATE {cfg['gas_burn_rate_annual']} != {GAS_BURN_RATE}")
    if abs(sum(probs) - 1) > 1e-9:
        errs.append(f"情景概率合计 {sum(probs)} != 1")
    return errs


def odds(p0, up, floor):
    """(上行目标 − 现价) / (现价 − 下行假设)；现价不高于下行假设时无意义，返回 None。"""
    if p0 is None or p0 <= floor:
        return None
    return (up - p0) / (p0 - floor)


def valuation(p0, cfg, ref_date):
    sc = cfg["scenarios_2029_04"]
    probs = [s["prob"] for s in sc]
    tg = [s["target_usd"] for s in sc]
    ev = sum(p * x for p, x in zip(probs, tg))
    W, B, T = _sc(cfg, "weak_bull")["target_usd"], _sc(cfg, "base")["target_usd"], _sc(cfg, "tail")["target_usd"]
    th = cfg["thresholds"]
    line31 = (W + 3.0 * T) / 4.0
    hz = {}
    for h in ("2028-04-30", "2029-04-30", "2030-04-30"):
        t = years_between(ref_date, h)
        hz[h] = {"years": round(t, 4),
                 "arithmetic_ev_annualized_pct": round(((ev / p0) ** (1 / t) - 1) * 100, 2),
                 "geometric_log_annualized_pct": round((math.exp(sum(p * math.log(x / p0) for p, x in zip(probs, tg)) / t) - 1) * 100, 2)}
    o_w, o_b, o_e, o_f = odds(p0, W, T), odds(p0, B, T), odds(p0, ev, T), odds(p0, W, th["fundamental_floor_usd"])
    ev_ok = ev / p0 >= th["min_ev_multiple"]
    odds_ok = o_w is None or o_w >= th["min_weak_bull_vs_tail_odds"]
    r4 = lambda x: None if x is None else round(x, 4)
    return {
        "p0_usd": round(p0, 5),
        "ev_2029_usd": round(ev, 4),
        "ev_multiple": round(ev / p0, 4),
        "ev_zero_tail_sensitivity_usd": round(ev + probs[0] * (W - T), 4),
        "review_line_3to1_usd": round(line31, 4),
        "review_line_formula": th["review_line_formula"],
        "thresholds": {"min_ev_multiple": th["min_ev_multiple"], "min_weak_bull_vs_tail_odds": th["min_weak_bull_vs_tail_odds"]},
        "odds": {"weak_bull_vs_tail": r4(o_w), "base_vs_tail": r4(o_b), "ev_vs_tail": r4(o_e), "weak_bull_vs_fund_floor": r4(o_f)},
        "horizon_annualized_dual_basis": hz,
        "model_a": {"ev_ge_2x": ev_ok, "weak_bull_odds_ge_3x": odds_ok,
                    "status_label": "CONDITIONS_MET" if ev_ok and odds_ok else "VALUATION_CONDITION_NOT_MET"},
    }


def holder_yields(cfg):
    """四类持币形态（不质押 / 原生质押 5% 佣金 / LST 叠加 / Bitwise NRR 99.52% 质押）相对全网供给的份额年变化（HSP-029 路径 A）。"""
    q, comm = cfg["stake_ratio_ref"], cfg["validator_commission_median"]
    lf, lc, lfr = cfg["lst_reward_fee"], cfg["lst_validator_commission_overlay"], cfg["lst_annual_friction"]
    ef, es, ek = cfg["etf_sponsor_fee_nrr"], cfg["etf_staking_reward_fee_nrr"], cfg["etf_staking_ratio_nrr_latest_12_12"]
    out, cum = {}, {"unstaked": 1.0, "native_5pct": 1.0, "lst_overlay_5pct": 1.0, "etf_nrr_9952": 1.0}
    for yr in ("2027", "2028", "2029"):
        n, g = cfg["hsp029_path_a_net_inflation"][yr], cfg["hsp029_path_a_gross_issuance"][yr]
        r = 0.90 * g / q
        v = {"unstaked": 1 / (1 + n) - 1,
             "native_5pct": (1 + r * (1 - comm)) / (1 + n) - 1,
             "lst_overlay_5pct": (1 + r * (1 - lc) * (1 - lf) - lfr) / (1 + n) - 1,
             "etf_nrr_9952": (1 + ek * r * (1 - es) - ef) / (1 + n) - 1}
        out[yr] = {"net_inflation_pct": round(n * 100, 3), "gross_issuance_pct": round(g * 100, 3), "gross_staking_apr_pct": round(r * 100, 2),
                   **{k + "_share_chg_pct": round(x * 100, 2) for k, x in v.items()},
                   "etf_nrr_per_share_near_growth_pct": round((ek * r * (1 - es) - ef) * 100, 2)}
        for k in cum:
            cum[k] *= 1 + v[k]
    out["cumulative_2027_2029_share_chg_pct"] = {k: round((x - 1) * 100, 2) for k, x in cum.items()}
    return out


def rolling_90d(daily, end=None):
    """daily = [(YYYY-MM-DD, 美元)] 已收完的日数据。返回最近 90 个自然日合计与年化（× 365/90）；不足 90 天返回 None。"""
    if not daily:
        return None
    daily = sorted(daily)
    end = end or daily[-1][0]
    e = dt.date.fromisoformat(end)
    s = e - dt.timedelta(days=89)
    win = [v for d, v in daily if s.isoformat() <= d <= end]
    if dt.date.fromisoformat(daily[0][0]) > s:
        return None
    tot = sum(win)
    return {"from": s.isoformat(), "to": end, "days": 90, "sum_usd": round(tot, 2), "annualized_usd": round(tot * 365 / 90, 2), "points": len(win)}


def quarterly(daily):
    q = {}
    for d, v in daily:
        k = f"{d[:4]}-Q{(int(d[5:7]) - 1) // 3 + 1}"
        q.setdefault(k, [0.0, 0])
        q[k][0] += v
        q[k][1] += 1
    return [{"quarter": k, "sum_usd": round(v[0], 2), "days": v[1]} for k, v in sorted(q.items())]


def sma(vals, n):
    return sum(vals[-n:]) / n if len(vals) >= n else None


def pct_rank(vals, x):
    return round(100 * sum(1 for v in vals if v <= x) / len(vals), 1) if vals else None


def fx_block(num, den, ma=200, win=730):
    """num / den = {日期: 收盘}，返回比值、200 日均线偏离、24 个月分位与 24 个月新低标记。"""
    ds = sorted(d for d in num if d in den and den[d])
    r = [num[d] / den[d] for d in ds]
    if len(r) < ma:
        return None
    m = sma(r, ma)
    w = r[-win:]
    return {"asof": ds[-1], "ratio": round(r[-1], 8), "ma200": round(m, 8), "dev_ma200_pct": round((r[-1] / m - 1) * 100, 2),
            "pctile_24m": pct_rank(w, r[-1]), "low_24m": round(min(w), 8), "at_24m_low": r[-1] <= min(w), "window_days": len(w)}


def ols_beta(xs, ys):
    n = len(xs)
    if n < 3:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    vx = sum((x - mx) ** 2 for x in xs)
    return None if vx == 0 else sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / vx


def asym_beta(near_w, btc_w, since="2023-01-01", th=5.0):
    """周收益：BTC 周涨 > 5% / 跌 < −5% 两组分别做 OLS β，外加同向概率。near_w / btc_w = [(周一日期, 收盘)]。"""
    b, s = dict(btc_w), dict(near_w)
    ds = sorted(d for d in b if d in s and d >= since)
    rets = [((b[z] / b[a] - 1) * 100, (s[z] / s[a] - 1) * 100) for a, z in zip(ds, ds[1:])]
    up = [x for x in rets if x[0] > th]
    dn = [x for x in rets if x[0] < -th]

    def side(xs, pos):
        if not xs:
            return {"n": 0, "ols_beta": None}
        be = ols_beta([x[0] for x in xs], [x[1] for x in xs])
        mb = sum(x[0] for x in xs) / len(xs)
        return {"n": len(xs), "ols_beta": None if be is None else round(be, 2),
                "mean_ratio_beta": round(sum(x[1] for x in xs) / len(xs) / mb, 2),     # 均值比口径（NEAR 平均周收益 / BTC 平均周收益）
                "near_mean_pct": round(sum(x[1] for x in xs) / len(xs), 2), "btc_mean_pct": round(mb, 2),
                ("outperform_prob" if pos else "positive_prob"): round(sum(1 for x in xs if (x[1] > x[0] if pos else x[1] > 0)) / len(xs), 4)}
    return {"weeks": len(rets), "from": ds[0] if ds else None, "to": ds[-1] if ds else None, "threshold_pct": th,
            "up_gt_5": side(up, True), "down_lt_minus_5": side(dn, False)}


def rolling_beta(near_d, btc_d, n=90):
    """日收益滚动 90 日 β（NEAR 对 BTC）。near_d / btc_d = {日期: 收盘}。"""
    ds = sorted(d for d in near_d if d in btc_d)[-(n + 1):]
    if len(ds) < n + 1:
        return None
    x = [btc_d[z] / btc_d[a] - 1 for a, z in zip(ds, ds[1:])]
    y = [near_d[z] / near_d[a] - 1 for a, z in zip(ds, ds[1:])]
    be = ols_beta(x, y)
    return None if be is None else round(be, 2)


def pulse(p0, peak_date, peak_usd, today):
    d = (dt.date.fromisoformat(today) - dt.date.fromisoformat(peak_date)).days
    return {"peak_date": peak_date, "peak_usd": peak_usd, "days_since_peak": d, "weeks_since_peak": round(d / 7, 1),
            "drawdown_pct": None if p0 is None else round((p0 / peak_usd - 1) * 100, 2)}


def gate(red_team):
    return "BLOCKING" if any(r.get("light") == "RED" for r in red_team) else "NON_BLOCKING"


def price_levels(cfg, p0=None):
    """价格轴：全部由 V2.1 情景参数推出（不另加假设）。
    买入档 = 弱牛对尾部赔率 3 / 4 / 5 : 1 对应的价格 (W + k·T) / (k + 1)；EV 2 倍线 = EV / 2；
    卖出价 = 弱牛 / EV / 基准 / 乐观四个情景目标（2029-04）；尾部 $0.75 以下 = 跌破模型最坏情景。"""
    W, B, T = _sc(cfg, "weak_bull")["target_usd"], _sc(cfg, "base")["target_usd"], _sc(cfg, "tail")["target_usd"]
    bull = _sc(cfg, "bull")["target_usd"]
    ev = sum(s["prob"] * s["target_usd"] for s in cfg["scenarios_2029_04"])
    buy = [{"id": f"buy_{k}", "k": k, "price": round((W + k * T) / (k + 1), 4), "rule": f"弱牛对尾部 {k} : 1"} for k in (3, 4, 5)]
    sell = [{"id": "sell_weak_bull", "price": W, "rule": "弱牛情景目标"},
            {"id": "sell_ev", "price": round(ev, 4), "rule": "情景加权 EV（EV/P = 1）"},
            {"id": "sell_base", "price": B, "rule": "基准情景目标", "range": _sc(cfg, "base")["target_range_usd"]},
            {"id": "sell_bull", "price": bull, "rule": "乐观情景目标", "range": _sc(cfg, "bull")["target_range_usd"]}]
    out = {"buy": buy, "ev_2x_line": round(ev / 2, 4), "sell": sell, "tail": T, "fund_floor": cfg["thresholds"]["fundamental_floor_usd"],
           "buy_zone_top": buy[0]["price"], "sell_zone_bottom": W}
    if p0:
        zone = "BELOW_TAIL" if p0 < T else "BUY" if p0 <= buy[0]["price"] else "SELL" if p0 >= W else "WATCH"
        nb = next((b for b in buy if p0 > b["price"]), None)
        ns = next((s for s in sell if p0 < s["price"]), None)
        out.update(zone=zone, pct_to_buy_zone=round((buy[0]["price"] / p0 - 1) * 100, 2), pct_to_first_sell=round((W / p0 - 1) * 100, 2),
                   next_buy=nb and nb["price"], next_sell=ns and ns["price"])
    return out
