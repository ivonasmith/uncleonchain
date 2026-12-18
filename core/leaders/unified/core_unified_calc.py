"""龙头选币 /core/ 三币统一框架 · 参考计算（core-unified-1.1）

纯计算，不取数。输入 = core_unified_params.json（+ 可选覆盖现价 / BTC 价 / 全网成本），输出 = 每个币一张统一卡片 JSON。
规则编号 U1–U6 见 core_unified_spec.md。网站接入时可直接 import 本文件的函数，或照着改进 leaders_engine / near_model。

用法：python3 core_unified_calc.py params.json [out.json]
"""
import json, math, sys, datetime as dt


def years_to(asof, horizon):
    return (dt.date.fromisoformat(horizon) - dt.date.fromisoformat(asof)).days / 365


def client_grade(cl, rule):
    """U2：返回 (灯色, 折价率)。"""
    c, th = cl["c"], cl["finality_threshold"]
    color = "red" if c >= th else "yellow" if c >= rule["yellow_from"] else "green"
    nk = cl.get("nakamoto")
    nk_red = nk is not None and nk < rule["nakamoto_red_below"]
    if nk_red:
        color = "red"
    return color, rule["discount"][color], nk_red


def d_stress(p0, btc0, btc_stress, beta, ratio_p25):
    """U1：压力底 = min(β 路径, 比值路径)。"""
    r = btc_stress / btc0 - 1
    beta_route = p0 * (1 + beta * r)
    ratio_route = btc_stress * ratio_p25
    return {"btc_stress": btc_stress, "btc_move": r, "beta_route": beta_route, "ratio_route": ratio_route,
            "used": min(beta_route, ratio_route), "binding": "比值路径" if ratio_route <= beta_route else "β 路径"}


def zone_of(p, lines):
    if p <= lines["z1_top"]:
        return "Z1"
    if p <= lines["ev_half"]:
        return "Z2"
    if p <= lines["ev_125"]:
        return "Z3"
    if p <= lines["ev"]:
        return "Z4"
    return "Z5"


ZONE_NAME = {"Z1": "深水区", "Z2": "低估区", "Z3": "中性区", "Z4": "偏贵区", "Z5": "过热区"}


TP_SIGNAL = "Z5 内过热信号 ≥ 4/6 → 下一档提前执行"


def validate_take_profit(prices, ev, scen):
    """兑现档里的情景锚必须高于 EV：弱牛 / 尾部（低于 EV）永远不能进兑现档。scen = {情景 id: 折价后价格}。"""
    for sid, px in scen.items():
        if px in prices and px <= ev:
            raise ValueError(f"兑现档不许出现低于 EV 的情景锚：{sid}={px} ≤ EV {ev}")
    return True


def scenario_card(sym, a, P, g, live=None):
    """live = 实时现价（可选）：只驱动区位 / 赔率 / 年化；压力底 D 按冻结快照（snapshot）算，不随现价漂移（U1，每月重估冻结）。"""
    snap = P["snapshot"]
    p_frozen = snap["closes"][sym]
    btc0 = snap["btc_close"]
    p0 = live if live else p_frozen
    th = g["thresholds"]
    color, d, nk_red = client_grade(a["client"], g["client_rule"])
    already = a.get("discount_already_applied", 0.0)
    mult = 1.0 if abs(already - d) < 1e-9 else (1 - d) / (1 - already)
    sc = [dict(s, price=s["price_raw"] * mult) for s in a["scenarios"]]
    get = {s["id"]: s for s in sc}
    W, T = get["weak"]["price"], get["tail"]["price"]
    ev = sum(s["weight"] * s["price"] for s in sc)
    t = years_to(snap["asof_utc_close"], g["horizon"])
    arith = (ev / p0) ** (1 / t) - 1
    geo = math.exp(sum(s["weight"] * math.log(s["price"] / p0) for s in sc) / t) - 1
    bs = g["btc_stress"]
    D = d_stress(p_frozen, btc0, bs["level"], a["beta_down"], a["ratio_p25"])
    Dd = d_stress(p_frozen, btc0, bs["deep_level"], a["beta_down"], a["ratio_p25"])
    k = th["odds_w_d"]
    p3 = (W + k * D["used"]) / (k + 1)
    pT = (ev + th["tail_cover"] * T) / (th["tail_cover"] + 1)
    lines = {"p3": p3, "pT": pT, "ev_half": ev / th["ev_multiple_z2"], "ev_125": ev / th["ev_multiple_z3"], "ev": ev}
    lines["z1_top"] = min(p3, pT, lines["ev_half"])
    lines["z1_binding"] = {p3: "赔率 3:1 线", pT: "尾部覆盖 2:1 线", lines["ev_half"]: "EV 2 倍线"}[lines["z1_top"]]
    tiers = []
    for i, kk in enumerate(th["tier_odds"]):
        px = (W + kk * D["used"]) / (kk + 1)
        tiers.append({"tier": i + 1, "odds": kk, "price": min(px, lines["z1_top"]) if i == 0 else px})
    sens = []
    for lv in bs["sensitivity_levels"]:
        Ds = d_stress(p_frozen, btc0, lv, a["beta_down"], a["ratio_p25"])
        top = min((W + k * Ds["used"]) / (k + 1), pT, lines["ev_half"])
        sens.append({"btc": lv, "D": Ds["used"], "z1_top": top, "zone_now": zone_of(p0, dict(lines, z1_top=top))})
    shares = {}
    for sid in ("weak", "base", "bull"):
        tot = a["total_deck_usd"][sid]
        pre = get[sid]["price_raw"] / (1 - already) if already else get[sid]["price_raw"]
        sh = pre * a["supply_2029_for_share"] / tot
        shares[sid] = {"total_deck": tot, "implied_share_pre_discount": sh, "vs_1120": sh / a["share_1120"] - 1}
    z = zone_of(p0, lines)
    # 止盈四档（core-unified-1.1）：Z4 线、Z5 线（EV）、基准情景锚、乐观情景锚，各 25%。只有高于 EV 的情景锚能进兑现档，弱牛 / 尾部永远不能
    above = sorted((s for s in sc if s["price"] > ev and s["id"] in ("base", "bull")), key=lambda s: s["price"])
    tp = [{"tier": 1, "price": lines["ev_125"], "share": 25, "rule": "进入 Z4（EV÷1.25）"}, {"tier": 2, "price": lines["ev"], "share": 25, "rule": "进入 Z5（现价 ≥ 2029 全情景期望 EV）"}]
    tp += [{"tier": 3 + i, "price": s["price"], "share": 25, "rule": f"{s['name']}情景锚（高于 EV）", "anchor": s["id"]} for i, s in enumerate(above)]
    validate_take_profit([t["price"] for t in tp], ev, {s["id"]: s["price"] for s in sc})
    return {
        "symbol": sym, "model": "scenario_ev", "asof": snap["asof_utc_close"], "price": p0, "btc_close": btc0,
        "client": {"color": color, "discount": d, "nakamoto_red": nk_red, **a["client"]},
        "scenarios": [{"id": s["id"], "name": s["name"], "weight": s["weight"], "price": s["price"], "price_raw": s["price_raw"], "vs_now": s["price"] / p0} for s in sc],
        "ev": ev, "ev_multiple": ev / p0, "years": t, "ann_arith": arith, "ann_geo": geo,
        "D": D, "D_deep": Dd, "tail": T, "weak": W,
        "odds_w_d": (W - p0) / (p0 - D["used"]) if p0 > D["used"] else None,
        "tail_cover": (ev - p0) / (p0 - T) if p0 > T else None,
        "lines": lines, "zone": z, "zone_name": ZONE_NAME[z], "pct_to_z1_top": lines["z1_top"] / p0 - 1,
        "tiers": tiers, "take_profit": tp, "take_profit_signal": {"rule": TP_SIGNAL},
        "sensitivity": sens, "implied_shares": shares,
    }


BAND_EDGES = [0.8, 0.9, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0]     # 对应 band_outcomes_2y 的九档（研报 12-13 图 6）


def current_band(mvrv, outcomes):
    i = sum(1 for e in BAND_EDGES if mvrv >= e)
    return outcomes[i]


def btc_card(a, P, g, live=None, realized=None):
    snap = P["snapshot"]
    p0, rp = live or snap["btc_close"], realized or snap["btc_realized_price"]
    mv = p0 / rp
    b = a["bands"]
    z = "Z1" if mv < b[0] else "Z2" if mv < b[1] else "Z3" if mv < b[2] else "Z4" if mv < b[3] else "Z5"
    return {
        "symbol": "BTC", "model": "mvrv_bands", "asof": snap["asof_utc_close"], "price": p0, "realized_price": rp, "mvrv": mv,
        "zone": z, "zone_name": ZONE_NAME[z],
        "lines": {**{f"mvrv_{x}": x * rp for x in b}, "z1_top": b[0] * rp}, "pct_to_z1_top": b[0] * rp / p0 - 1,
        "tiers": [{"name": t["name"], "mvrv": t["mvrv"], "price": [t["mvrv"][0] * rp, t["mvrv"][1] * rp]} for t in a["z1_tiers"]],
        "D": {"used": g["btc_stress"]["level"], "deep": g["btc_stress"]["deep_level"]},
        "take_profit": [{"tier": 1, "price": 2.0 * rp, "rule": "进入 Z4（MVRV 2.0）"}, {"tier": 2, "price": 2.5 * rp, "rule": "进入 Z5（MVRV 2.5）"},
                        {"tier": 3, "price": None, "rule": "L2 顶部风险区（MVRV≥2 且 价格/200 周均≥2）"}],
        "band_outcomes_2y": a["band_outcomes_2y"], "current_band": current_band(mv, a["band_outcomes_2y"]),
    }


def run(P, live=None, btc_realized=None):
    """live = {符号: 现价}（含 BTC）；btc_realized = 全网成本（data/l2 每天读）。都不给 = 快照读数（验收基准）。"""
    g = P["global"]
    live = live or {}
    out = {}
    for sym, a in P["assets"].items():
        out[sym] = btc_card(a, P, g, live.get("BTC"), btc_realized) if a["model"] == "mvrv_bands" else scenario_card(sym, a, P, g, live.get(sym))
    return out


def permission(macro_alert, structural_reds, event_reds, reds_total, macro_label="宏观逆风"):
    """U6 执行许可：暂停 = 任一事件红 或 红灯 ≥2；受限 = 宏观「逆风·警戒」或任一结构红；否则放行。
    structural_reds = 结构红灯名称列表（如 ["R4 结构红"]）；返回 {level, label, reasons, text}。"""
    reasons = ([macro_label] if macro_alert else []) + list(structural_reds)
    if event_reds or reds_total >= 2:
        lv, why = "PAUSE", ["事件红"] * bool(event_reds) + ["红灯 %d 盏" % reds_total] * (reds_total >= 2)
    elif macro_alert or structural_reds:
        lv, why = "LIMITED", reasons
    else:
        lv, why = "OPEN", []
    lab = {"PAUSE": "暂停", "LIMITED": "受限", "OPEN": "放行"}[lv]
    return {"level": lv, "label": lab, "reasons": why, "text": lab + ("（" + " · ".join(why) + "）" if why else "")}


def chips(card):
    """总表芯片用的精简读数：区位 / 距深水上沿 % / 敏感性一行。BTC 没有 EV 与深水上沿（MVRV 分档）→ None。"""
    z1 = (card.get("lines") or {}).get("z1_top")
    sens = card.get("sensitivity") or []
    deep = next((x for x in sens if x["btc"] == min(s["btc"] for s in sens)), None) if sens else None
    return {"zone": card["zone"], "zone_name": card["zone_name"], "z1_top": z1, "pct_to_z1_top": card.get("pct_to_z1_top"),
            "d_used": (card.get("D") or {}).get("used"), "sens_deep": deep and {"btc": deep["btc"], "z1_top": deep["z1_top"]}}


if __name__ == "__main__":
    P = json.load(open(sys.argv[1], encoding="utf-8"))
    res = run(P)
    s = json.dumps(res, ensure_ascii=False, indent=1)
    if len(sys.argv) > 2:
        open(sys.argv[2], "w", encoding="utf-8").write(s)
    print(s)
