"""龙头选币·核心标的决策台：纯计算引擎（无网络、无文件读写，便于验收测试）。
口径全部来自《uncleonchain.com 龙头选币决策台开发定稿方案 V1.2》：赔率公式、6 态状态机、仓位上限折算。
12-05 起站长自用实盘看盘，文案直接用仓位 / 分批 / 止盈等操作词（不再套表达规范的指令词禁用表）。"""
import math

PUBLIC = {   # 内部枚举 → (图标, 公开文案, 参考指导)
    "INSUFFICIENT_DATA": ("⚪", "数据过期 / 资料不足", "关键源超时，暂不出信号"),
    "VETO_OR_BREACH": ("🔴", "风险熔断 / 逻辑重审", "致命事件：仓位压到上限 1/3 以内；跌破压力底：冻结加仓并重审论点和仓位"),
    "TAKE_PROFIT_ZONE": ("🟠", "过热 / 兑现观察区", "进入目标或过热区，按档分批止盈"),
    "LEFT_VALUE_ZONE": ("🟢", "深值赔率区（左侧参考）", "赔率达标；宏观逆风时按预算系数打折分批"),
    "RIGHT_TREND_ZONE": ("🟢", "趋势共振区（右侧参考）", "宏观、均线与多桶信号共振，可补足到仓位上限"),
    "WAIT": ("🟡", "观察等待", "距下一触发价还差若干，未触发不动"),
}
PRIORITY = {"INSUFFICIENT_DATA": 0, "VETO_OR_BREACH": 1, "TAKE_PROFIT_ZONE": 2, "LEFT_VALUE_ZONE": 3, "RIGHT_TREND_ZONE": 4, "WAIT": 5}
RR_UI_CAP = 10.0


def r2(x, n=2):
    return None if x is None else round(x + 0.0, n)


def floor_status(p, a):
    """现价相对锚点的位置。P<=stress：STRESS_BREACHED；stress<P<=bear：FLOOR_BREACHED；P>=weak_bull：TARGET_REACHED。"""
    if p is None or not isinstance(p, (int, float)) or math.isnan(p) or p <= 0:
        return "INVALID_PRICE"
    if p <= a["stress_floor"]:
        return "STRESS_BREACHED"
    if p <= a["bear_floor"]:
        return "FLOOR_BREACHED"
    if p >= a["weak_bull"]:
        return "TARGET_REACHED"
    return "ABOVE_BEAR"


def rr_adj(p, a):
    """修正赔率 = (弱牛 - P) / max(P - 熊底, 0.20P)；不在正常区间返回 None（见 floor_status）。"""
    if floor_status(p, a) != "ABOVE_BEAR":
        return None
    return (a["weak_bull"] - p) / max(p - a["bear_floor"], 0.20 * p)


def rr_stress_ref(p, a):
    """P 在 (stress, bear] 时，按压力底另行展示的参考赔率（不触发左侧绿灯）。"""
    if p is None or not (a["stress_floor"] < p <= a["bear_floor"]):
        return None
    return (a["weak_bull"] - p) / max(p - a["stress_floor"], 0.20 * p)


def rr_display(v):
    if v is None:
        return None
    return ">10 : 1" if v > RR_UI_CAP else f"{v:.2f} : 1"


def tier_price(target_rr, a):
    """赔率 = target_rr 对应的触发价（分段解析解，取两分支里满足的那个，精确到分）。"""
    w, f = a["weak_bull"], a["bear_floor"]
    c = []
    p1 = (w + target_rr * f) / (1 + target_rr)           # P-f >= 0.2P 分支
    if p1 > f and p1 - f >= 0.2 * p1 - 1e-9:
        c.append(p1)
    p2 = w / (1 + 0.2 * target_rr)                       # 0.2P 保护分支
    if p2 > f and p2 - f <= 0.2 * p2 + 1e-9:
        c.append(p2)
    return round(max(c), 2) if c else None


def pct_to(price, target):
    return None if not price or target is None else (target - price) / price * 100


def overheat_count(sig):
    """sig: {id: True/False/None}，None = 待接入，不计入分子。"""
    return sum(1 for v in sig.values() if v is True), sum(1 for v in sig.values() if v is not None)


def validate_take_profit(a, scen_prices):
    """止盈规则（core-unified-1.1）：兑现档里的情景锚只能是高于 EV 的（基准 / 乐观）；弱牛 / 尾部（≤ EV）永远不能进兑现档。
    a = anchors；scen_prices = {id: 折价后情景价}。"""
    for sid, px in scen_prices.items():
        if any(abs(px - t) < 0.006 for t in a["take_profit_tiers"]) and px <= a["ev_target"] + 0.006:
            if abs(px - a["ev_target"]) > 0.006:
                raise ValueError(f"兑现档出现低于 EV 的情景锚 {sid}={px}")
    return True


def next_trigger(p, state, a, tiers):
    """下一动作价：左侧第 N 档（现价之下最近的一档），否则 条件未齐，否则上方第一档兑现价。
    止盈只挂在区位线（tier 1–2）和过热信号档（tier 3，price = null）上，不挂在 2029 情景锚上。"""
    if state in ("INSUFFICIENT_DATA", "VETO_OR_BREACH"):
        return None, None
    sig = a.get("take_profit_signal")
    n_priced = len(a["take_profit_tiers"])
    up = [x for x in a["take_profit_tiers"] if x > p]
    if state == "TAKE_PROFIT_ZONE":
        if up:
            return f"止盈第{n_priced - len(up) + 1}档 (${up[0]:.2f})", up[0]
        return (f"止盈第{sig['tier']}档（{sig['rule']}，信号档）", None) if sig else (None, None)
    below = [t for t in tiers if t["trigger_price"] < p]
    if below:
        t = max(below, key=lambda x: x["trigger_price"])
        return f"左侧第{t['tier']}档 (${t['trigger_price']:.2f})", t["trigger_price"]
    if state == "LEFT_VALUE_ZONE":
        return None, None
    return (f"止盈 (${up[0]:.2f})", up[0]) if up else (None, None)


def evaluate(inp, cfg, prev_state=None):
    """inp: price(实时/最近报价), close(最近一个 UTC 日收盘，P2–P5 用), price_age_h, macro{regime,multiplier,age_h,available},
    anchor_age_d, new_dynamic_reds, known_structural_reds, fatal(list), ratio7_pct(SOL/BTC 7 日涨跌 %), above_ma50(bool|None),
    ratio_above_ma30(bool|None), buckets{FLOW,LEVERAGE,FUNDAMENTAL: GREEN/YELLOW/RED/NA}, overheat{id:bool|None}。
    返回 {state, reason_codes, ...}。P0/P1 用 price（盘中即时），P2–P5 用 close 并带 5% 迟滞（prev_state 决定「粘住」）。"""
    a, h = cfg["anchors"], cfg.get("hysteresis", 0.05)
    p_live, p_close = inp.get("price"), inp.get("close") if inp.get("close") is not None else inp.get("price")
    reasons = []
    out = {"price_for_state": p_close, "live_price": p_live}

    # P0 数据失效
    if p_live is None or not isinstance(p_live, (int, float)) or p_live <= 0:
        reasons.append("PRICE_MISSING")
    elif inp.get("price_age_h") is None or inp["price_age_h"] > cfg["price_stale_hours"]:
        reasons.append("PRICE_STALE")
    m = inp.get("macro") or {}
    if not m.get("available") or m.get("age_h") is None or m["age_h"] > cfg["macro_stale_hours"]:
        reasons.append("MACRO_STALE")
    if inp.get("anchor_age_d") is None or inp["anchor_age_d"] > cfg["anchor_stale_days"]:
        reasons.append("ANCHOR_STALE")
    if reasons:
        return dict(out, state="INSUFFICIENT_DATA", reason_codes=reasons)

    # P1 风险熔断（盘中即时）
    fs = floor_status(p_live, a)
    if fs == "STRESS_BREACHED":
        reasons.append("STRESS_BREACHED")
    if inp.get("fatal"):
        reasons.append("FATAL_CANDIDATE")
    if inp.get("new_dynamic_reds", 0) >= 2:
        reasons.append("DYNAMIC_REDS_GE_2")
    if reasons:
        return dict(out, state="VETO_OR_BREACH", reason_codes=reasons)

    # P2–P5 按 UTC 日收盘 + 5% 迟滞
    p = p_close
    tp = a["take_profit_tiers"]
    stick = lambda s, up=True: (prev_state == s)

    def hz(th, s, above):      # above=True：价 >= 阈值触发；已处于该状态时阈值放宽 5%
        t = th * (1 - h) if (stick(s) and above) else th * (1 + h) if (stick(s) and not above) else th
        return p >= t if above else p <= t

    n_hot, n_all = overheat_count(inp.get("overheat") or {})
    need = cfg["overheat"]["need"]
    early = p >= a["ev_target"] and n_hot >= need      # 信号档（1.1）：Z5（现价 ≥ EV）内过热 ≥ 4/6 → 下一档提前执行
    if hz(tp[0], "TAKE_PROFIT_ZONE", True):
        reasons.append("TARGET_TIER")
        if early:
            reasons.append("OVERHEAT_EARLY_NEXT_TIER")
    if reasons:
        return dict(out, state="TAKE_PROFIT_ZONE", reason_codes=reasons, overheat=[n_hot, n_all], early_exec=early)

    ratio_ok = inp.get("ratio7_pct") is not None and inp["ratio7_pct"] >= -cfg["ratio_7d_max_drop_pct"]
    t1 = cfg["tier_trigger_prices"][0]
    rr = rr_adj(p, a)
    if rr is not None and p > a["bear_floor"] and p <= t1 * (1 + (h if stick("LEFT_VALUE_ZONE") else 0)) and inp.get("new_dynamic_reds", 0) <= 1 and ratio_ok:
        return dict(out, state="LEFT_VALUE_ZONE", reason_codes=["RR_GE_3_0"], overheat=[n_hot, n_all])
    if fs in ("FLOOR_BREACHED",) or p <= a["bear_floor"]:
        reasons.append("FLOOR_BREACHED")
    elif rr is not None and not (rr >= 3.0):
        reasons.append("RR_BELOW_3_0")
    if inp.get("new_dynamic_reds", 0) > 1:
        reasons.append("DYNAMIC_REDS")
    if not ratio_ok and inp.get("ratio7_pct") is not None:
        reasons.append("SOLBTC_7D_DROP")

    # P4
    cap = a["ev_target"] / cfg["ev_cap_multiple"]
    cap_ok = p <= cap * (1 + (h if stick("RIGHT_TREND_ZONE") else 0))
    greens = sum(1 for b in (inp.get("buckets") or {}).values() if b == "GREEN")
    p4 = (m.get("multiplier", 0) >= 0.8 and inp.get("new_dynamic_reds", 0) == 0 and cap_ok
          and inp.get("above_ma50") is True and inp.get("ratio_above_ma30") is True and greens >= 2)
    if p4:
        return dict(out, state="RIGHT_TREND_ZONE", reason_codes=["TREND_RESONANCE"], overheat=[n_hot, n_all])
    if not cap_ok:
        reasons.append("EV_CAP_EXCEEDED")
    return dict(out, state="WAIT", reason_codes=reasons or ["CONDITIONS_NOT_MET"], overheat=[n_hot, n_all])


def position_guidance(cfg, known_reds, macro_mult):
    base = cfg["base_cap_pct"]
    disc = cfg["r_discount_per_red"] ** known_reds
    return {"base_cap_pct": base, "r_discount": round(disc, 4), "macro_multiplier": macro_mult,
            "effective_cap_pct": round(base * disc * macro_mult, 2)}


def validate_weights(tiers):
    """左侧台阶基准权重合计必须 100%，否则抛错（非法权重不上线）。"""
    s = sum(t["base_weight_pct"] for t in tiers)
    if abs(s - 100) > 1e-9 or any(t["base_weight_pct"] <= 0 for t in tiers):
        raise ValueError(f"左侧台阶权重合计 {s}% ≠ 100%")
    return True
