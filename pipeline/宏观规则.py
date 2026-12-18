# -*- coding: utf-8 -*-
"""宏观四层框架 · 指标注册表 + 读数规则 + 解读日志生成（纯函数，不联网）

四层框架：
  第一层 宏观流动性  周到月：波动、节奏和风险预算（调速器，不是方向盘；方向看 L2）
  第二层 周期定位    周期级别：在周期哪一段（2026-10-08 起为 l2/ 状态机，这里只做展示与日志）
  第三层 筹码结构    周/日级别：哪些价位真的有人在守、波动会不会放大（l3/l3_daily.py）
  第四层 情绪衍生品  日内级别：短期会不会超调

L1 自 2026-10-02 起按《L1 宏观层数据维度规格》（依据《BTC 全周期宏观相关性与归因研究》）重做：
  乐观度（纳指 13 周 / VIX / 综合 z）+ 信用（BAA / NFCI / 高收益利差）+ 实际利率四态 → 情境格 → 顺风 / 中性 / 中性偏谨慎 / 逆风；
  净流动性 × 美元只做「打折闸门」；稳定币改用「剔除支付机构」「交易子弹」两条线 + ETF 4 周（滞后顺势，不作反向信号）。
  规则改动记在 RULE_CHANGES，页面「更正记录」原样展示；已写入的历史日志不改。

每个指标 = 一条「判定序列」（拉数原始序列或由它派生，比如 13 周变化）+ 一张区间表（cuts）。
页面上的读数、区间、90 天小图、点进去的全历史走势和「正常波动范围」都来自同一条判定序列，口径一致。
规则只描述读数所处的区间，不输出买卖建议。

日志三件套（写日志.py 调用，写进 data/解读日志/，写入后冻结）：daily_log / weekly_review / monthly_review
日志里同时存中文和英文字段（…EN），英文站直接读。
"""
import bisect
import datetime as dt
import math

import 综合研判 as 综合

LAYERS = {
    1: {"名称": "宏观流动性", "EN": "Macro Liquidity", "问": "宏观在推还是在拖", "问EN": "Is macro pushing or dragging",
        "频率": "周到月", "频率EN": "weeks to months"},
    2: {"名称": "周期定位", "EN": "Cycle Position", "问": "在周期哪一段", "问EN": "Where in the cycle",
        "频率": "日更 · 周期级别", "频率EN": "daily update · cycle scale"},
    3: {"名称": "筹码结构", "EN": "Supply Structure", "问": "哪些价位真的有人在守、波动会不会放大", "问EN": "Which levels are really defended, and will moves get bigger",
        "频率": "周 / 日级别", "频率EN": "weekly / daily"},
    4: {"名称": "情绪衍生品", "EN": "Sentiment & Derivatives", "问": "短期会不会超调", "问EN": "Is it about to overshoot",
        "频率": "日内级别", "频率EN": "intraday"},
}
L1_POSITION = "L1 说宏观在推还是在拖（周到月的波动和节奏），不管方向——它是调速器，不是方向盘；方向先看 L2 周期层，半年尺度两者同等重要。"
# 区间改名（只改说法、边界不变）：比较昨日日志时按新名对齐，免得报出假的区间切换（2026-11-15 表达规范）
ZONE_RENAMED = {"扩张（不加仓）": "扩张", "存量换手（背离，不加仓）": "存量换手（背离）"}
L1_POSITION_EN = ("L1 says whether macro is pushing or dragging (volatility and pace over weeks to months), not direction — it is the throttle, "
                  "not the steering wheel. Direction comes from L2 (cycle); at a six-month horizon both matter equally.")


def shift(d, n):
    return (dt.date.fromisoformat(d) + dt.timedelta(days=n)).isoformat()


def days_between(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


# ---------------------------------------------------------------- 格式化
def f_usd(v):
    if v is None:
        return "—"
    a, s = abs(v), "\u2212" if v < 0 else ""
    if a >= 1e12:
        return f"{s}${a/1e12:.2f}T"
    if a >= 1e9:
        return f"{s}${a/1e9:.2f}B"
    if a >= 1e6:
        return f"{s}${a/1e6:.2f}M"
    if a >= 1e3:
        return f"{s}${a/1e3:.1f}K"
    return f"{s}${a:,.0f}"


def f_signed_usd(v):
    return "—" if v is None else ("+" if v > 0 else "") + f_usd(v)


def f_pct(v, dp=1, signed=False):
    if v is None:
        return "—"
    return f"{'+' if signed and v > 0 else ''}{v:.{dp}f}%"


def f_btc(v, signed=False):
    if v is None:
        return "—"
    return f"{'+' if signed and v > 0 else ''}{v:,.0f} BTC"


def _m(x):
    """负号统一用 U+2212（G8）。"""
    return x.replace("-", "\u2212", 1) if isinstance(x, str) and x.startswith("-") else x


_FMT = {
    "usd": f_usd,
    "usds": f_signed_usd,
    "pct": lambda v: f_pct(v, 2),
    "pct1": lambda v: f_pct(v, 1),
    "pcts": lambda v: f_pct(v, 2, True),
    "pp": lambda v: "—" if v is None else f"{v:+.2f}pp",
    "x": lambda v: "—" if v is None else f"{v:.2f}",
    "xs": lambda v: "—" if v is None else f"{v:+.2f}",
    "x3": lambda v: "—" if v is None else f"{v:.3f}",
    "int": lambda v: "—" if v is None else f"{v:.0f}",
    "idx": lambda v: "—" if v is None else f"{v:.2f}",
    "btc": f_btc,
    "btcs": lambda v: f_btc(v, True),
    "price": lambda v: "—" if v is None else f"${v:,.0f}",
}
FMT = {k: (lambda f: (lambda v: _m(f(v))))(f) for k, f in _FMT.items()}


# ---------------------------------------------------------------- 序列工具（全部纯函数，结果按 S 缓存）
def _fri(d):
    x = dt.date.fromisoformat(d)
    return (x + dt.timedelta(days=(4 - x.weekday()) % 7)).isoformat()


def weekly(s):
    """{日期: 值} → {周五: (该周最后一个观测日, 值)}（W-FRI，取当周最后可得值）"""
    out = {}
    for d in sorted(s):
        if s[d] is not None:
            out[_fri(d)] = (d, s[d])
    return out


def wk_combine(fn, *ws):
    keys = set(ws[0])
    for w in ws[1:]:
        keys &= set(w)
    out = {}
    for f in sorted(keys):
        vals = [w[f][1] for w in ws]
        v = fn(*vals)
        if v is not None:
            out[f] = (max(w[f][0] for w in ws), v)
    return out


def chg_weeks(w, mode, n=13):
    """周序列 → {观测日: n 周变化}。mode: log（对数涨跌 %）、pct（%）、diff（差值）。"""
    out = {}
    for f, (d, v) in w.items():
        p = w.get(shift(f, -7 * n))
        if not p or v is None or p[1] is None:
            continue
        v0 = p[1]
        if mode == "diff":
            out[d] = v - v0
        elif v0 and v0 > 0 and v > 0:
            out[d] = math.log(v / v0) * 100 if mode == "log" else (v / v0 - 1) * 100
    return out


def daily_back(s, n, mode="pct", tol=None):
    """每个观测日对 n 天前（≤ 且误差 ≤ tol 天）的变化。"""
    ds = sorted(d for d in s if s[d] is not None)
    tol = tol if tol is not None else max(4, n // 3)
    out = {}
    for d in ds:
        t = shift(d, -n)
        i = bisect.bisect_right(ds, t) - 1
        if i < 0 or days_between(ds[i], t) > tol:
            continue
        v, v0 = s[d], s[ds[i]]
        if mode == "diff":
            out[d] = v - v0
        elif v0:
            out[d] = (v / v0 - 1) * 100
    return out


def rolling_sum(s, n):
    """日历窗口 (d-n, d] 求和。"""
    ds = sorted(s)
    out, acc, j = {}, 0.0, 0
    for i, d in enumerate(ds):
        acc += s[d] or 0
        lo = shift(d, -n)
        while ds[j] <= lo:
            acc -= s[ds[j]] or 0
            j += 1
        out[d] = acc
    return out


def combine_daily(fn, *ss):
    keys = set(ss[0])
    for s in ss[1:]:
        keys &= set(s)
    out = {}
    for d in sorted(keys):
        v = fn(*[s[d] for s in ss])
        if v is not None:
            out[d] = v
    return out


def expanding_z(vals, start, min_n=52):
    """[(key, v)] 升序 → {key: z}，只用 start 之后、截至当期（含）的数据（无前视）。"""
    out, n, mean, m2 = {}, 0, 0.0, 0.0
    for k, v in vals:
        if k < start or v is None:
            continue
        n += 1
        dlt = v - mean
        mean += dlt / n
        m2 += dlt * (v - mean)
        if n >= min_n:
            sd = math.sqrt(m2 / (n - 1))
            if sd > 0:
                out[k] = (v - mean) / sd
    return out


_CACHE = {"sid": None, "m": {}}


def _memo(S, name, fn):
    if _CACHE["sid"] is not id(S):
        _CACHE["sid"], _CACHE["m"] = id(S), {}
    m = _CACHE["m"]
    if name not in m:
        try:
            m[name] = fn() or {}
        except Exception as e:  # noqa —— 某条派生算挂了只影响这一个指标
            print(f"  派生序列 {name} 计算失败：{type(e).__name__}: {e}")
            m[name] = {}
    return m[name]


def raw(key):
    return lambda S: S.get(key) or {}


# ---- L1 派生序列
def s_ndx13(S):
    return _memo(S, "ndx13", lambda: chg_weeks(weekly(S.get("fred_ndx") or {}), "log"))


def s_t10yie13(S):
    return _memo(S, "t10yie13", lambda: chg_weeks(weekly(S.get("fred_t10yie") or {}), "diff"))


def s_optimism(S):
    """乐观度综合 z：纳指 13 周、−VIX、10 年通胀预期 13 周变化，各自 2011 年起扩张窗口 z 分数后取均值（三项齐全才出值）。"""
    def calc():
        nw = chg_weeks(weekly(S.get("fred_ndx") or {}), "log")
        tw = chg_weeks(weekly(S.get("fred_t10yie") or {}), "diff")
        vw = {d: -v for _, (d, v) in weekly(S.get("fred_vix") or {}).items()}
        # 三条序列按周五对齐
        def by_fri(x):
            return {_fri(d): (d, v) for d, v in x.items()}
        a, b, c = by_fri(nw), by_fri(vw), by_fri(tw)
        zs = []
        for comp in (a, b, c):
            z = expanding_z([(f, v) for f, (d, v) in sorted(comp.items())], "2011-01-01")
            zs.append(z)
        out = {}
        for f in sorted(set(zs[0]) & set(zs[1]) & set(zs[2])):
            d = max(a[f][0], b[f][0], c[f][0])
            out[d] = (zs[0][f] + zs[1][f] + zs[2][f]) / 3
        return out
    return _memo(S, "optimism", calc)


def s_baa13(S):
    return _memo(S, "baa13", lambda: chg_weeks(weekly(S.get("fred_baa10y") or {}), "diff"))


def s_nfci13(S):
    return _memo(S, "nfci13", lambda: chg_weeks(weekly(S.get("fred_nfci") or {}), "diff"))


def s_hy13(S):
    return _memo(S, "hy13", lambda: chg_weeks(weekly(S.get("fred_hy") or {}), "diff"))


def s_real13(S):
    return _memo(S, "real13", lambda: chg_weeks(weekly(S.get("fred_dfii10") or {}), "diff"))


def s_real_state(S):
    """10 年实际利率四态，数值编码：2 急升 / 1 高位平台 / 0 低位平台 / −1 下行（页面只用来画状态图）。"""
    def calc():
        lv = weekly(S.get("fred_dfii10") or {})
        ch = s_real13(S)
        out = {}
        for f, (d, v) in lv.items():
            c = ch.get(d)
            if c is None:
                continue
            out[d] = 2 if c >= 0.40 else (-1 if c <= -0.40 else (1 if v >= 1.0 else 0))
        return out
    return _memo(S, "real_state", calc)


def s_netliq(S):
    """美联储净流动性 = WALCL − WTREGEN − RRPONTSYD（美元），周五对齐。"""
    return _memo(S, "netliq", lambda: {d: v for _, (d, v) in wk_combine(
        lambda a, b, c: a - b - c, weekly(S.get("fred_walcl") or {}), weekly(S.get("fred_tga") or {}),
        weekly(S.get("fred_rrp") or {})).items()})


def s_netliq13(S):
    return _memo(S, "netliq13", lambda: chg_weeks(weekly(s_netliq(S)), "pct"))


def s_usd13(S):
    return _memo(S, "usd13", lambda: chg_weeks(weekly(S.get("fred_broad_usd") or {}), "pct"))


def s_stable_expay(S):
    """稳定币主线（去重）= 全部美元稳定币 − 支付/机构类 − 生息/合成类（后者部分拿 USDT/USDC 抵押铸造，不剔除会重复计算）。
    支付类、生息类在各自出现之前记 0。"""
    def calc():
        tot, pay, yl = S.get("stable_total") or {}, S.get("stable_pay") or {}, S.get("stable_yield") or {}
        if not pay or not yl:
            return {}
        p0, y0 = min(pay), min(yl)
        out = {}
        for d, v in tot.items():
            if (d >= p0 and d not in pay) or (d >= y0 and d not in yl):
                continue
            out[d] = v - pay.get(d, 0) - yl.get(d, 0)
        return out
    return _memo(S, "expay", calc)


def s_stable_bullets(S):
    """交易子弹：交易核心（USDT/USDC/FDUSD/USD1/TUSD/USDD）− Tron 链稳定币总量。"""
    return _memo(S, "bullets", lambda: combine_daily(lambda a, b: a - b, S.get("stable_core") or {}, S.get("stable_tron") or {}))


def s_expay13(S):
    return _memo(S, "expay13", lambda: chg_weeks(weekly(s_stable_expay(S)), "pct"))


def s_bullets13(S):
    return _memo(S, "bullets13", lambda: chg_weeks(weekly(s_stable_bullets(S)), "pct"))


def s_yield13(S):
    return _memo(S, "yield13", lambda: chg_weeks(weekly(S.get("stable_yield") or {}), "pct"))


def s_core13(S):
    return _memo(S, "core13", lambda: chg_weeks(weekly(S.get("stable_core") or {}), "pct"))


def s_tron13(S):
    return _memo(S, "tron13", lambda: chg_weeks(weekly(S.get("stable_tron") or {}), "pct"))


def s_pay13(S):
    return _memo(S, "pay13", lambda: chg_weeks(weekly(S.get("stable_pay") or {}), "pct"))


def w52(level_fn):
    """52 周变化（%），给卡片依据里补一个长周期读数。"""
    return lambda S: _memo(S, "w52:" + level_fn.__name__, lambda: chg_weeks(weekly(level_fn(S)), "pct", 52))


def lv(key):
    def f(S):
        return S.get(key) or {}
    f.__name__ = "lv_" + key
    return f


def s_btc13(S):
    return _memo(S, "btc13", lambda: chg_weeks(weekly(S.get("btc_price") or {}), "log"))


def s_etf28(S):
    return _memo(S, "etf28", lambda: rolling_sum(S.get("etf_flow") or {}, 28) if S.get("etf_flow") else {})


def s_etf13(S):
    return _memo(S, "etf13", lambda: rolling_sum(S.get("etf_flow") or {}, 91) if S.get("etf_flow") else {})


def s_btc_ndx_corr(S):
    """BTC − 纳指 52 周滚动相关（周对数收益，只用已结束的周）。"""
    def calc():
        b, n = weekly(S.get("btc_price") or {}), weekly(S.get("fred_ndx") or {})
        fs = sorted(set(b) & set(n))
        rb, rn, keys = [], [], []
        for f0, f1 in zip(fs, fs[1:]):
            if days_between(f0, f1) != 7:
                continue
            if b[f1][1] > 0 and b[f0][1] > 0 and n[f1][1] > 0 and n[f0][1] > 0:
                rb.append(math.log(b[f1][1] / b[f0][1]))
                rn.append(math.log(n[f1][1] / n[f0][1]))
                keys.append(f1)
        out = {}
        for i in range(51, len(keys)):
            x, y = rb[i - 51:i + 1], rn[i - 51:i + 1]
            mx, my = sum(x) / 52, sum(y) / 52
            sxy = sum((a - mx) * (c - my) for a, c in zip(x, y))
            sx = math.sqrt(sum((a - mx) ** 2 for a in x))
            sy = math.sqrt(sum((c - my) ** 2 for c in y))
            if sx and sy and keys[i] <= max(S.get("fred_ndx") or {"": ""}):
                out[keys[i]] = sxy / sx / sy
        return out
    return _memo(S, "btcndx", calc)


def s_tokstock(S):
    return _memo(S, "tokstock", lambda: combine_daily(lambda a, b: a / b * 100 if b else None,
                                                     S.get("tok_stock_mcap") or {}, S.get("cg_stable_mcap") or {}))


# ---- L2–L4 派生
def s_realized_prem(S):
    return _memo(S, "rprem", lambda: combine_daily(lambda p, r: (p / r - 1) * 100 if r else None,
                                                  S.get("btc_price") or {}, S.get("realized_price") or {}))


def s_netflow7(S):
    return _memo(S, "nf7", lambda: rolling_sum(S.get("ex_netflow") or {}, 7))


def s_exbal30(S):
    return _memo(S, "exbal30", lambda: daily_back(S.get("ex_balance") or {}, 30))


def s_exetf(S):
    """交易所余额 + 现货 ETF 持币（BTC）。ETF 只有交易日，周末沿用最近 4 天内的值；只在两边都有数的日子出数。"""
    def f():
        ex, etf = S.get("ex_balance") or {}, S.get("etf_btc") or {}
        eds = sorted(etf)
        out = {}
        for d in sorted(ex):
            i = bisect.bisect_right(eds, d) - 1
            if i >= 0 and days_between(eds[i], d) <= 4 and ex[d] is not None:
                out[d] = ex[d] + etf[eds[i]]
        return out
    return _memo(S, "exetf", f)


def s_etf30(S):
    return _memo(S, "etf30", lambda: daily_back(S.get("etf_btc") or {}, 30, "diff"))


def s_exetf30(S):
    return _memo(S, "exetf30", lambda: daily_back(s_exetf(S), 30, "diff"))


def s_oi7(S):
    return _memo(S, "oi7", lambda: daily_back(S.get("hl_oi") or {}, 7, tol=2))


def s_cum_netflow(S):
    """交易所 BTC 累计净流量（从有数据第一天起累加），只用于画图。"""
    def calc():
        s = S.get("ex_netflow") or {}
        acc, out = 0.0, {}
        for d in sorted(s):
            acc += s[d]
            out[d] = acc
        return out
    return _memo(S, "cumnf", calc)


# ---------------------------------------------------------------- 区间判定
def band(v, cuts):
    """cuts: [(上界, 中文, 英文, tone, 分)...]，最后一个上界 None = +∞。"""
    for c in cuts:
        if c[0] is None or v < c[0]:
            return c[1:]
    return cuts[-1][1:]


def pct_rank(series, v, upto=None):
    vals = [x for d, x in series.items() if x is not None and (upto is None or d <= upto)]
    if len(vals) < 2:
        return None
    vals.sort()
    return bisect.bisect_left(vals, v) / (len(vals) - 1) * 100 if len(vals) > 1 else None


def own_pct_zone(min_n=90):
    """只看自身历史分位的描述读数（期货升水）：样本不够时只记录不判定。"""
    def f(v, ctx):
        hist = {d: x for d, x in ctx["series"].items() if d <= ctx["d"]}
        if len(hist) < min_n:
            return ("记录中", "Recording", "warn", 0,
                    f"已记录 {len(hist)} / {min_n} 天 · 满 {min_n} 天后给出区间判定", f"{len(hist)} / {min_n} days recorded · zone judgment after {min_n} days")
        p = pct_rank(hist, v)
        z = band(p, [(20, "自身历史低位", "Low vs own history", "warn", 0), (80, "自身历史中段", "Mid-range", "neutral", 0),
                     (None, "自身历史高位", "High vs own history", "warn", 0)])
        return (*z, f"自身历史第 {p:.0f} 百分位", f"{p:.0f}th percentile of own history")
    return f


def classify_real(v, ctx):
    S, d = ctx["S"], ctx["d"]
    lv = weekly(S.get("fred_dfii10") or {})
    level = next((x for f, (dd, x) in lv.items() if dd == d), None)
    if v >= 0.40:
        z = ("急升", "Surging", "dn", 0)
    elif v <= -0.40:
        z = ("下行", "Falling", "up", 0)
    elif level is not None and level >= 1.0:
        z = ("高位平台", "High plateau", "warn", 0)
    else:
        z = ("低位平台", "Low plateau", "neutral", 0)
    lvs = f"{level:.2f}%" if level is not None else "—"
    return (*z, f"水平 {lvs}，13 周 {v:+.2f}pp", f"level {lvs}, 13w {v:+.2f}pp")


def relation_to_price(zone_cuts):
    """稳定币两条线：区间 + 与 BTC 13 周涨跌同向（确认）还是背离（提示）。"""
    def f(v, ctx):
        zh, en, tone, sc = band(v, zone_cuts)
        b = None
        bs = s_btc13(ctx["S"])
        ks = [k for k in bs if k <= ctx["d"]]
        if ks:
            b = bs[max(ks)]
        rel, rel_en = "", ""
        if b is not None and abs(v) >= 1 and abs(b) >= 3:
            same = (v > 0) == (b > 0)
            rel, rel_en = ("·与价格同向（确认）", " · confirms price") if same else ("·与价格背离（提示）", " · diverges from price")
            if not same:
                tone = "warn"
        bt = f"，BTC 13 周 {b:+.1f}%" if b is not None else ""
        bte = f", BTC 13w {b:+.1f}%" if b is not None else ""
        return (zh + rel, en + rel_en, tone, sc, f"13 周 {v:+.2f}%{bt}", f"13w {v:+.2f}%{bte}")
    return f


# ---------------------------------------------------------------- 指标注册表（顺序即页面顺序）
# 级别：核心 = 进层判定；辅助 = 展示 + 只做记录；观察 = 测过但没达到可用标准，只看不用
# 等级（L1）：已验证 > 已验证·方向 > 描述读数 > 监控；只有「已验证」可以进结论句
STABLE_CUTS = [(-1, "收缩", "Contracting", "dn", 0), (1, "持平", "Flat", "neutral", 0), (None, "扩张", "Expanding", "up", 0)]
G_SC = ("L1-B 加密资金通道 · 稳定币（只确认、不预测）", "L1-B crypto funding channels · stablecoins (confirm, don't predict)")
G_ETF = ("L1-B 加密资金通道 · 现货 ETF", "L1-B crypto funding channels · spot ETFs")
G_FUT = ("L1-B 加密资金通道 · 期货升水（两条并列）", "L1-B crypto funding channels · futures basis (side by side)")
G_SEP = ("L1-B 加密资金通道 · 单列观察（不计入）", "L1-B crypto funding channels · watched separately (not counted)")
G_L2V = ("估值与持有者", "Valuation & holders")
G_PEND = ("待接入", "Pending")
G_L3A = ("价位与预警（通过历史检验）", "Levels & warning (passed historical tests)")
G_L3D = ("短期持有者与大户 / 散户（只作描述）", "Short-term holders, whales & retail (descriptive only)")
G_L3E = ("交易所与现货 ETF 持币（只作描述）", "Exchange & spot-ETF holdings (descriptive only)")
G_L4R = ("山寨轮动观察（不属于 L4 研究，不进判定）", "Altcoin rotation (outside the L4 study, not in the verdict)")
ETF_CUTS = [(0, "趋势确认（滞后）· 净流出", "Trend confirm (lagging) · outflow", "dn", 0),
            (None, "趋势确认（滞后）· 净流入", "Trend confirm (lagging) · inflow", "up", 0)]
ETF_TXT = ("美国现货 BTC ETF 净流入合计。ETF 资金里有散户和基差套利资金，不等于机构看多；大幅流出后没有反弹规律，不作抄底信号。"
           "日度资金流和过去 3 日涨跌相关 0.60，和未来 1~10 日约 0.05；极端流出周之后 4 周平均 −3.5%（基准 +1.9%，p=0.20），极端流入周之后 +6.6%（p=0.30，不显著）。")
ETF_TXT_EN = ("US spot BTC ETF net flows. ETF money includes retail and basis-trade funds — it does not mean institutions are bullish; "
              "there is no rebound pattern after big outflows, so it is never a bottom signal. Daily flows correlate 0.60 with the past 3 days of price and ~0.05 with the next 1–10; "
              "four weeks after extreme outflow weeks averaged −3.5% (baseline +1.9%, p=0.20), after extreme inflows +6.6% (p=0.30, not significant).")
BASIS_TXT = "同概念不同市场：CME 是美国机构与基差套利，Deribit 是加密原生杠杆，绝对值常差几个百分点，只看各自方向和历史分位。"
BASIS_TXT_EN = "Same concept, different markets: CME is US institutions and basis trades, Deribit is crypto-native leverage; levels often differ by several points — read each one's direction and own percentile only."

REGISTRY = [
    # ================= 第一层：宏观流动性
    {"key": "ndx13", "层": 1, "组": "乐观度 · 美股腿", "组EN": "Optimism · equity leg", "级别": "核心", "等级": "已验证",
     "名称": "纳指 100 · 13 周涨跌", "EN": "Nasdaq-100 · 13w change", "series": s_ndx13, "fmt": "pcts", "freq": "w",
     "来源": "FRED · NASDAQ100", "滞后": 7, "raw": "fred_ndx", "rawfmt": "idx",
     "cuts": [(0, "偏弱", "Weak", "dn", 0), (None, "乐观", "Optimistic", "up", 0)],
     "说明": "美股乐观度第一指标：ln(纳指 / 13 周前纳指)。和「乐观共同因子」相关 0.95，L1 里排第一位。>0 = 乐观。",
     "说明EN": "First optimism gauge: ln(NDX / NDX 13 weeks ago). Correlates 0.95 with the common optimism factor. >0 = optimistic.",
     "依据": "13 周对数涨跌", "依据EN": "13-week log change"},
    {"key": "vix", "层": 1, "组": "乐观度 · 美股腿", "组EN": "Optimism · equity leg", "级别": "核心", "等级": "已验证",
     "名称": "VIX 恐慌指数", "EN": "VIX", "series": raw("fred_vix"), "fmt": "x", "freq": "d",
     "来源": "FRED · VIXCLS", "滞后": 6,
     "cuts": [(20, "平稳", "Calm", "up", 0), (None, "转弱（>20）", "Risk-off (>20)", "dn", 0)],
     "说明": "美股隐含波动率。BTC 跟跌不跟涨：VIX 跳升那几周 BTC 往往跌得比纳指还多。>20 视为乐观度转弱。",
     "说明EN": "US equity implied volatility. BTC follows the downside more than the upside, so a VIX spike usually hurts it more than the Nasdaq. >20 = optimism weakening.",
     "依据": "水平", "依据EN": "level"},
    {"key": "optimism_z", "层": 1, "组": "乐观度 · 美股腿", "组EN": "Optimism · equity leg", "级别": "核心", "等级": "已验证·方向",
     "名称": "乐观度综合 z", "EN": "Optimism composite z", "series": s_optimism, "fmt": "xs", "freq": "w",
     "来源": "FRED（自算）", "滞后": 7,
     "cuts": [(0, "乐观度弱", "Weak", "dn", 0), (None, "乐观度强", "Strong", "up", 0)],
     "说明": "纳指 13 周、VIX 取负、10 年通胀预期（T10YIE）13 周变化，三项各自从 2011 年起做扩张窗口 z 分数（不偷看未来）再取平均。>0 = 比历史平均乐观。",
     "说明EN": "Mean of expanding-window z-scores (from 2011, no look-ahead) of Nasdaq 13w change, −VIX and the 13w change in 10y breakeven inflation. >0 = more optimistic than average.",
     "依据": "三项 z 均值", "依据EN": "mean of 3 z-scores"},
    {"key": "baa13", "层": 1, "组": "乐观度 · 信用腿", "组EN": "Optimism · credit leg", "级别": "核心", "等级": "已验证",
     "名称": "BAA 信用利差 · 13 周变化", "EN": "BAA credit spread · 13w change", "series": s_baa13, "fmt": "pp", "freq": "w",
     "来源": "FRED · BAA10Y", "滞后": 7, "raw": "fred_baa10y", "rawfmt": "pct",
     "cuts": [(0, "信用收窄", "Narrowing", "up", 0), (None, "信用走阔", "Widening", "dn", 0)],
     "说明": "穆迪 BAA 公司债 − 10 年美债。信用腿主指标：2011 年以来和乐观共同因子相关 0.89，有全历史。13 周上升 = 走阔（悲观）。",
     "说明EN": "Moody's BAA corporate yield minus 10y Treasury. Main credit gauge, 0.89 correlation with the optimism factor since 2011. Rising over 13w = widening (pessimistic).",
     "依据": "13 周变化", "依据EN": "13-week change"},
    {"key": "nfci13", "层": 1, "组": "乐观度 · 信用腿", "组EN": "Optimism · credit leg", "级别": "核心", "等级": "已验证·方向",
     "名称": "金融条件 NFCI · 13 周变化", "EN": "NFCI · 13w change", "series": s_nfci13, "fmt": "xs", "freq": "w",
     "来源": "FRED · NFCI（周度）", "滞后": 13, "raw": "fred_nfci", "rawfmt": "x3",
     "cuts": [(0, "放松", "Easing", "up", 0), (None, "收紧", "Tightening", "dn", 0)],
     "说明": "芝加哥联储金融条件指数，0 以下 = 比历史平均宽松。13 周上升 = 收紧。每周三公布上周五的值。",
     "说明EN": "Chicago Fed National Financial Conditions Index; below 0 = looser than average. Rising over 13w = tightening. Published Wednesdays for the prior Friday.",
     "依据": "13 周变化", "依据EN": "13-week change"},
    {"key": "hy13", "层": 1, "组": "乐观度 · 信用腿", "组EN": "Optimism · credit leg", "级别": "辅助", "等级": "描述读数",
     "名称": "高收益利差 · 13 周变化", "EN": "High-yield spread · 13w change", "series": s_hy13, "fmt": "pp", "freq": "w",
     "来源": "FRED · BAMLH0A0HYM2", "滞后": 7, "raw": "fred_hy", "rawfmt": "pct",
     "cuts": [(-0.30, "快速收窄", "Narrowing fast", "up", 0), (0.30, "平稳", "Stable", "neutral", 0),
              (None, "快速走阔（先行提示）", "Widening fast (early warning)", "warn", 0)],
     "说明": "垃圾债比国债多付的利息。FRED 只公开近 3 年，没有长历史验证，只作先行提示：快速走阔时盯 BAA / NFCI 会不会跟上。±0.30pp 是本站设的提示阈值，未经回测。",
     "说明EN": "Junk-bond spread over Treasuries. FRED only publishes ~3 years, so it is an early-warning reading only. The ±0.30pp alert band is this site's own, not back-tested.",
     "依据": "13 周变化", "依据EN": "13-week change"},
    {"key": "real13", "层": 1, "组": "实际利率（状态变量）", "组EN": "Real rate (state variable)", "级别": "核心", "等级": "已验证·方向",
     "名称": "10 年实际利率 · 四态", "EN": "10y real yield · 4 states", "series": s_real13, "fmt": "pp", "freq": "w",
     "来源": "FRED · DFII10", "滞后": 7, "raw": "fred_dfii10", "rawfmt": "pct", "classify": classify_real,
     "cuts": [(-0.40, "下行", "Falling", "up", 0), (0.40, "平台", "Plateau", "neutral", 0), (None, "急升", "Surging", "dn", 0)],
     "说明": "实际利率不再是 L1 的第一指标（第一指标是乐观度），改作“状态变量”：它决定当下落在情境矩阵的哪一行，再和信用条件一起定档。"
             "13 周 ≥ +0.40pp = 急升，≤ −0.40pp = 下行，其余按水平 ≥ 1.0% 分高位 / 低位平台。",
     "说明EN": "The real yield is no longer L1's first gauge (optimism is); it is a state variable that picks the row of the scenario matrix and sets the regime together with credit conditions. "
               "13w ≥ +0.40pp = surging, ≤ −0.40pp = falling, otherwise high/low plateau by level ≥ 1.0%.",
     "级别注": "状态变量", "级别注EN": "state variable", "等级注": "2022 年后成立；2014~2021 年没有这种作用", "等级注EN": "holds since 2022; no such effect in 2014–2021",
     "界": ["≤ −0.40pp", "−0.40pp ~ +0.40pp（按水平 ≥ 1.0% 分高位 / 低位）", "≥ +0.40pp"],
     "界EN": ["≤ −0.40pp", "−0.40pp – +0.40pp (high/low by level ≥ 1.0%)", "≥ +0.40pp"],
     "依据": "13 周变化 + 水平", "依据EN": "13-week change + level"},
    {"key": "netliq13", "层": 1, "组": "流动性闸门", "组EN": "Liquidity gate", "级别": "核心", "等级": "已验证·方向",
     "名称": "美联储净流动性 · 13 周变化", "EN": "Fed net liquidity · 13w change", "series": s_netliq13, "fmt": "pcts", "freq": "w",
     "来源": "FRED · WALCL − WTREGEN − RRPONTSYD", "滞后": 9, "raw": "netliq", "rawfmt": "usd",
     "cuts": [(-2.72 + 1e-9, "大幅收缩", "Sharp contraction", "dn", 0), (0, "小幅收缩", "Mild contraction", "neutral", 0),
              (None, "扩张", "Expanding", "neutral", 0)],
     "界": ["≤ −2.72%", "−2.72% ~ 0", "≥ 0"], "界EN": ["≤ −2.72%", "−2.72% – 0", "≥ 0"],
     "说明": "美联储总资产 − 财政部 TGA − 隔夜逆回购。≤ −2.72% 且美元 13 周走强 → 闸门触发（市场上的钱在变少、美元在走强）；扩张时闸门不起作用，不算顺风。2024-05 后领先关系在变弱，2026 年底复核。",
     "说明EN": "Fed assets − Treasury General Account − overnight RRP. ≤ −2.72% with a stronger dollar over 13w trips the gate (money is draining while the dollar strengthens); expansion does not count as a tailwind. Weakening since 2024-05; review end-2026.",
     "依据": "13 周变化", "依据EN": "13-week change"},
    {"key": "usd13", "层": 1, "组": "流动性闸门", "组EN": "Liquidity gate", "级别": "辅助", "等级": "已验证",
     "名称": "广义美元 · 13 周变化", "EN": "Broad dollar · 13w change", "series": s_usd13, "fmt": "pcts", "freq": "w",
     "来源": "FRED · DTWEXBGS", "滞后": 10, "raw": "fred_broad_usd", "rawfmt": "idx",
     "cuts": [(0, "美元走弱", "Weaker", "up", 0), (None, "美元走强", "Stronger", "dn", 0)],
     "说明": "贸易加权美元（对 26 种货币）。只作确认信号，和净流动性组合成闸门，单独不计入判定。",
     "说明EN": "Trade-weighted dollar vs 26 currencies. Confirmation only; combined with net liquidity for the gate.",
     "依据": "13 周变化", "依据EN": "13-week change"},
    # ---- L1-B 加密资金通道（只确认、不预测）：稳定币 → 资金轮动矩阵（页面插在稳定币和 ETF 之间）→ ETF → 期货升水 → 单列观察
    {"key": "stable_expay13", "层": 1, "组": G_SC[0], "组EN": G_SC[1], "级别": "辅助", "等级": "已验证·方向",
     "名称": "稳定币主线（去重）· 13 周", "EN": "Stablecoin main line (de-duplicated) · 13w", "series": s_expay13, "fmt": "pcts",
     "freq": "w", "来源": "DefiLlama（逐币）", "滞后": 9, "raw": "stable_expay", "rawfmt": "usd", "w52": w52(s_stable_expay),
     "classify": relation_to_price(STABLE_CUTS), "cuts": STABLE_CUTS,
     "说明": "= 全部美元稳定币 − 支付 / 机构类（PYUSD、RLUSD、USDG、USDGO、USDP、GUSD、U）− 生息 / 合成类（USDe、USDf、USDS、DAI 等，"
             "部分是拿 USDT / USDC 抵押铸造的，不剔除会重复计算）。不用 USDT+USDC：会漏掉 FDUSD、USD1 等交易用币，也去不掉支付类和重复计算的生息类。"
             "价格先动、稳定币后增，只确认、不埋伏：稳定币增速和过去 13 周 BTC 涨跌相关 0.60，和未来 13 周相关 −0.26。",
     "说明EN": "= all USD stablecoins − payment/institutional coins (PYUSD, RLUSD, USDG, USDGO, USDP, GUSD, U) − yield/synthetic coins "
               "(USDe, USDf, USDS, DAI… partly minted against USDT/USDC, so keeping them double-counts). Not USDT+USDC, which misses FDUSD/USD1 "
               "and keeps the noise. Price moves first, stablecoins follow — confirm, don't front-run: growth correlates 0.60 with the past 13 weeks of BTC and −0.26 with the next 13.",
     "依据": "13 周变化", "依据EN": "13-week change"},
    {"key": "stable_bullets13", "层": 1, "组": G_SC[0], "组EN": G_SC[1], "级别": "辅助", "等级": "已验证·方向",
     "名称": "交易子弹 · 剔除 Tron", "EN": "Trading bullets · ex-Tron", "series": s_bullets13, "fmt": "pcts",
     "freq": "w", "来源": "DefiLlama（逐币 + Tron 链）", "滞后": 9, "raw": "stable_bullets", "rawfmt": "usd", "w52": w52(s_stable_bullets),
     "classify": relation_to_price(STABLE_CUTS), "cuts": STABLE_CUTS,
     "说明": "交易核心（USDT、USDC、FDUSD、USD1、TUSD、USDD）− Tron 链稳定币。ETF 时代和 BTC 13 周相关 0.52，最贴近交易所和主流链上的资金。"
             "价格先动、稳定币后增，只确认、不埋伏。",
     "说明EN": "Trading core (USDT, USDC, FDUSD, USD1, TUSD, USDD) minus all stablecoins on Tron. 0.52 correlation with BTC over 13 weeks in the ETF era — "
               "the closest proxy for exchange-side dry powder. Confirm, don't front-run.",
     "依据": "13 周变化", "依据EN": "13-week change"},
    {"key": "stable_core13", "层": 1, "组": G_SC[0], "组EN": G_SC[1], "级别": "辅助", "等级": "描述读数",
     "名称": "交易子弹 · 含 Tron（并列口径）", "EN": "Trading bullets · incl. Tron (parallel)", "series": s_core13, "fmt": "pcts",
     "freq": "w", "来源": "DefiLlama（逐币）", "滞后": 9, "raw": "stable_core", "rawfmt": "usd", "w52": w52(lv("stable_core")),
     "cuts": STABLE_CUTS,
     "说明": "交易核心不剔除 Tron。Tron 上的 USDT 有汇款支付，也有场外入金和交易所放在 Tron 上的币，链上分不开，所以含 Tron、剔除 Tron 两种口径并列看。",
     "说明EN": "Trading core without removing Tron. Tron USDT mixes remittances with OTC on-ramps and exchange hot wallets, which cannot be separated on-chain — so both lenses are shown.",
     "依据": "13 周变化", "依据EN": "13-week change"},
    {"key": "stable_yield13", "层": 1, "组": G_SC[0], "组EN": G_SC[1], "级别": "辅助", "等级": "描述读数",
     "名称": "生息 / 合成稳定币 · 13 周", "EN": "Yield / synthetic stablecoins · 13w", "series": s_yield13, "fmt": "pcts",
     "freq": "w", "来源": "DefiLlama（逐币）", "滞后": 9, "raw": "stable_yield", "rawfmt": "usd", "w52": w52(lv("stable_yield")),
     "cuts": [(-1, "杠杆退潮", "Leverage receding", "neutral", 0), (1, "持平", "Flat", "neutral", 0), (None, "杠杆扩张", "Leverage building", "warn", 0)],
     "说明": "链上杠杆温度计：收缩 = 杠杆退潮。USDe、USDf、USDS、DAI 等合计（BFUSD 不在 DefiLlama 上），单列观察，不加回主线。",
     "说明EN": "On-chain leverage thermometer: shrinking = leverage receding. USDe, USDf, USDS, DAI… (BFUSD is not on DefiLlama). Shown separately, never added back to the main line.",
     "依据": "13 周变化", "依据EN": "13-week change"},
    {"key": "etf13", "层": 1, "组": G_ETF[0], "组EN": G_ETF[1], "级别": "辅助", "等级": "已验证·方向",
     "名称": "现货 ETF · 近 13 周净流入", "EN": "Spot ETF · 13-week net flow", "series": s_etf13, "fmt": "usds",
     "freq": "d", "来源": "Farside（haturatu 镜像）", "滞后": 5, "raw": "etf_flow", "rawfmt": "usds",
     "cuts": ETF_CUTS, "说明": ETF_TXT, "说明EN": ETF_TXT_EN, "依据": "91 天合计", "依据EN": "91-day sum"},
    {"key": "etf28", "层": 1, "组": G_ETF[0], "组EN": G_ETF[1], "级别": "辅助", "等级": "已验证·方向",
     "名称": "现货 ETF · 近 4 周净流入", "EN": "Spot ETF · 4-week net flow", "series": s_etf28, "fmt": "usds",
     "freq": "d", "来源": "Farside（haturatu 镜像）", "滞后": 5, "raw": "etf_flow", "rawfmt": "usds",
     "cuts": ETF_CUTS, "说明": ETF_TXT, "说明EN": ETF_TXT_EN, "依据": "28 天合计", "依据EN": "28-day sum"},
    {"key": "cme_basis", "自录": True, "层": 1, "组": G_FUT[0], "组EN": G_FUT[1], "级别": "辅助", "等级": "描述读数",
     "名称": "H1 · CME 近月年化升水", "EN": "H1 · CME front-month annualized basis", "series": raw("cme_basis"), "fmt": "pct1",
     "freq": "d", "来源": "Yahoo · CME 近月合约（每天抓一次）", "滞后": 4, "classify": own_pct_zone(),
     "cuts": [(None, "—", "—", "neutral", 0)],
     "说明": "(CME 近月 / 同一时点现货 − 1) × 365 / 剩余天数，到期前约 5 个交易日换下一张；Yahoo 每天只在日更时抓一次。" + BASIS_TXT,
     "说明EN": "(CME front month / spot at the same moment − 1) × 365 / days to expiry, rolling ~5 trading days before expiry; fetched once a day. " + BASIS_TXT_EN,
     "依据": "自身历史分位", "依据EN": "own-history percentile"},
    {"key": "deribit_basis", "自录": True, "层": 1, "组": G_FUT[0], "组EN": G_FUT[1], "级别": "辅助", "等级": "描述读数",
     "名称": "H2 · Deribit 3 个月年化升水", "EN": "H2 · Deribit 3-month annualized basis", "series": raw("deribit_basis"), "fmt": "pct1",
     "freq": "d", "来源": "Deribit（前后两张插值成固定 90 天）", "滞后": 3, "classify": own_pct_zone(),
     "cuts": [(None, "—", "—", "neutral", 0)],
     "说明": "前后两张交割合约按剩余天数插值成固定 90 天（插不了时取剩余 ≥30 天、最接近 90 天的一张）。" + BASIS_TXT,
     "说明EN": "Two delivery contracts interpolated to a constant 90 days (else the nearest contract with ≥30 days left). " + BASIS_TXT_EN,
     "依据": "自身历史分位", "依据EN": "own-history percentile"},
    {"key": "stable_tron13", "层": 1, "组": G_SEP[0], "组EN": G_SEP[1], "级别": "辅助", "等级": "监控",
     "名称": "Tron 链稳定币 · 13 周", "EN": "Stablecoins on Tron · 13w", "series": s_tron13, "fmt": "pcts",
     "freq": "w", "来源": "DefiLlama（按链）", "滞后": 9, "raw": "stable_tron", "rawfmt": "usd", "w52": w52(lv("stable_tron")),
     "cuts": [(-1, "收缩", "Contracting", "neutral", 0), (1, "持平", "Flat", "neutral", 0), (None, "扩张", "Expanding", "neutral", 0)],
     "说明": "Tron 是混合用途：汇款支付、场外入金、交易所放在 Tron 上的币都有。已含在主线（去重）里，只在「交易子弹」里剔除。"
             "与 BTC 周度相关 0.00、13 周 0.15（2022–2026 全段 13 周 0.55）。",
     "说明EN": "Tron is mixed-use (remittances, OTC on-ramps, exchange wallets). Included in the main line, removed only from trading bullets. "
               "Correlation with BTC: 0.00 weekly, 0.15 over 13 weeks (0.55 over 2022–2026).",
     "依据": "13 周变化", "依据EN": "13-week change"},
    {"key": "stable_pay13", "层": 1, "组": G_SEP[0], "组EN": G_SEP[1], "级别": "辅助", "等级": "监控",
     "名称": "支付 / 机构稳定币 · 13 周", "EN": "Payment / institutional stablecoins · 13w", "series": s_pay13, "fmt": "pcts",
     "freq": "w", "来源": "DefiLlama（逐币）", "滞后": 9, "raw": "stable_pay", "rawfmt": "usd", "w52": w52(lv("stable_pay")),
     "cuts": [(-1, "收缩", "Contracting", "neutral", 0), (1, "持平", "Flat", "neutral", 0), (None, "扩张", "Expanding", "neutral", 0)],
     "说明": "支付机构稳定币不是交易资金：一年变成 2.8 倍，与 BTC 13 周相关 −0.43（BTC 弱时反而增长）。不计入主线。",
     "说明EN": "Payment stablecoins are not trading money: 2.8× in a year, −0.43 correlation with BTC over 13 weeks (they grow when BTC is weak). Excluded from the main line.",
     "依据": "13 周变化", "依据EN": "13-week change"},
    {"key": "btc_ndx_corr", "层": 1, "组": "联动与监控", "组EN": "Linkage & monitoring", "级别": "辅助", "等级": "描述读数",
     "名称": "BTC − 纳指 52 周滚动相关", "EN": "BTC–Nasdaq 52w rolling correlation", "series": s_btc_ndx_corr, "fmt": "x", "freq": "w",
     "来源": "CoinMetrics + FRED（自算）", "滞后": 10,
     "cuts": [(0.2, "低相关（纳指类规则降权）", "Low (down-weight Nasdaq rules)", "warn", 0), (None, "正常联动", "Normal linkage", "neutral", 0)],
     "说明": "周对数收益的 52 周滚动相关。明显下降时，纳指 13 周和「跟跌不跟涨」规则要降权；2024 年曾回落到 ≈0。0.2 是本站设的提示线。",
     "说明EN": "52-week rolling correlation of weekly log returns. When it drops, Nasdaq-based rules lose weight; it fell to ~0 in 2024. 0.2 is this site's alert line.",
     "依据": "52 周相关", "依据EN": "52-week correlation"},
    {"key": "tokstock", "自录": True, "层": 1, "组": "联动与监控", "组EN": "Linkage & monitoring", "级别": "辅助", "等级": "监控",
     "名称": "美股代币化 / 稳定币市值", "EN": "Tokenized stocks / stablecoin cap", "series": s_tokstock, "fmt": "pct", "freq": "d",
     "来源": "CoinGecko 类目快照", "滞后": 3,
     "cuts": [(3, "未达纳入门槛", "Below threshold", "neutral", 0), (None, "超过 3%（需纳入稳定币口径调整）", "Above 3% (adjust stablecoin lines)", "warn", 0)],
     "说明": "买美股代币时稳定币一般流到发行方换成美元，会减少稳定币供给。规模 >稳定币 3% 或成交 >5% 才纳入稳定币口径调整，现在只记录。",
     "说明EN": "Buying tokenized stocks usually drains stablecoins to the issuer. Only above 3% of stablecoin cap (or 5% of volume) does it enter the stablecoin adjustment; recorded only.",
     "依据": "市值占比", "依据EN": "cap ratio"},
    {"key": "fred_t10y2y", "层": 1, "组": "观察项（测过，未达可用标准）", "组EN": "Watch only (tested, not usable)", "级别": "观察", "等级": "观察项",
     "名称": "2Y / 10Y 利差", "EN": "2Y/10Y curve", "series": raw("fred_t10y2y"), "fmt": "pct", "freq": "d",
     "来源": "FRED · T10Y2Y", "滞后": 6,
     "cuts": [(0, "倒挂", "Inverted", "neutral", 0), (None, "正常", "Normal", "neutral", 0)],
     "说明": "周度变化和 BTC 相关只有 0.06；倒挂期 BTC 反而更好，和「倒挂=衰退=利空」方向相反，独立样本约 18 段。只做观察，不定参数。",
     "说明EN": "Weekly correlation with BTC only 0.06; BTC did better during inversions, the opposite of the folk rule. ~18 independent samples. Watch only.",
     "依据": "水平", "依据EN": "level"},

    # ================= 第二层：周期定位 —— 层结论 = L2 状态机（l2/）；下面 6 个指标是状态机的输入，卡片 + 详情页展示全历史
    # 区间和证据等级全部来自《BTC周期层L2研究》（不另定阈值）；数据由 l2/l2_daily.py 每天输出 data/l2/l2_series.json
    {"key": "mvrv", "层": 2, "组": G_L2V[0], "组EN": G_L2V[1], "级别": "核心", "等级": "已验证·方向",
     "等级注": "分档有效；「< 1 = 底」本轮已证伪", "等级注EN": "bands hold; '< 1 = bottom' failed this cycle",
     "名称": "MVRV（价格 ÷ 全网平均成本）", "EN": "MVRV (price ÷ realized price)", "series": raw("l2_mvrv"), "fmt": "x3", "freq": "d",
     "来源": "Coin Metrics（l2_daily.py）", "滞后": 3, "链上": True, "出处": "L2 研究 §2.2、§2.4", "出处EN": "L2 study §2.2, §2.4",
     "cuts": [(1.0, "底部区", "Bottom zone", "up", 0), (1.5, "低估", "Undervalued", "up", 0), (2.0, "中间区", "Mid zone", "neutral", 0),
              (None, "高估区", "Overvalued", "dn", 0)],
     "说明": "市值 ÷ 已实现市值 = 价格 ÷ 全网平均持币成本。「< 1 = 底」的固定阈值本轮第一次没触发（本轮熊市最低 1.10），仍显示，但只按分档看方向。",
     "说明EN": "Market cap ÷ realized cap = price ÷ the network-wide average cost. The fixed '< 1 = bottom' rule failed for the first time this cycle (the low was 1.10); still shown, but only the bands are used.",
     "解读": {"中间区": "当前 {v}，在 1.5~2 中间区。这个区间之后一年为正的比例，2014-17、2018-21、2022-26 三个年代分别是 64%、64%、52%，最近一个年代接近抛硬币。",
              "*": "当前 {v}，在「{zone}」。"},
     "解读EN": {"中间区": "Now {v}, in the 1.5–2 mid zone. The share of positive following years was 64%, 64% and 52% in 2014-17, 2018-21 and 2022-26 — the latest era is close to a coin flip.",
                "*": "Now {v}, in the '{zone}' zone."},
     "解读尾": "另外「MVRV < 1 就是底」本轮第一次没触发（本轮熊市最低 1.10），固定阈值已失效。",
     "解读尾EN": "Also, 'MVRV < 1 = bottom' did not trigger this cycle for the first time (the bear low was 1.10); the fixed threshold no longer works.",
     "依据": "水平", "依据EN": "level"},
    {"key": "price_200wma", "层": 2, "组": G_L2V[0], "组EN": G_L2V[1], "级别": "核心", "等级": "已验证·方向",
     "名称": "价格 / 200 周均线", "EN": "Price / 200-week MA", "series": raw("l2_price_200wma"), "fmt": "x3", "freq": "d",
     "来源": "Coin Metrics（l2_daily.py）", "滞后": 3, "链上": True, "出处": "L2 研究 §2.4", "出处EN": "L2 study §2.4",
     "cuts": [(1.0, "底部区信号", "Bottom-zone signal", "up", 0), (1.5, "低估", "Undervalued", "up", 0), (2.0, "中间区", "Mid zone", "neutral", 0),
              (None, "高估区", "Overvalued", "dn", 0)],
     "说明": "价格 ÷ 最近 200 周（1,400 天）收盘均价。< 1 是底部区信号之一；≥ 2 且 MVRV ≥ 2 是顶部风险信号之一。研究代码在攒满 1,000 天后就开始算均线，所以序列比满 200 周早一年出值。",
     "说明EN": "Price ÷ the average close of the last 200 weeks (1,400 days). < 1 is a bottom-zone signal; ≥ 2 together with MVRV ≥ 2 is a top-risk signal. The study code starts the average after 1,000 days, a year before a full 200 weeks.",
     "解读": {"低估": "当前 {v}，在 1~1.5 低估区。这个区间之后一年为正的比例，三个年代分别是 100% / 100% / 89%。", "*": "当前 {v}，在「{zone}」。"},
     "解读EN": {"低估": "Now {v}, in the 1–1.5 undervalued zone. The following year was positive 100% / 100% / 89% of the time across the three eras.",
                "*": "Now {v}, in the '{zone}' zone."},
     "依据": "比值", "依据EN": "ratio"},
    {"key": "psip", "层": 2, "组": G_L2V[0], "组EN": G_L2V[1], "级别": "核心", "等级": "已验证·方向",
     "等级注": "只标熊底区，不能定底", "等级注EN": "marks the bottom zone only, cannot time the bottom",
     "名称": "盈利供应占比", "EN": "Supply in profit", "series": raw("l2_psip"), "fmt": "pct1", "freq": "d",
     "来源": "bitview.space（l2_daily.py）", "滞后": 3, "链上": True, "出处": "L2 研究 §3.4 #10", "出处EN": "L2 study §3.4 #10",
     "cuts": [(50, "熊底区信号", "Bear-bottom signal", "up", 0), (None, "非底部区", "Not a bottom zone", "neutral", 0)],
     "说明": "持币成本低于现价（处在浮盈）的币占全部供应的比例。",
     "说明EN": "Share of all coins whose cost basis is below the current price (in profit).",
     "解读": "当前 {v}。四轮熊底附近都低于过 50%，但同一轮会多次触发，所以只能说明「在熊底区」，不能用来定底。",
     "解读EN": "Now {v}. It dipped below 50% around all four bear bottoms, but fires several times per cycle, so it only says 'in the bottom zone' and cannot time the bottom.",
     "依据": "占比", "依据EN": "share"},
    {"key": "rpl365", "层": 2, "组": G_L2V[0], "组EN": G_L2V[1], "级别": "核心", "等级": "已验证·方向",
     "名称": "一年已实现盈亏比", "EN": "1-year realized profit / loss ratio", "series": raw("l2_rpl365"), "fmt": "x3", "freq": "d",
     "来源": "bitview.space（l2_daily.py）", "滞后": 3, "链上": True, "出处": "L2 研究 §3.4 #3", "出处EN": "L2 study §3.4 #3",
     "cuts": [(1, "底部区信号·亮", "Bottom-zone signal · on", "up", 0), (None, "非底部区", "Not a bottom zone", "neutral", 0)],
     "说明": "过去 365 天卖币实现的利润合计 ÷ 实现的亏损合计。< 1 = 一年里卖出时亏的比赚的多，属于投降式卖出。",
     "说明EN": "Realized profit ÷ realized loss summed over the past 365 days. < 1 = sellers lost more than they made over a year — capitulation.",
     "解读": "当前 {v}。历史上跌破 1 都在真实底 ±44 天内；本轮 2026-09-15 才出现，在 6/30 最低点之后 77 天。",
     "解读EN": "Now {v}. In history it dropped below 1 within ±44 days of the true bottom; this cycle it only did so on 2026-09-15, 77 days after the 6/30 low.",
     "依据": "比值", "依据EN": "ratio"},
    {"key": "lth_share", "层": 2, "组": G_L2V[0], "组EN": G_L2V[1], "级别": "核心", "等级": "假设",
     "等级注": "4 轮里 3 轮成立", "等级注EN": "held in 3 of 4 cycles",
     "名称": "长期持有者占比（剔除 >7 年）", "EN": "Long-term holder share (ex >7y)", "series": raw("l2_lth_share"), "fmt": "pct1", "freq": "d",
     "来源": "bitview.space（l2_daily.py）", "滞后": 3, "链上": True, "出处": "L2 研究 §3.5 #21", "出处EN": "L2 study §3.5 #21",
     "cuts": [(75 + 1e-9, "非底部区", "Not a bottom zone", "neutral", 0), (None, "熊底区信号·亮", "Bear-bottom signal · on", "up", 0)],
     "界": ["≤ 75%", "> 75%"], "界EN": ["≤ 75%", "> 75%"],
     "说明": "持有超过 155 天的币（剔除 7 年以上没动过的，多半已丢失）占流通供应（同样剔除）的比例。",
     "说明EN": "Coins held longer than 155 days as a share of supply, both excluding coins unmoved for over 7 years (mostly lost).",
     "解读": "当前 {v}。C1、C3 在底前 32~48 天达到 75%，C2 整轮没达到（最高 74.2%），所以只是假设。",
     "解读EN": "Now {v}. C1 and C3 reached 75% 32–48 days before the bottom; C2 never did (peak 74.2%), so this is only a hypothesis.",
     "依据": "占比", "依据EN": "share"},
    {"key": "green_black", "层": 2, "组": G_L2V[0], "组EN": G_L2V[1], "级别": "核心", "等级": "已验证·方向",
     "等级注": "本轮未触发", "等级注EN": "not triggered this cycle",
     "名称": "绿 / 黑比（6 月-10 年成本 ÷ 0-10 年成本）", "EN": "Green / black ratio (6m–10y cost ÷ 0–10y cost)", "series": raw("l2_green_black"),
     "fmt": "x3", "freq": "d", "来源": "bitview.space（l2_daily.py）", "滞后": 3, "链上": True, "出处": "L2 研究 §3.5 #22", "出处EN": "L2 study §3.5 #22",
     "cuts": [(1, "未达", "Not reached", "neutral", 0), (None, "底部确认", "Bottom confirmation", "up", 0)],
     "说明": "持有 6 个月到 10 年的币的平均成本 ÷ 10 年内全部币的平均成本。≥ 1 = 新买的人成本反而更低，熊市够深时才会出现。",
     "说明EN": "Average cost of coins held 6 months–10 years ÷ average cost of all coins moved within 10 years. ≥ 1 = recent buyers sit on a lower cost; only happens in deep bear markets.",
     "解读": "当前 {v}。历史上升到 1 都在底部 ±60 天内；本轮最高 0.985（8/17），没到 1，原因是熊市不够深。",
     "解读EN": "Now {v}. Historically it reached 1 within ±60 days of the bottom; this cycle it peaked at 0.985 (8/17) and never got there because the bear market was not deep enough.",
     "依据": "比值", "依据EN": "ratio"},
    # ================= 第三层：筹码结构 —— 层结论 = l3/l3_daily.py 的价格位置 + 大波动预警（《BTC筹码层L3研究》2026-10-11）
    # 只有三条通过检验（STH 成本 +1σ 压力区、STH 成本参考支撑、低波动 + 集中预警），最高到「已验证·方向」；其余只作同步描述，不叫支撑 / 压力 / 信号
    {"key": "l3_p1s", "层": 3, "组": G_L3A[0], "组EN": G_L3A[1], "级别": "核心", "等级": "已验证·方向", "等级注": "近年更强", "等级注EN": "stronger in recent years",
     "名称": "短期持有者成本 +1σ（上方压力区）", "EN": "STH cost +1σ (pressure zone above)", "series": raw("l3_p1s_gap"), "fmt": "pcts", "freq": "d",
     "来源": "bitview.space + Coin Metrics（l3_daily.py）", "滞后": 3, "链上": True, "出处": "L3 研究 §4.2", "出处EN": "L3 study §4.2", "raw": "l3_p1s", "rawfmt": "price",
     "cuts": [(-2, "已冲过（收盘站上 2% 以上）", "Broken through (close > 2% above)", "neutral", 0),
              (2, "正在压力区（±2%）", "Inside the pressure zone (±2%)", "warn", 0),
              (None, "压力区在上方", "Pressure zone above", "neutral", 0)],
     "界": ["< −2%", "−2% ~ +2%", "> +2%"], "界EN": ["< −2%", "−2% to +2%", "> +2%"],
     "说明": "短期持有者（链上不动不到约 155 天的币）的平均成本 ×（过去 4 年 STH-MVRV 均值 + 1 个标准差），目前约等于 STH 成本 × 1.17。读数 = 这条线离现价多远：正数 = 线在现价上方。它是一个区域（上下 2%），不是一根精确的线。",
     "说明EN": "The short-term holder cost basis (coins unmoved for under ~155 days) × (4-year mean of STH-MVRV + 1 standard deviation), currently about STH cost × 1.17. The reading is how far the line sits from price: positive = above price. It is a zone (±2%), not a precise line.",
     "解读": "当前压力区离现价 {v}。2012 年以来价格从下方碰到这里 27 次，30 天内没被有效突破 63%，形状一样、位置不对的假线只有 42%；2018 年后 72% 对 44%，越到近期越强。冲过去并站上 STH-MVRV 1.3 后，历史上多是趋势延续，不据此做空。",
     "解读EN": "The pressure zone is {v} from price. Since 2012 price came up to it 27 times and was not broken within 30 days 63% of the time, versus 42% for same-shaped placebo lines; since 2018 72% vs 44% — stronger in recent years. Once price breaks through and holds STH-MVRV 1.3, history mostly shows a continuing trend, so it is not a short signal.",
     "依据": "压力区离现价", "依据EN": "zone vs price"},
    {"key": "l3_sth", "层": 3, "组": G_L3A[0], "组EN": G_L3A[1], "级别": "核心", "等级": "已验证·方向", "等级注": "2018 年后接近随机", "等级注EN": "near random since 2018",
     "名称": "短期持有者成本（参考支撑）", "EN": "STH cost (reference support)", "series": raw("l3_sth_gap"), "fmt": "pcts", "freq": "d",
     "来源": "bitview.space（l3_daily.py）", "滞后": 3, "链上": True, "出处": "L3 研究 §4.1", "出处EN": "L3 study §4.1", "raw": "l3_sth_rp", "rawfmt": "price",
     "cuts": [(0, "价格在上方（短期持有者整体浮盈）", "Price above (short-term holders in profit)", "neutral", 0),
              (None, "价格在下方（短期持有者整体浮亏）", "Price below (short-term holders under water)", "neutral", 0)],
     "界": ["< 0（线在现价下方）", "≥ 0（线在现价上方）"], "界EN": ["< 0 (line below price)", "≥ 0 (line above price)"],
     "说明": "最近约 5 个月买入、之后没动过的币的平均成本。读数 = 这条线离现价多远：负数 = 线在现价下方。",
     "说明EN": "Average cost of coins bought in roughly the last five months and not moved since. The reading is how far the line sits from price: negative = below price.",
     "解读": "当前这条线离现价 {v}。全样本回落到这里后 30 天守住 60.5%（假线 38.5%），但效果几乎全在 2012~17 年；2018 年后 47% 对 41%，接近随机，只作背景参考。",
     "解读EN": "The line is {v} from price. Across the full sample a pullback to it held for 30 days 60.5% of the time (placebo 38.5%), but almost all of that edge is from 2012–17; since 2018 it is 47% vs 41%, close to random — background only, no position weight.",
     "依据": "成本线离现价", "依据EN": "line vs price"},
    {"key": "l3_conc", "层": 3, "组": G_L3A[0], "组EN": G_L3A[1], "级别": "核心", "等级": "已验证·方向", "等级注": "只和低波动同时看", "等级注EN": "only together with low volatility",
     "名称": "筹码集中度（现价 ±5%）", "EN": "Supply concentration (price ±5%)", "series": raw("l3_conc"), "fmt": "pct1", "freq": "d",
     "来源": "bitview.space URPD（l3_daily.py）", "滞后": 9, "链上": True, "出处": "L3 研究 §4.4", "出处EN": "L3 study §4.4",
     "cuts": [(12, "不集中（< 12%）", "Not concentrated (< 12%)", "neutral", 0), (None, "集中（≥ 12%）", "Concentrated (≥ 12%)", "warn", 0)],
     "说明": "最新一张筹码分布（URPD，按每枚币最后一次移动时的价格分档）里，现价上下 5% 价格区间的持币量 ÷ 全部持币量（不含价格为 0 的远古币）。2012 年起每周日一张做历史，之后每天追加。12% = 2022 年以来低波动周的中位数。",
     "说明EN": "In the latest URPD (coins bucketed by the price at which they last moved), the supply within ±5% of price ÷ total supply (excluding zero-price ancient coins). History uses one snapshot every Sunday since 2012, then one a day. 12% is the median of low-volatility weeks since 2022.",
     "解读": "当前 {v}。单看集中度高，之后波动反而偏低（集中本身说明在横盘）；只有和低波动同时出现时，之后 30 天的绝对涨跌才明显更大。",
     "解读EN": "Now {v}. On its own, high concentration is followed by lower volatility (it simply means a range); only together with low volatility are the next 30 days' absolute moves clearly larger.",
     "依据": "±5% 内持币占比", "依据EN": "supply share within ±5%"},
    {"key": "l3_vol30", "层": 3, "组": G_L3A[0], "组EN": G_L3A[1], "级别": "核心", "等级": "已验证·方向",
     "名称": "BTC 30 天年化波动", "EN": "BTC 30-day annualized volatility", "series": raw("l3_vol30"), "fmt": "pct1", "freq": "d",
     "来源": "Coin Metrics（l3_daily.py）", "滞后": 3, "链上": True, "出处": "L3 研究 §4.4", "出处EN": "L3 study §4.4",
     "cuts": [(40, "低波动（< 40%）", "Low volatility (< 40%)", "warn", 0), (None, "非低波动（≥ 40%）", "Not low (≥ 40%)", "neutral", 0)],
     "说明": "日对数收益 30 日标准差 × √365。40% ≈ 2022 年以来的下三分之一。",
     "说明EN": "30-day standard deviation of daily log returns × √365. 40% is roughly the bottom third since 2022.",
     "解读": "当前 {v}。低于 40% 且筹码集中度 ≥ 12% 时，大波动预警亮。",
     "解读EN": "Now {v}. Below 40% together with supply concentration ≥ 12%, the large-move warning turns on.",
     "依据": "年化", "依据EN": "annualized"},
    {"key": "l3_sth_mvrv", "层": 3, "组": G_L3D[0], "组EN": G_L3D[1], "级别": "辅助", "等级": "描述读数",
     "名称": "STH-MVRV（价格 ÷ 短期持有者成本）", "EN": "STH-MVRV (price ÷ STH cost)", "series": raw("l3_sth_mvrv"), "fmt": "x3", "freq": "d",
     "来源": "bitview.space（l3_daily.py）", "滞后": 3, "链上": True, "出处": "L3 研究 §4.5", "出处EN": "L3 study §4.5",
     "cuts": [(1, "短期持有者整体浮亏", "Short-term holders under water", "neutral", 0), (1.3, "短期持有者整体浮盈", "Short-term holders in profit", "neutral", 0),
              (None, "趋势区（≥ 1.3，假设）", "Trend zone (≥ 1.3, hypothesis)", "neutral", 0)],
     "说明": "1 = 短期持有者整体不赚不亏。站上 1.3 之后 30 天多是继续涨（动量），2018 年后只有 14 次，记为假设。",
     "说明EN": "1 = short-term holders break even. After crossing 1.3 the next 30 days mostly kept rising (momentum); only 14 cases since 2018, so it is a hypothesis.",
     "依据": "比值", "依据EN": "ratio"},
    {"key": "l3_sth_psip", "层": 3, "组": G_L3D[0], "组EN": G_L3D[1], "级别": "辅助", "等级": "描述读数",
     "名称": "短期持有者盈利供应占比", "EN": "STH supply in profit", "series": raw("l3_sth_psip"), "fmt": "pct1", "freq": "d",
     "来源": "bitview.space（l3_daily.py）", "滞后": 3, "链上": True, "出处": "L3 研究 §4.5", "出处EN": "L3 study §4.5",
     "cuts": [(None, "只作描述", "Descriptive only", "neutral", 0)],
     "说明": "短期持有者手里处在浮盈的币 ÷ 短期持有者全部持币。「跌破 / 站上 50% 是多空分界」已证伪：穿越后 30 天和同状态普通日子没有区别。",
     "说明EN": "Short-term holder coins in profit ÷ all short-term holder coins. 'Crossing 50% marks bull/bear' failed testing: the next 30 days look like any other day in the same state.",
     "依据": "占比", "依据EN": "share"},
    {"key": "l3_sth_sopr", "层": 3, "组": G_L3D[0], "组EN": G_L3D[1], "级别": "辅助", "等级": "描述读数",
     "名称": "STH-SOPR（7 日均）", "EN": "STH-SOPR (7-day mean)", "series": raw("l3_sth_sopr7"), "fmt": "x3", "freq": "d",
     "来源": "bitview.space（l3_daily.py）", "滞后": 3, "链上": True, "出处": "L3 研究 §4.5", "出处EN": "L3 study §4.5",
     "cuts": [(None, "只作描述", "Descriptive only", "neutral", 0)],
     "说明": "当天被卖出的短期持有者的币，卖价 ÷ 买价。「SOPR = 1 是牛市支撑、熊市压力」已证伪：穿越 1 之后的收益和同状态的普通日子没有区别。",
     "说明EN": "For short-term holder coins spent that day, sell price ÷ buy price. 'SOPR = 1 is bull support / bear resistance' failed testing: returns after crossing 1 match ordinary days in the same state.",
     "依据": "7 日均", "依据EN": "7-day mean"},
    {"key": "l3_whale4w", "层": 3, "组": G_L3D[0], "组EN": G_L3D[1], "级别": "辅助", "等级": "描述读数",
     "名称": "≥ 1,000 枚地址持币（4 周变化）", "EN": "Addresses holding ≥ 1,000 BTC (4-week change)", "series": raw("l3_whale4w_pct"), "fmt": "pcts", "freq": "d",
     "来源": "bitview.space（l3_daily.py）", "滞后": 3, "链上": True, "出处": "L3 研究 §4.6", "出处EN": "L3 study §4.6", "raw": "l3_whale", "rawfmt": "btc",
     "cuts": [(None, "同步描述", "Coincident description", "neutral", 0)],
     "说明": "余额 ≥ 1,000 枚的地址合计持币的 4 周变化。地址 ≠ 实体：交易所热钱包、ETF 托管会混在里面。和未来 4 周涨跌没有稳定关系，只作同步描述，不能读成「鲸鱼增持 → 要涨」。",
     "说明EN": "4-week change in coins held by addresses with ≥ 1,000 BTC. Addresses are not entities: exchange hot wallets and ETF custody are mixed in. No stable relation to the next 4 weeks; coincident description only, not 'whales buying → up'.",
     "依据": "4 周变化", "依据EN": "4-week change"},
    {"key": "l3_retail4w", "层": 3, "组": G_L3D[0], "组EN": G_L3D[1], "级别": "辅助", "等级": "描述读数",
     "名称": "< 1 枚地址持币（4 周变化）", "EN": "Addresses holding < 1 BTC (4-week change)", "series": raw("l3_retail4w_pct"), "fmt": "pcts", "freq": "d",
     "来源": "bitview.space（l3_daily.py）", "滞后": 3, "链上": True, "出处": "L3 研究 §4.6", "出处EN": "L3 study §4.6", "raw": "l3_retail", "rawfmt": "btc",
     "cuts": [(None, "同步描述", "Coincident description", "neutral", 0)],
     "说明": "余额不到 1 枚的地址（散户）合计持币的 4 周变化。2022 年后散户多在下跌时增持；对未来 4 周没有提前量。",
     "说明EN": "4-week change in coins held by addresses with under 1 BTC (retail). Since 2022 retail tends to add during declines; no lead on the next 4 weeks.",
     "依据": "4 周变化", "依据EN": "4-week change"},
    {"key": "ex_netflow", "层": 3, "组": G_L3E[0], "组EN": G_L3E[1], "级别": "辅助", "等级": "描述读数", "名称": "交易所 BTC 净流量（7 日合计）", "EN": "Exchange BTC net flow (7-day sum)",
     "series": s_netflow7, "fmt": "btcs", "freq": "d", "来源": "CoinMetrics（flash 口径）", "滞后": 3, "raw": "ex_netflow", "rawfmt": "btcs", "出处": "L3 研究 §4.6", "出处EN": "L3 study §4.6",
     "cuts": [(-10000, "大幅净流出", "Heavy net outflow", "neutral", 0), (-2000, "净流出", "Net outflow", "neutral", 0),
              (2000, "进出均衡", "Balanced", "neutral", 0), (10000, "净流入", "Net inflow", "neutral", 0),
              (None, "大幅净流入", "Heavy net inflow", "neutral", 0)],
     "说明": "流入 − 流出，负数 = 币在离开交易所。研究里交易所净流入和未来 4 周涨跌的相关在噪声线以内、方向在年代间翻转，所以只作同步描述，不读成「流出 → 要涨 / 流入 → 抛压」。flash 数据次日可能小幅修订。",
     "说明EN": "Inflow − outflow; negative = coins leaving exchanges. In the study its correlation with the next 4 weeks sits inside the noise band and flips sign across eras, so it is a coincident description, not 'outflow → up / inflow → selling'. Flash data may be revised slightly next day.",
     "依据": "7 日合计", "依据EN": "7-day sum"},
    {"key": "ex_balance", "层": 3, "组": G_L3E[0], "组EN": G_L3E[1], "级别": "辅助", "等级": "描述读数", "名称": "交易所 BTC 余额（30 日变化）", "EN": "Exchange BTC balance (30d change)",
     "series": s_exbal30, "fmt": "pcts", "freq": "d", "来源": "CoinMetrics", "滞后": 21, "raw": "ex_balance", "rawfmt": "btc", "出处": "L3 研究 §4.6", "出处EN": "L3 study §4.6",
     "cuts": [(-1, "下降", "Falling", "neutral", 0), (1, "持平", "Flat", "neutral", 0), (None, "上升", "Rising", "neutral", 0)],
     "说明": "交易所托管的 BTC 总量。比较稳定的是同步关系：涨了之后余额往往下降（币被提走）；对未来没有提前量。2024 年起受 ETF 托管迁移影响，口径不连续；免费档更新约有 2 周滞后。",
     "说明EN": "Total BTC held on exchanges. The stable relation is coincident: after rallies balances tend to fall (coins withdrawn); there is no lead. Since 2024 ETF custody migration breaks the series; ~2-week lag on the free tier.",
     "依据": "30 日变化", "依据EN": "30-day change"},
    {"key": "etf_hold", "层": 3, "组": G_L3E[0], "组EN": G_L3E[1], "级别": "辅助", "等级": "描述读数", "名称": "现货 ETF 持币（30 日变化）", "EN": "Spot ETF holdings (30d change)",
     "series": s_etf30, "fmt": "btcs", "freq": "d", "来源": "TFTC · The Commoner ETF Tracker（CC BY 4.0）", "滞后": 6, "raw": "etf_btc", "rawfmt": "btc", "链上": False,
     "cuts": [(None, "同步描述", "Coincident description", "neutral", 0)],
     "说明": "美国现货 BTC ETF 合计净资产 ÷ 当天 BTC 参考价，折成 BTC 枚数（2024-01 上市起）。ETF 里的币也在交易，只是不在链上交易所：以前只看交易所余额，现在要连 ETF 一起看。",
     "说明EN": "US spot BTC ETF total net assets ÷ that day's BTC reference price, in BTC (since the January 2024 launch). Coins in ETFs still trade, just not on on-chain exchanges — exchange balances alone now miss part of the picture.",
     "依据": "30 日变化", "依据EN": "30-day change"},
    {"key": "exetf_sum", "层": 3, "组": G_L3E[0], "组EN": G_L3E[1], "级别": "辅助", "等级": "描述读数", "名称": "交易所 + ETF 合计（30 日变化）", "EN": "Exchanges + ETFs combined (30d change)",
     "series": s_exetf30, "fmt": "btcs", "freq": "d", "来源": "CoinMetrics + TFTC", "滞后": 25, "raw": "exetf", "rawfmt": "btc", "链上": False,
     "cuts": [(None, "同步描述", "Coincident description", "neutral", 0)],
     "说明": "交易所余额 + 现货 ETF 持币。交易所流出、合计不变 = 流出的币大体去了 ETF；合计也在减少 = 有币离开了「交易所 + ETF」这两个托管池，多半转去链上自托管（地址 ≠ 实体）。交易所余额免费档约晚 2~3 周，合计跟着晚。",
     "说明EN": "Exchange balance + spot ETF holdings. Exchanges falling while the total holds = the coins mostly went into ETFs; the total falling too = coins left both custodial pools, most likely into on-chain self-custody (addresses are not entities). The free exchange balance lags 2–3 weeks, so the total does too.",
     "依据": "30 日变化", "依据EN": "30-day change"},
    # ================= 第四层：情绪衍生品
    {"key": "altseason", "自录": True, "层": 4, "组": G_L4R[0], "组EN": G_L4R[1], "级别": "观察", "名称": "山寨季指数（自建）", "EN": "Altseason index (own)", "series": raw("altseason"), "fmt": "pct1",
     "freq": "d", "来源": "CoinGecko（自算）", "滞后": 2,
     "cuts": [(25, "比特币季", "Bitcoin season", "neutral", 0), (50, "比特币偏强", "BTC leaning", "neutral", 0), (75, "山寨偏强", "Alts leaning", "warn", 0),
              (None, "山寨季", "Altseason", "warn", 0)],
     "说明": "市值前 50（剔除稳定币、包装币、质押衍生品）里 30 日涨幅跑赢 BTC 的占比。原版用 90 日，没有免费接口，这里是自建口径。",
     "说明EN": "Share of the top-50 coins (ex stablecoins, wrapped and staked derivatives) beating BTC over 30 days. Own construction.",
     "依据": "占比", "依据EN": "share"},
    {"key": "btc_dom", "自录": True, "层": 4, "组": G_L4R[0], "组EN": G_L4R[1], "级别": "观察", "名称": "BTC 市值占比", "EN": "BTC dominance", "series": raw("btc_dom"), "fmt": "pct1", "freq": "d",
     "来源": "CoinGecko", "滞后": 2, "cuts": [(None, "只看趋势", "Trend only", "neutral", 0)],
     "说明": "和山寨季指数交叉验证。", "说明EN": "Cross-check for the altseason index.", "依据": "水平", "依据EN": "level"},

    # ================= 待接入（框架里有、暂时没有免费稳定数据源：页面上明示原因，不拿近似值冒充）

    # ================= 已停用（旧链接给说明页，不让推特链接落到空页面）
    {"key": "fng", "状态": "retired", "层": 4, "名称": "恐慌贪婪指数", "EN": "Fear & Greed Index", "停用": "2026-10-22",
     "原因": "L4 换成检验过的版本：恐慌贪婪改为温度计里的一张描述卡（过去两年分位），不再单独计分；「恐慌是买点、贪婪是卖点」用我们的口径检验不成立",
     "原因EN": "L4 now uses the tested version: Fear & Greed is one descriptive thermometer card (two-year percentile), no longer scored; 'fear is a buy, greed is a sell' did not hold in our tests",
     "去处": "/macro/#layer-4", "去处名": "L4 情绪衍生品 → 温度计", "去处名EN": "L4 Sentiment → thermometer"},
    {"key": "hl_funding", "状态": "retired", "层": 4, "名称": "BTC 永续资金费率（Hyperliquid）", "EN": "BTC perp funding (Hyperliquid)", "停用": "2026-10-22",
     "原因": "单一交易所的当日费率不稳定；改用 Binance 永续（备用 BitMEX / OKX / Deribit）的 30 日均和 7 日均，其中「30 日均转负」是 L4 唯一通过检验的信号",
     "原因EN": "A single venue's daily rate is noisy; replaced by the 30-day and 7-day averages of the Binance perp (BitMEX / OKX / Deribit as backups) — '30-day average below zero' is the only L4 signal that passed testing",
     "去处": "/macro/#layer-4", "去处名": "L4 情绪衍生品 → 信号主卡", "去处名EN": "L4 Sentiment → signal card"},
    {"key": "hl_oi", "状态": "retired", "层": 4, "名称": "BTC 未平仓合约 7 日变化（Hyperliquid）", "EN": "BTC open interest 7d change (Hyperliquid)", "停用": "2026-10-22",
     "原因": "单一交易所口径；改用 12 个主流永续合约的全市场 OI（7 日变化与 OI ÷ 市值），只作描述：「OI 堆积会瀑布、出清就是底」检验不成立",
     "原因EN": "Single-venue; replaced by aggregated OI across 12 major perps (7-day change and OI ÷ market cap), descriptive only: 'OI build-ups cause cascades, flushes mark bottoms' did not hold",
     "去处": "/macro/#layer-4", "去处名": "L4 情绪衍生品 → 温度计", "去处名EN": "L4 Sentiment → thermometer"},
    {"key": "mvrv_z", "状态": "retired", "层": 2, "名称": "MVRV Z-Score", "EN": "MVRV Z-Score", "停用": "2026-10-08",
     "原因": "和 MVRV 同源，固定阈值在本轮失灵（本轮熊市 MVRV 最低只到 1.10，从没跌破 1）", "原因EN": "Same source as MVRV; fixed thresholds failed this cycle (MVRV bottomed at 1.10 and never broke 1)",
     "去处": "/macro/mvrv/", "去处名": "L2 周期定位 → MVRV", "去处名EN": "L2 Cycle → MVRV"},
    {"key": "realized_price", "状态": "retired", "层": 2, "名称": "已实现价格（Realized Price）", "EN": "Realized price", "停用": "2026-10-08",
     "原因": "已实现价格 = 全网平均成本，现在是 L2 关键价位之一，并画在「价格 + 成本线」图里", "原因EN": "Realized price = the network-wide average cost; it is now one of the L2 key levels and a line on the price + cost chart",
     "去处": "/macro/#l2-levels", "去处名": "L2 周期定位 → 关键价位", "去处名EN": "L2 Cycle → key levels"},
    {"key": "nupl", "状态": "retired", "层": 2, "名称": "NUPL", "EN": "NUPL", "停用": "2026-10-08",
     "原因": "NUPL = 1 − 1/MVRV，和 MVRV 同源，不再单列", "原因EN": "NUPL = 1 − 1/MVRV, the same source as MVRV; no longer shown separately",
     "去处": "/macro/mvrv/", "去处名": "L2 周期定位 → MVRV", "去处名EN": "L2 Cycle → MVRV"},
    {"key": "mayer", "状态": "retired", "层": 2, "名称": "Mayer Multiple", "EN": "Mayer Multiple", "停用": "2026-10-08",
     "原因": "价格 ÷ 200 日均线；200 日均线现在是 L2 底部确认「四条短期成本线」之一，并作为关键价位展示", "原因EN": "Price ÷ 200-day MA; the 200-day MA is now one of the four short-term lines in the L2 bottom confirmation and a key level",
     "去处": "/macro/#l2-levels", "去处名": "L2 周期定位 → 关键价位", "去处名EN": "L2 Cycle → key levels"},
    {"key": "puell", "状态": "retired", "层": 2, "名称": "Puell Multiple", "EN": "Puell Multiple", "停用": "2026-10-08",
     "原因": "单指标估值卡用的固定阈值在本轮集体失灵；L2 改为只用跨周期检验过的三类信号", "原因EN": "Fixed single-gauge thresholds failed together this cycle; L2 now uses only the three cross-cycle-tested signal groups",
     "去处": "/macro/#layer-2", "去处名": "L2 周期定位", "去处名EN": "L2 Cycle"},
    {"key": "pi_cycle", "状态": "retired", "层": 2, "名称": "Pi Cycle Top", "EN": "Pi Cycle Top", "停用": "2026-10-08",
     "原因": "Pi 周期顶指标本轮没有出现交叉；顶部风险改由「减半后 480~600 天」「MVRV ≥ 2 且价 / 200 周均 ≥ 2」两条判断", "原因EN": "Pi Cycle did not cross this cycle; top risk now comes from 'halving + 480–600 days' and 'MVRV ≥ 2 with price/200WMA ≥ 2'",
     "去处": "/macro/#l2-signals", "去处名": "L2 周期定位 → 14 条信号", "去处名EN": "L2 Cycle → 14 signals"},
]
for _n, _x in enumerate(REGISTRY):
    _x.setdefault("状态", "live")
    _x.setdefault("序", _n)
    _x.setdefault("组", G_PEND[0] if _x["状态"] == "pending" else LAYERS[_x["层"]]["名称"])
    _x.setdefault("组EN", G_PEND[1] if _x["状态"] == "pending" else LAYERS[_x["层"]]["EN"])
INDICATORS = [x for x in REGISTRY if x["状态"] in ("live", "recording")]     # 有数据、参与判定和画图的
PENDING = [x for x in REGISTRY if x["状态"] == "pending"]
RETIRED = [x for x in REGISTRY if x["状态"] == "retired"]
IND = {x["key"]: x for x in INDICATORS}
LAYER_RULE_DATES = {1: ("2026-10-02", "2026-10-04"), 2: ("2026-10-08",), 3: ("2026-10-11",), 4: ("2026-10-22",)}   # 各层规则变更日（复盘里注明「规则变更所致」）
RECORD_DAYS = 90       # 自录指标：满 90 天才给区间分位与正常波动范围（全站只用这一个门槛）

# 派生「原始水平」序列（详情页第二张图用）：key → 函数
RAW_DERIVED = {"exetf": s_exetf, "netliq": s_netliq, "stable_expay": s_stable_expay, "stable_bullets": s_stable_bullets}

# 研究里测过不成立 / 不可复现，网页和日志里一律不用（L1 规格 §2.2）
BANNED = [
    ("M2 及「全球流动性 / M2 领先 BTC 2-3 个月」", "M2 / 'global liquidity leads BTC by 2–3 months'",
     "周度 14 个领先关系样本外只过 1 个；M2 水平相关 0.94 是假相关，涨跌幅相关只有 0.08", "1 of 14 lead relations survives out-of-sample; the 0.94 level correlation is spurious (0.08 in returns)"),
    ("稳定币总量作为加密资金读数", "Total stablecoin supply as crypto dry powder",
     "ETF 时代支付机构稳定币和 BTC 13 周相关 −0.43、Tron≈0；总量 +4.0% 时交易子弹 −4.2%", "Payment stablecoins −0.43 vs BTC, Tron ≈0; total +4.0% while trading bullets −4.2%"),
    ("实际利率作为 L1 第一指标", "Real yield as the first L1 gauge", "周度相关 −0.09 不显著；改为状态变量", "Weekly correlation −0.09, insignificant; now a state variable"),
    ("黄金走势 /「黄金新高利好 BTC」", "Gold / 'gold highs are bullish BTC'", "2022 年后不显著；溢出说法两种口径方向相反", "Insignificant since 2022; two spill-over definitions point opposite ways"),
    ("单次 FOMC 加息 / 降息定方向", "Single FOMC decisions as direction", "7 次事件方向对不上；只调波动预算", "Direction mismatched in 7 events; volatility budget only"),
    ("BTC 顶部对应实际利率低点", "BTC tops align with real-yield lows", "中位相距 96 天 vs 随机 110 天，p=0.40", "Median gap 96 days vs 110 random, p=0.40"),
    ("原油作乐观度指标", "Oil as an optimism gauge", "2023 年后与乐观共同因子相关 0.04", "0.04 correlation with the optimism factor since 2023"),
    ("「ETF 大幅流出 = 抄底 / 反向信号」", "'Big ETF outflows = buy signal'", "极端流出周之后 4 周平均 −3.5%，低于基准 +1.9%，没有反弹", "Four weeks after extreme outflows: −3.5% vs +1.9% baseline"),
    ("「Deribit 升水与 CME 同一口径」", "'Deribit basis = CME basis'", "同概念不同市场，绝对水平常差几个百分点", "Same concept, different markets; levels differ by points"),
    ("用 2018 年以前数据定任何阈值", "Pre-2018 data for any threshold", "2010-2017 宏观解释力低于噪声地板", "2010–2017 macro explanatory power below the noise floor"),
]

# 规则变更留痕（更正记录页原样展示；已写入的历史日志不改）
RULE_CHANGES = [
    {"日期": "2026-11-15", "锚": "2026-11-15-expr", "原因": "网站只给数据和过程记录：一句话里的「风险预算照常 / 打七折 / 不追高 / 不开新空」是研究框架里作者自用的交易规则，放在结论句里读起来像给读者的指令。按 docs/表达规范.md，结论只说现在是什么状态、过去类似情况怎么样（带分母）。判定规则（方向、L1 档位、L4 信号）一条没改。", "原因EN": "The site gives data and process only. Phrases like 'risk budget at 70%', 'no chasing' or 'no new shorts' are the author's own trading rules from the research framework and read like instructions in the summary line. Per the expression guideline, the line now states the current condition and what happened in similar cases (with counts). No verdict rule (direction, L1 regime, L4 signal) changed.", "范围": "综合研判", "EN范围": "Overall read",
     "内容": "综合研判一句话去掉动作段，L1 分段去掉风险预算句，L4 信号改成「资金费率转负，空头拥挤」并写出历史次数（31 次、之后 30 天上涨 74%）；同日把 L2 防顶说明、L3 压力区与大波动预警、L4 页签、流动性闸门组名、口径页和龙头选币闸门说明里的动作措辞一并改成状态描述，研究框架原文标「作者自用规则」。2026-11-15 及以前的日志保持原样。",
     "EN": "The overall line drops the action clause; L1 paragraphs drop the risk-budget sentence; the L4 signal now reads 'funding has turned negative — shorts are crowded' with its track record (31 episodes, higher 30 days later 74% of the time). The same day, action wording in the L2 top-risk note, L3 pressure-zone and large-move notes, the L4 tab, the liquidity-gate group, the methodology page and the core-picks gate notes was rewritten as condition descriptions; verbatim framework rules are labelled as the author's own. Logs up to 2026-11-15 stay unchanged."},
    {"日期": "2026-10-02", "原因": "用 16 年数据逐条检验后发现，“印了多少钱”几乎不领先 BTC：14 个领先关系做样本外检验只过 1 个，M2 与 BTC 的涨跌幅相关只有 0.08。真正左右周到月节奏的，是市场的乐观度和信用的松紧。所以 L1 改以乐观度为第一指标，用实际利率和信用条件定档，流动性只保留“打折”这一项权力。", "原因EN": "Testing 16 years of data rule by rule showed that 'how much money was printed' barely leads BTC: only 1 of 14 lead relations survived out-of-sample, and M2's return correlation with BTC is just 0.08. What drives the weeks-to-months pace is market optimism and credit conditions. So L1 now puts optimism first, sets the regime with real yields and credit, and keeps liquidity only as a discount.", "范围": "L1 宏观流动性", "EN范围": "L1 Macro Liquidity",
     "内容": "按《L1 宏观层数据维度规格》重做：新增纳指 13 周、VIX、乐观度综合 z、BAA / NFCI / 高收益利差 13 周、实际利率四态与情境格、"
             "净流动性 13 周闸门、稳定币「剔除支付机构」「交易子弹」「生息/合成」、ETF 4 周、CME 升水、BTC−纳指 52 周相关、美股代币化快照；"
             "删除「USDT+USDC 总市值」「RRP」「美联储资产负债表单列」；2Y/10Y 利差降为观察项；实际利率从核心指标降为状态变量；"
             "Deribit 升水改为前后两张合约插值成固定 90 天，并去掉「与 CME 同一口径」的说法；L1 判定从「扩张 / 中性 / 收缩」打分改为「顺风 / 中性 / 中性偏谨慎 / 逆风」。"
             "2026-10-02 及以前的日志按旧规则写成，保持原样。",
     "EN": "Rebuilt per the L1 dimension spec: added Nasdaq 13w, VIX, optimism z, BAA/NFCI/HY 13w, real-yield states and scenario grid, "
           "net-liquidity gate, ex-payment / trading-bullet / yield stablecoin lines, ETF 4w, CME basis, BTC–Nasdaq 52w correlation and tokenized-stock monitor; "
           "removed USDT+USDC total, RRP and standalone Fed balance sheet; 2Y/10Y demoted to watch-only; real yield demoted to a state variable; "
           "Deribit basis now interpolated to a constant 90 days. L1 verdict changed from a score (expanding/neutral/contracting) to tailwind / neutral / cautious / headwind. "
           "Logs up to 2026-10-02 were written under the old rules and stay unchanged."},
]

RULE_CHANGES.append(
    {"日期": "2026-11-30", "锚": "alt-fixed-50", "范围": "涨跌腿 · 山寨整体", "EN范围": "Legs · altcoins", "原因EN": "The old basket admitted coins in the top 50 and dropped them only below 75, so membership floated between 50 and 75 (57 on Nov 29) and readers could not tell how many coins were compared.", "原因": "原篮子是「成交额前 50 进、掉出前 75 才出」，每天成员数在 50～75 之间浮动（如 11-29 是 57 个），读者不知道到底比的是多少个币。",
     "内容": "山寨整体改成每天固定 50 个：每月 1 日按 30 日成交额中位取前 50，月中停牌 / 崩盘剔除后由下一名补上，缺 K 线的日子沿用上一收盘；仍是等权、链式。全部历史按新规则重算，15% 换腿线校准后不变（完整腿 132 条，原 128 条）。另起市值加权（单币封顶 10%）指数并行记录，只展示不进判定。",
     "EN": "The altcoin basket is now always 50 coins (top 50 by 30-day median volume each month; delisted or collapsed coins are replaced by the next one; missing candles carry the last close); still equal-weight and chain-linked. History recomputed; the 15% threshold is unchanged after calibration (132 completed legs vs 128). A cap-weighted index (each coin ≤ 10%) is recorded alongside for display only."})

RULE_CHANGES.append(
    {"日期": "2026-11-30", "锚": "2026-11-30-expr", "范围": "综合研判", "EN范围": "Overall read", "原因EN": "The old line stitched four short clauses together, had no hierarchy, and 'leaning up' read like a forecast.", "原因": "原一句话是四层短句拼接（「周期底部已确认，方向偏多；宏观中性。短期情绪偏冷。」），读不出主次，「方向偏多」读起来像预测。",
     "内容": "综合研判一句话改成「大周期定调 + 连接词（但 / 且 / 不过）+ 有信号的补充」的连贯句；去掉「方向偏多 / 向上 / 向下」；L4 统一叫「温度」；L1「·警戒」不进一句话和层标签。判定规则不变，已冻结的日志不改。",
     "EN": "The overall line is now one connected sentence (big-cycle phase + but / and / though + whichever readings have something to say); forecast-like words removed; L4 is called 'temperature'; the L1 alert flag stays in the L1 details. Verdict rules unchanged; frozen logs untouched."})

RULE_CHANGES.append(
    {"日期": "2026-10-04", "原因": "稳定币总量里混着三类不是来交易的钱：支付与机构稳定币（和 BTC 的 13 周相关是 −0.43）、用 USDT/USDC 抵押再铸造的生息合成币（会重复计算），以及和 BTC 几乎不相关的 Tron 链稳定币。剔除之后，剩下的才像交易资金。ETF 已经成为边际买盘的主通道（ETF 时代同周相关 0.67），所以和稳定币放在一起。这组数据只确认、不预测，是 L1 的一部分而不是独立一层，名字随之改为 L1-B。", "原因EN": "Total stablecoin supply mixes in three kinds of money that is not there to trade: payment and institutional coins (−0.43 with BTC over 13 weeks), yield/synthetic coins minted against USDT/USDC (double-counted), and Tron stablecoins that barely track BTC. What is left after removing them looks like trading money. ETFs have become the main pipe for marginal buying (0.67 same-week correlation in the ETF era), so they sit with stablecoins. This group confirms but does not predict, so it is part of L1 rather than a layer of its own — hence 'L1-B'.", "范围": "L1-B 加密资金通道", "EN范围": "L1-B crypto funding channels",
     "内容": "「L1.5」更名为「L1-B 加密资金通道（只确认、不预测）」。稳定币主线改为去重口径：总供给 − 支付/机构类 − 生息/合成类（原为只剔除支付机构）；"
             "交易子弹旁并列「含 Tron」口径；Tron 链和支付机构稳定币单列观察、不计入；卡片补 52 周变化。新增现货 ETF 13 周净流入和"
             "「资金轮动矩阵」（ETF 13 周 × 交易子弹 13 周）；ETF 标签统一为「趋势确认（滞后）」。L1 每日一行的 L1-B 段改为 主线(去重) / 交易子弹 / ETF 13 周 / 轮动格。",
     "EN": "'L1.5' renamed to 'L1-B crypto funding channels (confirm, don't predict)'. The stablecoin main line is now de-duplicated: total − payment − yield/synthetic "
           "(previously payment only); an incl.-Tron lens sits beside trading bullets; Tron and payment coins are watched separately; 52-week changes added. "
           "New: spot ETF 13-week flow and the rotation matrix (ETF 13w × trading bullets 13w); ETF labels unified as 'trend confirmation (lagging)'."})

RULE_CHANGES.append(
    {"日期": "2026-10-08", "原因": "单指标估值卡用的固定阈值在本轮集体失灵：MVRV 整轮熊市最低只到 1.10，从没跌破 1；Pi 周期顶指标没有出现交叉；估值峰值比价格顶早了 9~10 个月。L2 因此改为状态机，只用跨周期检验过的三类信号（底部区、底部确认、顶部风险时间窗）判断所处阶段。历史回放里，各阶段之后一年的表现区分清楚：“熊末→牛初”中位 +152%，“熊市”中位 −36%。", "原因EN": "The fixed thresholds of the single-gauge valuation cards all failed this cycle: MVRV bottomed at 1.10 and never broke 1; Pi Cycle never crossed; valuation peaked 9–10 months before price. L2 is now a state machine that uses only the three cross-cycle-tested signal groups (bottom zone, bottom confirmation, top-risk window). In the historical replay the phases separate cleanly: 'late bear → early bull' median +152% over the next year, 'bear' −36%.", "范围": "L2 周期定位", "EN范围": "L2 Cycle Position",
     "内容": "L2 改为规则化状态机（《BTC周期层L2研究》§7）：Coin Metrics + bitview.space 取价格、已实现市值、分龄成本、持有者与盈亏，"
             "每天判定六个状态之一（牛市 / 牛市·顶部风险区 / 牛市回撤·待确认 / 熊市 / 熊底区 / 熊末→牛初），附 14 条信号（底部区 / 底部确认 / 顶部风险）和 13 条关键价位。"
             "删除原 L2 单指标卡：MVRV、MVRV Z-Score、Realized Price、NUPL、Mayer、Puell、Pi Cycle Top，以及 Pi Cycle 预警；"
             "L2 层结论从「MVRV Z 所在区间」改为状态机状态。2026-10-07 及以前的日志按旧规则写成，保持原样。",
     "EN": "L2 is now a rule-based state machine (L2 cycle study §7): Coin Metrics + bitview.space supply price, realized cap, age-band cost bases, holder and P/L data; "
           "each day it assigns one of six states (bull / bull top-risk / bull pullback / bear / bear bottom zone / late bear → early bull) with 14 signals and 13 key price levels. "
           "Removed the old single-gauge L2 cards (MVRV, MVRV Z, realized price, NUPL, Mayer, Puell, Pi Cycle) and the Pi Cycle alert; "
           "the L2 verdict is now the state, not the MVRV Z zone. Logs up to 2026-10-07 stay unchanged."})

RULE_CHANGES.append(
    {"日期": "2026-10-08", "锚": "2026-10-08-comp", "范围": "综合研判", "EN范围": "Overall read",
     "内容": "综合研判从「L1 × L4 组合」改为 L1~L4 四层合成：一句话 = 方向（L2 周期状态）+ 节奏（L1 档位与风险预算动作）+ 筹码背离提示（L3）+ 短期温度（L4）；四段说明固定顺序。短句、动作、逆风触发原因写在 config/composite.json。上线当天起新生成的日志用新规则，旧日志保持原样。",
     "EN": "The overall read moved from an L1 × L4 combination to a four-layer synthesis: one line = direction (L2 state) + pace (L1 regime and risk-budget action) + a flow divergence note (L3) + short-term temperature (L4), followed by four fixed paragraphs. Phrases, actions and headwind triggers live in config/composite.json. Logs from this day on use the new rule; older logs stay unchanged.",
     "原因": "综合研判此前只由宏观（L1）和情绪（L4）组合而成，周期位置和筹码流向没有进入总结论。按框架本来的分工——周期定方向、宏观管节奏、筹码和情绪负责确认与提醒——改为四层合成。",
     "原因EN": "The overall read used to combine only macro (L1) and sentiment (L4); cycle position and coin flows never entered it. Following the framework's own division of labour — the cycle sets direction, macro sets pace, flows and sentiment confirm and caution — it now combines all four layers."})
RULE_CHANGES.append(
    {"日期": "2026-10-08", "锚": "2026-10-08-stats", "范围": "统计窗口（正常波动范围、分位、区间占比）", "EN范围": "Statistics window (normal range, percentiles, zone shares)",
     "内容": "链上周期类指标（L2 估值与持有者、L3 交易所）统计起点改为 2012-01-01（或有效起点）；百分比变化类指标（L1-B 稳定币系列、交易所余额 30 日变化等）从统计起点往后若仍有 |变化率| > 100% 的点，推迟到此后再也没有的第一天。图上照样展示更早的数据，铺灰底并注明原因。各指标新旧起点见下表。指标公式、阈值、区间规则不变。",
     "EN": "On-chain cycle gauges (L2 valuation & holders, L3 exchanges) now start their statistics on 2012-01-01 (or their first valid day); percentage-change gauges (L1-B stablecoin lines, 30-day exchange balance change, etc.) are pushed further to the first day after which no |change| > 100% occurs. Earlier data stays on the charts with a grey background and a note. Old and new start dates per gauge are in the table below. Formulas, thresholds and zone rules are unchanged.",
     "原因": "早期基数极小时变化率会爆炸，把历史极值、分位和区间占比全部拉歪：交易所余额 30 日变化的历史极值显示过 +2,569,800%，稳定币主线 13 周的 p90 显示过 +128%，读者看到会以为数据有问题。",
     "原因EN": "With a tiny early base, percentage changes explode and distort the extremes, percentiles and zone shares: the 30-day exchange balance change once showed a historical extreme of +2,569,800% and the stablecoin main line a p90 of +128% — readers would assume the data was broken."})

RULE_CHANGES.append(
    {"日期": "2026-10-11", "锚": "2026-10-11-l3", "范围": "L3 筹码结构", "EN范围": "L3 Supply Structure",
     "内容": "按《BTC筹码层L3研究》和《L3网页数据维度规格》重做：L3 层结论从「交易所 7 日净流量」改为「价格相对短期持有者成本 +1σ 压力区的位置 + 大波动预警」。"
             "新增短期持有者成本 +1σ（上方压力区）、短期持有者成本（参考支撑）、筹码集中度、30 天波动四张主卡，筹码分布图（URPD），短期持有者状态与大户 / 散户持币描述；"
             "交易所净流量和余额保留，但改为「只作描述」（不再计分、不再标顺风 / 逆风）。撤掉 URPD、STH-MVRV、SOPR、矿工储备的待接入卡（前三项已接入，矿工储备按研究不展示）。"
             "数据由 l3/l3_daily.py 每天 UTC 02:47 生成。2026-10-11 及以前的日志按旧规则写成，保持原样。",
     "EN": "Rebuilt per the L3 supply study and the L3 web spec: the L3 verdict moved from '7-day exchange net flow' to 'price position relative to the STH cost +1σ pressure zone + a large-move warning'. "
           "Added four main gauges (STH cost +1σ pressure zone, STH cost reference support, supply concentration, 30-day volatility), a URPD supply map, and descriptive short-term-holder and whale/retail lines; "
           "exchange net flow and balance stay but are now descriptive only (no score, no tailwind/headwind colour). Removed the pending URPD, STH-MVRV, SOPR and miner-reserve cards (the first three are now live; miner reserves are not shown per the study). "
           "Data comes from l3/l3_daily.py daily at 02:47 UTC. Logs up to 2026-10-11 stay unchanged.",
     "原因": "把市面上常用的筹码和成本线规则拿 16 年数据测了一遍，对照组是「形状一样、只是位置不对的假线」：大多数线不比假线强，交易所流量、大户 / 散户持币对未来 4 周也没有提前量。"
             "通过检验的只有三条：短期持有者成本 +1σ 作压力区（碰到后 30 天不被突破 63%，假线 42%；2018 年后 72% 对 44%）、短期持有者成本作参考支撑（近年接近随机）、低波动 + 筹码集中预警大波动（只说幅度不说方向）。",
     "原因EN": "Common supply and cost-line rules were tested on 16 years of data against same-shaped placebo lines at the wrong level: most lines did no better than placebos, and exchange flows and whale/retail holdings have no lead on the next 4 weeks. "
               "Only three rules passed: STH cost +1σ as a pressure zone (not broken within 30 days 63% vs 42% for placebos; 72% vs 44% since 2018), STH cost as reference support (near random lately), and low volatility + concentrated supply as a large-move warning (magnitude only, not direction)."})
RULE_CHANGES.append(
    {"日期": "2026-10-11", "锚": "2026-10-11-comp", "范围": "综合研判", "EN范围": "Overall read",
     "内容": "综合研判的 L3 段从「交易所流向和周期方向一致 / 背离」改为写价格相对 +1σ 压力区的位置和大波动预警；一句话里的「筹码背离」提示改为「价格在筹码压力区」「大波动预警亮」提示。短句在 config/composite.json。",
     "EN": "The L3 paragraph of the overall read now describes price relative to the +1σ pressure zone and the large-move warning, instead of whether exchange flows agree with the cycle; the one-liner's 'flow divergence' note became 'price in the supply pressure zone' / 'large-move warning on'. Phrases live in config/composite.json.",
     "原因": "研究发现交易所流向只和价格同步、没有提前量，拿它判断「和周期方向一致还是背离」没有依据；L3 能用的是压力区和大波动预警。",
     "原因EN": "The study found exchange flows only move with price and have no lead, so judging whether they 'agree with the cycle' has no basis; what L3 can offer is the pressure zone and the large-move warning."})

RULE_CHANGES.append(
    {"日期": "2026-10-22", "锚": "2026-10-22-l4", "范围": "L4 情绪衍生品", "EN范围": "L4 Sentiment & Derivatives",
     "内容": "按《BTC情绪衍生品层L4研究》和《L4网页数据维度规格》重做：L4 层结论改读 l4/l4_daily.py 的结论档（信号 / 过热 / 偏热 / 中性 / 偏冷）。"
             "唯一会改动作的规则是「资金费率 30 日均转负」（空头拥挤，已验证·方向）：亮时不开新空，L2 不在熊市时允许在 L1 预算内分批加。"
             "其余 8 个读数（费率 30 / 7 日均、季度合约升水、CME 升水、全市场 OI 7 日变化、OI ÷ 市值、恐慌贪婪、DVOL）只作温度描述，按过去 730 天分位分档；6 个观察项是假设、不改动作。"
             "撤掉旧温度计（Hyperliquid 资金费率、Hyperliquid 未平仓 7 日变化、恐慌贪婪三项打分）；山寨季指数与 BTC 市值占比降为观察项、不进判定。2026-10-22 及以前的日志按旧规则写成，保持原样。",
     "EN": "Rebuilt per the L4 study and web spec: the L4 verdict now reads l4/l4_daily.py's level (signal / hot / warm / normal / cool). "
           "The only action-changing rule is '30-day average funding below zero' (crowded shorts, validated · direction): no new shorts, and when L2 is not in a bear market, scaling in within the L1 budget is allowed. "
           "The other eight readings (funding 30/7-day, quarterly basis, CME premium, aggregated OI 7-day change, OI ÷ market cap, Fear & Greed, DVOL) are temperature descriptions banded by their 730-day percentile; six watch items are hypotheses and change nothing. "
           "Retired the old thermometer (Hyperliquid funding, Hyperliquid OI 7-day change and a Fear & Greed score); the altseason index and BTC dominance became watch items outside the verdict. Logs up to 2026-10-22 stay unchanged.",
     "原因": "旧温度计（未平仓 7 日变化 > 资金费率 > 恐慌贪婪）没有经过检验。研究用 2018 年以来的数据逐条测了常见说法：费率高要回调、恐慌是买点 / 贪婪是卖点、OI 堆积会瀑布、低隐含波动是大行情前夜，都不成立；"
             "只有资金费率 30 日均转负通过：31 次独立事件，之后 30 天上涨 74%（同年代同周期状态对照 58%），回撤更浅，三个年代方向一致。",
     "原因EN": "The old thermometer (OI 7-day change > funding > Fear & Greed) was never tested. The study tested the common claims on data since 2018 — high funding means a pullback, fear is a buy and greed a sell, OI build-ups cause cascades, low implied vol precedes big moves — and none held. "
               "Only 30-day average funding below zero passed: 31 independent events, up 74% of the time over the next 30 days (58% for the same era and cycle state), with shallower drawdowns and the same direction in all three eras."})

# ---------------------------------------------------------------- L2 周期状态机（规则与计算全在 l2/l2_signals.py，这里只做展示用的译名与配色）
L2_STATES = {   # code: (中文名, 英文名, 英文一句话, 层结论 tone, 配色变量)
    "BULL": ("牛市", "Bull market", "Uptrend after a new all-time high.", "up", "l2-bull"),
    "BULL_RISK": ("牛市·顶部风险区", "Bull · top-risk zone", "In the historical top window or overvaluation zone; the following year has been clearly weaker.", "warn", "l2-risk"),
    "BULL_PULLBACK": ("牛市回撤·待确认", "Bull pullback · unconfirmed", "More than 20% off the high, bear conditions not yet met.", "warn", "l2-pb"),
    "BEAR": ("熊市", "Bear market", "More than 35% off the high, and the high is over 90 days old.", "dn", "l2-bear"),
    "BEAR_ZONE": ("熊底区", "Bear bottom zone", "At least two bottom-zone signals inside a bear market.", "up", "l2-zone"),
    "RECOVERY": ("熊末→牛初（底部已确认）", "Late bear → early bull (bottom confirmed)", "Bottom confirmation met; lasts until the previous high is reclaimed.", "up", "l2-rec"),
}
L2_ORDER = ["BULL", "BULL_RISK", "BULL_PULLBACK", "BEAR", "BEAR_ZONE", "RECOVERY"]
L2_CAT = {"底部区": "Bottom zone", "底部确认": "Bottom confirmation", "顶部风险": "Top risk"}
L2_EVID = {"已验证·方向": "Validated · direction", "已证伪（固定阈值，本轮未触发）": "Falsified (fixed threshold; not hit this cycle)", "假设": "Hypothesis",
           "已验证（价格下限）": "Validated (price floor)", "已验证·方向（4 次对 3 次）": "Validated · direction (3 of 4)",
           "已验证·方向（本轮未触发）": "Validated · direction (not hit this cycle)", "已验证·方向（2018 年后）": "Validated · direction (post-2018)"}
L2_NOTE_EN = {
    "Z_盈利供应<50%": "More than half of all coins are under water; seen at every past bear bottom.",
    "Z_利润365<亏损365": "Over the past year sellers realized more losses than profits — capitulation selling.",
    "Z_MVRV<1": "Price below the network-wide average cost.",
    "Z_价<200周均": "Historically the following year was almost always up.",
    "Z_LTH占比>75%": "Coins concentrate in long-term hands; seen around 3 of 4 bear bottoms.",
    "Z_价≤1.3×CVDD": "Price is near a floor it has never closed below in history.",
    "C_底后+40%且过90天": "The only false signal in history was in 2014.",
    "C_四大名右7天": "Right-side bottom confirmation; counts only if an age-band bottom signal has appeared this cycle.",
    "C_6-12M死叉12-18M(本轮)": "Appeared −1 to +31 days around every true bottom.",
    "C_三叉第三叉(本轮)": "Third cross of the triple-cross bottom; within 85 days of the true bottom.",
    "C_绿黑比≥1(本轮)": "Only appears when the bear market runs deep enough.",
    "C_STH成本<LTH成本(本轮)": "Like the green/black ratio, it needs a deep enough bear market to show up.",
    "T_减半后480~600天": "The last three cycles topped 525–546 days after the halving.",
    "T_MVRV≥2且价/200周均≥2": "Since 2018 the median return over the following year has been negative.",
}
L2_DISCLAIMER = ("规则化状态机，每天按最新链上数据自动判定，不含人工判断。周期样本只有 4 轮，所有结论最高只到“已验证·方向”，不构成投资建议。方法和每条信号的历史检验见研究文档。",
                 "A rule-based state machine, judged automatically every day from the latest on-chain data with no human input. There are only four cycles in the sample, "
                 "so no conclusion goes beyond 'validated · direction'. Not investment advice. Method and the historical test of each signal are in the research document.")


def l2_name(l2, en=False):
    code = ((l2 or {}).get("state") or {}).get("code")
    return (L2_STATES[code][1] if en else ((l2.get("state") or {}).get("name_zh") or L2_STATES[code][0])) if code in L2_STATES else "—"


def l2_summary_en(l2):
    """英文站用：按 json 字段拼英文摘要（只翻译排版，不做任何计算）。"""
    st, cy, c = l2["state"], l2.get("cycle") or {}, l2.get("counts") or {}
    sig = l2.get("signals") or []
    m = lambda v: f"{v:,.0f}" if v is not None else "—"
    lines = [f"L2 cycle state: {l2_name(l2, True)} (since {st['since']}, day {st['days']})",
             f"Price {m(l2.get('price'))}, {cy.get('drawdown_pct')}% from the all-time high, +{cy.get('rebound_pct')}% from the cycle-low close "
             f"(low {cy.get('days_since_low')} days ago), {cy.get('days_since_halving')} days since the last halving."]
    on = lambda cat: [x["name_en"] for x in sig if x["category"] == cat and x["on"]]
    if st["code"] in ("BEAR", "BEAR_ZONE", "RECOVERY"):
        lines.append(f"Bottom-zone signals {c.get('bottom_zone', len(on('底部区')))}/6: {', '.join(on('底部区')) or 'none'}. "
                     f"Bottom confirmation: {', '.join(on('底部确认')) or 'none'}.")
    else:
        lines.append(f"Top-risk signals: {', '.join(on('顶部风险')) or 'none'}.")
    lines.append("Levels above: " + ("; ".join(f"{x['name_en']} {m(x['value'])} (+{x['pct_from_price']}%)" for x in l2.get("levels_above") or []) or "none"))
    lines.append("Levels below: " + ("; ".join(f"{x['name_en']} {m(x['value'])} ({x['pct_from_price']}%)" for x in l2.get("levels_below") or []) or "none"))
    if st.get("previous"):
        prev = next((v[1] for v in L2_STATES.values() if v[0] == st["previous"]), st["previous"])
        lines.append(f"State changed today: {prev} → {l2_name(l2, True)}.")
    flips = [("on: " if x["on"] else "off: ") + x["name_en"] for x in sig if x.get("changed_today")]
    if flips:
        lines.append("Signal changes today: " + "; ".join(flips) + ".")
    lines.append("Next: " + (st.get("next_en") or ""))
    return "\n".join(lines)


def l2_verdict(l2):
    if not l2 or (l2.get("state") or {}).get("code") not in L2_STATES:
        return {"层": 2, "结论": "数据不足", "结论EN": "Insufficient data", "短": "数据不足", "短EN": "No data",
                "tone": "neutral", "分": None, "依据": [], "依据EN": []}
    st = l2["state"]
    zh, en = l2_name(l2), l2_name(l2, True)
    c = l2.get("counts") or {}
    basis = [f"自 {st['since']} 起第 {st['days']} 天", f"底部区信号 {c.get('bottom_zone', 0)}/6",
             f"分龄底部确认 {c.get('bottom_confirm_agebands', 0)}/4", f"数据截至 {l2.get('data_date')}"]
    basis_en = [f"day {st['days']} since {st['since']}", f"bottom-zone signals {c.get('bottom_zone', 0)}/6",
                f"age-band confirmations {c.get('bottom_confirm_agebands', 0)}/4", f"data as of {l2.get('data_date')}"]
    if (l2.get("data_status") or {}).get("stale"):
        basis.append("数据延迟")
        basis_en.append("stale data")
    return {"层": 2, "结论": f"周期状态：{zh}", "结论EN": f"Cycle state: {en}", "短": zh, "短EN": en,
            "tone": L2_STATES[st["code"]][3], "分": None, "依据": basis, "依据EN": basis_en, "状态": st["code"]}


def l2_snapshot(l2):
    """写进日志的 L2 快照（写入即冻结）。"""
    if not l2:
        return None
    st = l2.get("state") or {}
    return {"状态": st.get("code"), "名称": l2_name(l2), "名称EN": l2_name(l2, True), "起": st.get("since"), "天数": st.get("days"),
            "数据日期": l2.get("data_date"), "价格": l2.get("price"), "计数": l2.get("counts"), "摘要": l2.get("summary_zh"),
            "摘要EN": l2_summary_en(l2), "亮起": [x["key"] for x in l2.get("signals") or [] if x.get("on")],
            "数据延迟": bool((l2.get("data_status") or {}).get("stale"))}


# 情境表（L1 规格 §3；2022 年以来 BTC 同期 13 周收益中位数 / 收涨占比，只描述当下，不预测未来 13 周）
SCENARIO_NDX = {("急升", "强"): (27.1, 79), ("急升", "弱"): (-17.8, 13), ("平台", "强"): (13.5, 72), ("平台", "弱"): (-12.0, 33)}
SCENARIO_CREDIT = {("急升", "收窄"): (-3.2, 44), ("急升", "走阔"): (-27.0, 15), ("未急升", "收窄"): (12.5, 67), ("未急升", "走阔"): (-7.6, 39)}


# ---------------------------------------------------------------- 读数
def series_of(S, ind):
    return ind["series"](S) or {}


def reading(S, key, as_of, lag=3, raw=False):
    """判定序列里 ≤ as_of 的最新一个值，外加 1/7/30 日变化与迷你走势。key 可以是指标 key 或原始序列 key；raw=True 强制读原始序列。"""
    s = series_of(S, IND[key]) if key in IND and not raw else (S.get(key) or {})
    ds = sorted(d for d in s if d <= as_of and s[d] is not None)
    if not ds:
        return None
    d = ds[-1]
    v = s[d]

    def back(n):
        t = shift(d, -n)
        i = bisect.bisect_right(ds, t) - 1
        return s[ds[i]] if i >= 0 and days_between(ds[i], t) <= max(4, n // 3) else None

    r = {"key": key, "值": v, "截至": d, "滞后天数": days_between(d, as_of), "过期": days_between(d, as_of) > lag}
    for n in (1, 7, 20, 30):
        b = back(n)
        r[f"前{n}"] = b
        r[f"变{n}"] = (v - b) if b is not None else None
        r[f"涨{n}"] = ((v / b - 1) * 100) if b not in (None, 0) else None
    weekly_ = key in IND and not raw and IND[key].get("freq") == "w"
    span = 365                                          # 迷你走势线统一近 1 年（周度约 52 个点）
    r["走势"] = [s[x] for x in ds if days_between(x, d) <= span]
    r["走势日期"] = [x for x in ds if days_between(x, d) <= span]
    return r


def sum_window(S, key, end, n):
    s = S.get(key) or {}
    vals = [s[d] for d in s if shift(end, -n) < d <= end]
    return sum(vals) if vals else None


def judge(S, ind, as_of):
    r = reading(S, ind["key"], as_of, ind.get("滞后", 3))
    if not r:
        return None
    v = r["值"]
    fmt = FMT[ind["fmt"]]
    if ind.get("classify"):
        res = ind["classify"](v, {"S": S, "as_of": as_of, "d": r["截至"], "series": series_of(S, ind)})
        if res is None:
            return None
        if len(res) == 6:
            zh, en, tone, score, basis, basis_en = res
        else:
            zh, en, tone, score = res
            basis, basis_en = f"{ind['依据']} {fmt(v)}", f"{ind['依据EN']} {fmt(v)}"
    else:
        zh, en, tone, score = band(v, ind["cuts"])
        basis, basis_en = f"{ind['依据']} {fmt(v)}", f"{ind['依据EN']} {fmt(v)}"
    disp = fmt(v)
    # 有「原始水平」的指标在依据里带上水平，读者能对上新闻里的数
    if ind.get("raw") and ind["key"] != "real13":
        rs = RAW_DERIVED[ind["raw"]](S) if ind["raw"] in RAW_DERIVED else (S.get(ind["raw"]) or {})
        ks = [k for k in rs if k <= r["截至"]]
        if ks:
            lv = FMT[ind.get("rawfmt", "x")](rs[max(ks)])
            if ind["key"] in ("ex_netflow", "etf28", "etf13"):          # 原始序列是逐日流量，不是「水平」
                basis += f"，当日 {lv}"
                basis_en += f", latest day {lv}"
            else:
                basis += f"（水平 {lv}）"
                basis_en += f" (level {lv})"
    if ind.get("w52"):
        w = ind["w52"](S)
        ks = [k for k in w if k <= r["截至"]]
        if ks:
            basis += f"，52 周 {w[max(ks)]:+.1f}%"
            basis_en += f", 52w {w[max(ks)]:+.1f}%"
    if ind["key"] == "real13":
        disp = basis.split("，")[0].replace("水平 ", "")
    return {"key": ind["key"], "名称": ind["名称"], "名称EN": ind["EN"], "层": ind["层"], "级别": ind["级别"],
            "等级": ind.get("等级"), "组": ind.get("组"), "值": v, "显示": disp, "截至": r["截至"], "过期": r["过期"],
            "区间": zh, "区间EN": en, "tone": tone, "分": score, "依据": basis, "依据EN": basis_en,
            "走势": r["走势"], "走势日期": r["走势日期"], "涨1": r["涨1"], "变1": r["变1"], "涨7": r["涨7"], "涨30": r["涨30"]}


# ---------------------------------------------------------------- L1：情境格 + 判定
def l1_state(rs_by):
    """从当天读数推出 L1 的各个开关。缺数时对应项为 None。"""
    def val(k):
        x = rs_by.get(k)
        return None if not x or x["过期"] else x["值"]
    real = rs_by.get("real13")
    state = None if not real or real["过期"] else real["区间"]
    return {"实际利率": state, "z": val("optimism_z"), "baa": val("baa13"), "nfci": val("nfci13"), "hy": val("hy13"),
            "净流动性": val("netliq13"), "美元": val("usd13")}


def scenario_cells(st):
    """返回 (纳指口径格, 信用口径格, 较差一格)；格 = (行, 列, 中位, 收涨占比)。"""
    s, z, baa = st["实际利率"], st["z"], st["baa"]
    a = b = None
    if s and z is not None:
        row = "急升" if s == "急升" else ("平台" if s == "高位平台" else None)
        if row:
            col = "强" if z > 0 else "弱"
            a = (row, col, *SCENARIO_NDX[(row, col)])
    if s and baa is not None:
        row = "急升" if s == "急升" else "未急升"
        col = "收窄" if baa < 0 else "走阔"
        b = (row, col, *SCENARIO_CREDIT[(row, col)])
    worse = min([x for x in (a, b) if x], key=lambda x: x[2], default=None)
    return a, b, worse


# 资金轮动矩阵（ETF 13 周 × 交易子弹 13 周）：看两条资金通道是一起进、一起撤，还是互相换手
ROTATION = {
    ("入", "增"): ("新增资金共振（顺风确认）", "New money on both channels (tailwind confirm)", "up"),
    ("入", "减"): ("存量换手（背离）", "Existing money switching channels (divergence)", "warn"),
    ("出", "增"): ("链上资金承接（观察）", "On-chain money absorbing (watch)", "neutral"),
    ("出", "减"): ("资金双撤（逆风确认）", "Money leaving both channels (headwind confirm)", "dn"),
}


def _last(series, d):
    ks = [k for k in series if k <= d]
    return (max(ks), series[max(ks)]) if ks else (None, None)


def rotation(S, as_of):
    de, etf = _last(s_etf13(S), as_of)
    db, b = _last(s_bullets13(S), as_of)
    if etf is None or b is None:
        return None
    _, busd = _last(_memo(S, "bullets13usd", lambda: chg_weeks(weekly(s_stable_bullets(S)), "diff")), as_of)
    _, cpct = _last(s_core13(S), as_of)
    _, cusd = _last(_memo(S, "core13usd", lambda: chg_weeks(weekly(S.get("stable_core") or {}), "diff")), as_of)
    k = ("入" if etf >= 0 else "出", "增" if b >= 0 else "减")
    zh, en, tone = ROTATION[k]
    return {"格": k, "名称": zh, "名称EN": en, "tone": tone, "ETF13": etf, "ETF截至": de, "子弹13": b, "子弹13USD": busd,
            "含Tron13": cpct, "含Tron13USD": cusd, "子弹截至": db,
            "合计USD": (etf + busd) if busd is not None else None}


def l1_verdict(rs):
    by = {x["key"]: x for x in rs if x and x["层"] == 1}
    st = l1_state(by)
    s, z, baa, nfci = st["实际利率"], st["z"], st["baa"], st["nfci"]
    if s is None or (z is None and baa is None):
        return {"层": 1, "结论": "数据不足", "结论EN": "Insufficient data", "短": "数据不足", "短EN": "No data", "tone": "neutral",
                "分": None, "依据": [], "依据EN": [], "状态": st, "情境": None, "闸门": None, "警戒": False}
    surge = s == "急升"
    tight = (baa is not None and baa > 0) or (nfci is not None and nfci > 0)
    gate = st["净流动性"] is not None and st["美元"] is not None and st["净流动性"] <= -2.72 and st["美元"] > 0
    if (surge and (tight or (z is not None and z < 0))) or gate:
        v, ve, short, se, tone = "逆风", "Headwind", "宏观逆风", "Macro headwind", "dn"
    elif surge:
        v, ve, short, se, tone = "中性偏谨慎", "Neutral-cautious", "宏观中性偏谨慎", "Macro cautious", "warn"
    elif z is not None and z > 0 and baa is not None and baa < 0:
        v, ve, short, se, tone = "顺风", "Tailwind", "宏观顺风", "Macro tailwind", "up"
    else:
        v, ve, short, se, tone = "中性", "Neutral", "宏观中性", "Macro neutral", "neutral"
    alert = st["hy"] is not None and st["hy"] >= 0.30
    if alert:
        v, ve = v + "·警戒", ve + " · alert"
    a, b, worse = scenario_cells(st)
    core = [x for x in by.values() if x["级别"] == "核心" and not x["过期"]]
    basis = [f"{x['名称']} {x['区间']}（{x['依据']}）" for x in core]
    basis_en = [f"{x['名称EN']}: {x['区间EN']} · {x['依据EN']}" for x in core]
    if gate:
        basis.append("流动性闸门触发：净流动性 13 周 ≤ −2.72% 且美元 13 周走强")
        basis_en.append("Liquidity gate tripped: net liquidity 13w ≤ −2.72% with a stronger dollar")
    if alert:
        basis.append(f"高收益利差 13 周 {st['hy']:+.2f}pp，快速走阔（先行提示）")
        basis_en.append(f"High-yield spread 13w {st['hy']:+.2f}pp, widening fast (early warning)")
    return {"层": 1, "结论": f"{v}", "结论EN": ve, "短": short, "短EN": se,   # 11-30 大叔定：「·警戒」不进标签和一句话，只在 L1 详情（依据 / 分段）里提示
            "tone": tone, "分": None, "依据": basis, "依据EN": basis_en, "状态": st,
            "情境": {"纳指口径": a, "信用口径": b, "较差": worse}, "闸门": gate, "警戒": alert}


def l1_line(rs, verdict, rot=None):
    """L1 输出一行（规格 §4）。"""
    by = {x["key"]: x for x in rs if x and x["层"] == 1}

    def g(k, f="显示"):
        x = by.get(k)
        return x[f] if x else "—"

    def lv(k):
        x = by.get(k)
        if not x:
            return "—"
        m = x["依据"]
        return m[m.find("水平 ") + 3:m.rfind("）")] if "水平 " in m else x["显示"]
    w = (verdict.get("情境") or {}).get("较差")
    cell = f"{w[0]}·{w[1]}" if w else "—"
    zh = (f"L1：[{cell}｜{verdict['结论']}]｜乐观度z {g('optimism_z')}｜信用：BAA 13周Δ {g('baa13')} / 高收益利差 {lv('hy13')}（13周 {g('hy13')}）"
          f"｜实际利率 {g('real13')}｜净流动性13周 {g('netliq13')} / 美元13周 {g('usd13')}"
          f"｜L1-B：主线(去重)13周 {g('stable_expay13')} / 交易子弹13周 {g('stable_bullets13')} / ETF 13周 {g('etf13')} / 轮动格 {rot['名称'] if rot else '—'}")
    cell_en = {"急升": "surging", "平台": "plateau", "未急升": "not surging", "强": "strong", "弱": "weak", "收窄": "narrowing", "走阔": "widening"}
    ce = f"{cell_en.get(w[0], w[0])}·{cell_en.get(w[1], w[1])}" if w else "—"
    en = (f"L1: [{ce} | {verdict['结论EN']}] | optimism z {g('optimism_z')} | credit: BAA 13wΔ {g('baa13')} / HY {lv('hy13')} (13w {g('hy13')})"
          f" | real yield {g('real13')} | net liquidity 13w {g('netliq13')} / USD 13w {g('usd13')}"
          f" | L1-B: main line (de-dup) 13w {g('stable_expay13')} / trading bullets 13w {g('stable_bullets13')} / ETF 13w {g('etf13')} / rotation {rot['名称EN'] if rot else '—'}")
    return zh, en


# ---------------------------------------------------------------- 层结论
def layer_verdict(layer, rs, l2=None, l3=None, l4=None):
    if layer == 1:
        return l1_verdict(rs)
    if layer == 2:
        return l2_verdict(l2)
    if layer == 3:
        return l3_verdict(l3)
    if layer == 4:
        return l4_verdict(l4)
    rs = [x for x in rs if x and x["层"] == layer]
    core = [x for x in rs if x["级别"] == "核心" and not x["过期"]]
    if not core:
        return {"层": layer, "结论": "数据不足", "结论EN": "Insufficient data", "短": "数据不足", "短EN": "No data",
                "tone": "neutral", "分": None, "依据": [], "依据EN": []}
    sc = sum(x["分"] for x in core)
    by = {x["key"]: x for x in rs}
    if True:
        if sc >= 3:
            v, ve, short, se, tone = "过热：短期超调风险高", "Overheated: high overshoot risk", "情绪过热", "Sentiment hot", "warn"
        elif sc >= 1:
            v, ve, short, se, tone = "偏热：杠杆和情绪在升温", "Warm: leverage and sentiment rising", "情绪偏热", "Sentiment warm", "warn"
        elif sc <= -2:
            v, ve, short, se, tone = "偏冷：恐慌出清中", "Cool: fear being flushed", "情绪偏冷", "Sentiment cool", "neutral"
        else:
            v, ve, short, se, tone = "中性：没有明显超调", "Neutral: no clear overshoot", "情绪中性", "Sentiment neutral", "neutral"
    basis = [f"{x['名称']} {x['区间']}（{x['依据']}）" for x in core]
    basis_en = [f"{x['名称EN']}: {x['区间EN']} · {x['依据EN']}" for x in core]
    return {"层": layer, "结论": v, "结论EN": ve, "短": short, "短EN": se, "tone": tone, "分": sc, "依据": basis, "依据EN": basis_en}


# ---------------------------------------------------------------- 发射台摘要（来自 出看板.py 的 网站素材.json）
def launchpad_summary(sd):
    if not sd:
        return None
    tot = sd.get("赛道Top60") or {}
    seq = tot.get("序列") or {}
    ds = sorted(seq)
    chg = None
    if len(ds) >= 2 and seq[ds[-2]]:
        chg = (seq[ds[-1]] / seq[ds[-2]] - 1) * 100
    plats = sorted([p for p in sd.get("平台", []) if p.get("当日手续费") is not None],
                   key=lambda p: -(p.get("当日手续费") or 0))
    top = [{"名称": p["名称"], "链": p["链"], "当日": p["当日手续费"],
            "日环比": None if p.get("日环比") is None else p["日环比"] * 100,
            "份额": None if p.get("占赛道份额") is None else p["占赛道份额"] * 100} for p in plats[:5]]
    return {"日期": sd.get("日期"), "赛道当日": tot.get("当日"), "赛道日环比": chg, "第一": top[0]["名称"] if top else None,
            "Top": top, "一句话": sd.get("一句话"), "异常": sd.get("异常") or [],
            "PONS当日销毁USD": sd.get("PONS当日销毁USD")}


# ---------------------------------------------------------------- 异动预警
def alerts(rs, prev_log, lp, l1=None, l2=None, l3=None, l4=None):
    out = []
    prev = {}
    if prev_log and prev_log.get("版本") == 2:          # 旧规则写的日志口径不同，不拿来比区间切换
        for lay in prev_log.get("层", []):
            for x in lay.get("读数", []):
                prev[x["key"]] = x

    def add(level, zh, en, layer=None, key=None):
        out.append({"级别": level, "文本": zh, "文本EN": en, "层": layer, "key": key})
    for x in rs:
        if not x or x["过期"] or x["层"] in (2, 3, 4):  # L2 / L3 / L4 用自己的状态切换预警
            continue
        p = prev.get(x["key"])
        if p and ZONE_RENAMED.get(p.get("区间"), p.get("区间")) != x["区间"] and x["级别"] == "核心" and x["区间"] not in ("—", "记录中"):
            add("高" if x["tone"] in ("dn", "warn") else "中",
                f"{x['名称']}从「{p['区间']}」进入「{x['区间']}」（{p['显示']} → {x['显示']}）",
                f"{x['名称EN']} moved from '{p.get('区间EN') or p['区间']}' to '{x['区间EN']}' ({p['显示']} → {x['显示']})", x["层"], x["key"])
    if l1 and prev_log:
        p1 = next((lay for lay in prev_log.get("层", []) if lay["层"] == 1), None)
        if p1 and p1.get("短") and p1["短"] != l1["短"] and l1["短"] != "数据不足" and "状态" in p1:
            add("高", f"L1 档位切换：{p1['短']} → {l1['短']}", f"L1 regime change: {p1.get('短EN') or p1['短']} → {l1['短EN']}", 1)
    by = {x["key"]: x for x in rs if x}
    nf = by.get("ex_netflow")
    if nf:
        dval = nf["依据"]
        raw_ = None
        try:
            raw_ = float(dval[dval.find("当日 ") + 3:].split(" BTC")[0].replace(",", "").replace("+", "").replace("\u2212", "-")) if "当日 " in dval else None
        except ValueError:
            raw_ = None
        if raw_ is not None and abs(raw_) >= 5000:
            add("中", f"交易所单日 BTC 净{'流出' if raw_ < 0 else '流入'} {abs(raw_):,.0f} 枚",
                f"Exchanges saw a one-day net {'outflow' if raw_ < 0 else 'inflow'} of {abs(raw_):,.0f} BTC", 3, "ex_netflow")
    if l4_ok(l4):
        p4 = (prev_log or {}).get("L4") or {}
        sg = l4.get("signal") or {}
        if p4 and p4.get("信号") is not None and bool(p4["信号"]) != bool(sg.get("on")):
            add("高", f"L4 资金费率 30 日均{'转负，信号亮起' if sg.get('on') else '回到 0 以上，信号熄灭'}（{sg.get('value_pct')}%）",
                f"L4 30-day funding {'turned negative — signal on' if sg.get('on') else 'back above zero — signal off'} ({sg.get('value_pct')}%)", 4)
        elif p4.get("档") in L4_LEVELS and p4["档"] != l4["conclusion"]["level"]:
            add("中", f"L4 短期温度：{p4['档']} → {l4['conclusion']['level']}", f"L4 short-term temperature: {L4_LEVELS[p4['档']][3]} → {L4_LEVELS[l4['conclusion']['level']][3]}", 4)
    vx = by.get("vix")
    pv = prev.get("vix")
    if vx and pv and (vx["值"] >= 20) != (pv["值"] >= 20) and not vx["过期"]:
        add("高" if vx["值"] >= 20 else "中", f"VIX {'升破' if vx['值'] >= 20 else '回落到'} 20（{pv['显示']} → {vx['显示']}）",
            f"VIX {'crossed above' if vx['值'] >= 20 else 'fell back below'} 20 ({pv['显示']} → {vx['显示']})", 1, "vix")
    if l2 and (l2.get("state") or {}).get("code") in L2_STATES:
        p2 = ((prev_log or {}).get("L2") or {}).get("状态")
        cur = l2["state"]["code"]
        if p2 in L2_STATES and p2 != cur:
            add("高", f"L2 周期状态切换：{L2_STATES[p2][0]} → {l2_name(l2)}", f"L2 cycle state change: {L2_STATES[p2][1]} → {l2_name(l2, True)}", 2)
        for x in l2.get("signals") or []:
            if x.get("changed_today"):
                add("中", f"L2 信号{'亮起' if x['on'] else '熄灭'}：{x['name_zh']}", f"L2 signal {'on' if x['on'] else 'off'}: {x['name_en']}", 2, x.get("metric"))
    if l3_ok(l3):
        p3 = (prev_log or {}).get("L3") or {}
        w = l3.get("warning") or {}
        if p3 and p3.get("预警") is not None and bool(p3["预警"]) != bool(w.get("on")):
            add("高" if w.get("on") else "中", f"L3 大波动预警{'亮起' if w.get('on') else '熄灭'}（30 天波动 {w.get('vol30')}%，集中度 {w.get('conc')}%）",
                f"L3 large-move warning {'on' if w.get('on') else 'off'} (30d vol {w.get('vol30')}%, concentration {w.get('conc')}%)", 3, "l3_conc")
        cur, prv = l3["position"]["code"], p3.get("位置")
        if prv in L3_POS and prv != cur:
            add("高" if cur in ("in_zone", "above") else "中", f"L3 价格位置：{L3_POS[prv][0]} → {L3_POS[cur][0]}（+1σ 压力区 {l3['p1s']['value']:,.0f}）",
                f"L3 price position: {L3_POS[prv][1]} → {L3_POS[cur][1]} (+1σ zone {l3['p1s']['value']:,.0f})", 3, "l3_p1s")
    if lp:
        if lp.get("赛道日环比") is not None and abs(lp["赛道日环比"]) >= 25:
            add("中", f"发射台赛道 Top60 手续费单日 {lp['赛道日环比']:+.1f}%", f"Launchpad top-60 fees {lp['赛道日环比']:+.1f}% day over day", "lp")
        plp = (prev_log or {}).get("发射台") or {}
        if plp.get("第一") and lp.get("第一") and plp["第一"] != lp["第一"]:
            add("高", f"发射台当日手续费第一易主：{plp['第一']} → {lp['第一']}", f"New #1 launchpad by daily fees: {plp['第一']} → {lp['第一']}", "lp")
        for a in lp.get("异常", [])[:4]:
            add("中", f"发射台：{a}", f"Launchpad: {a}", "lp")
    return out


# ---------------------------------------------------------------- 日志
_READ_KEYS = ("key", "名称", "名称EN", "级别", "等级", "值", "显示", "截至", "过期", "区间", "区间EN", "tone", "依据", "依据EN")


def daily_log(date, S, sd, prev_log, sources, l2=None, l3=None, l4=None):
    rs = [judge(S, ind, date) for ind in INDICATORS]
    rs = [x for x in rs if x]
    vs = {i: layer_verdict(i, rs, l2, l3, l4) for i in LAYERS}
    lp = launchpad_summary(sd)
    comp = 综合.compose(vs, rs, l2, l3, l4)
    rot = rotation(S, date)
    l1zh, l1en = l1_line(rs, vs[1], rot)
    layers = []
    for i, meta in LAYERS.items():
        extra = {k: vs[i][k] for k in ("状态", "情境", "闸门", "警戒", "预警", "信号") if k in vs[i]}
        layers.append({"层": i, "名称": meta["名称"], "名称EN": meta["EN"],
                       **{k: vs[i][k] for k in ("结论", "结论EN", "短", "短EN", "tone", "分", "依据", "依据EN")}, **extra,
                       "读数": [{k: x.get(k) for k in _READ_KEYS} for x in rs if x["层"] == i]})
    return {"类型": "日", "版本": 2, "日期": date, "生成时间UTC": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M"),
            "综合": comp, "L1行": l1zh, "L1行EN": l1en, "轮动": rot, "L2": l2_snapshot(l2), "L3": l3_snapshot(l3), "L4": l4_snapshot(l4), "层": layers, "发射台": lp,
            "预警": alerts(rs, prev_log, lp, vs[1], l2, l3, l4),
            "数据源": {k: {"ok": v.get("ok"), "最新日期": v.get("最新日期")} for k, v in (sources or {}).items()},
            "核心缺失": [ind["名称"] for ind in INDICATORS if ind["级别"] == "核心" and not any(x["key"] == ind["key"] and not x["过期"] for x in rs)]
            + ([] if l2 else ["L2 周期状态机"]) + ([] if l3_ok(l3) else ["L3 筹码层"]) + ([] if l4_ok(l4) else ["L4 情绪衍生品层"])}


def _period_review(kind, label, start, end, S, logs, sd, prev_period):
    """周 / 月复盘共用：指标区间变化 + 结论分布 + 预警汇总 + 发射台期间合计。"""
    rows = []
    for ind in INDICATORS:
        if ind["级别"] != "核心":
            continue
        s = series_of(S, ind)
        ds = [d for d in sorted(s) if start <= d <= end]
        if not ds:
            continue
        a, b = s[ds[0]], s[ds[-1]]
        vals = [s[d] for d in ds]
        j0, j1 = judge(S, ind, ds[0]), judge(S, ind, ds[-1])
        fmt = FMT[ind["fmt"]]
        if ind["fmt"] in ("usd", "idx", "price", "btc"):
            chg = f_pct((b / a - 1) * 100, 1, True) if a else "—"
        elif ind["fmt"] in ("pct", "pp"):
            chg = f"{(b - a) * 100:+.0f}bp"
        elif ind["fmt"] in ("pct1", "pcts"):
            chg = f"{b - a:+.1f}pt"
        elif ind["fmt"] in ("btcs", "usds"):
            chg = fmt(b - a)
        else:
            chg = f"{b - a:+.2f}"
        rows.append({"key": ind["key"], "名称": ind["名称"], "名称EN": ind["EN"], "层": ind["层"], "期初": fmt(a), "期末": fmt(b), "变化": chg,
                     "高": fmt(max(vals)), "低": fmt(min(vals)), "期初区间": j0["区间"] if j0 else "—",
                     "期末区间": j1["区间"] if j1 else "—", "期初区间EN": j0["区间EN"] if j0 else "—", "期末区间EN": j1["区间EN"] if j1 else "—",
                     "tone": j1["tone"] if j1 else "neutral", "天数": len(ds)})
    dist, en_of = {}, {}
    for lg in logs:
        for lay in lg.get("层", []):
            dist.setdefault(lay["层"], []).append(lay["短"])
            if lay.get("短EN"):
                en_of[lay["短"]] = lay["短EN"]
    verdicts = []
    for i, meta in LAYERS.items():
        seq = dist.get(i, [])
        cnt = {}
        for v in seq:
            cnt[v] = cnt.get(v, 0) + 1
        switches = sum(1 for a, b in zip(seq, seq[1:]) if a != b)
        verdicts.append({"层": i, "名称": meta["名称"], "名称EN": meta["EN"], "期初": seq[0] if seq else "—", "期末": seq[-1] if seq else "—",
                         "分布": cnt, "切换次数": switches})
    al = [(lg["日期"], a) for lg in logs for a in lg.get("预警", [])]
    lp = None
    if sd:
        seq = (sd.get("赛道Top60") or {}).get("序列") or {}
        cur = [seq[d] for d in seq if start <= d <= end]
        span = days_between(start, end) + 1
        pstart, pend = shift(start, -span), shift(start, -1)
        prev = [seq[d] for d in seq if pstart <= d <= pend]
        plats = []
        for p in sd.get("平台", []):
            fs = p.get("手续费序列") or {}
            c = sum(v for d, v in fs.items() if start <= d <= end)
            pv = sum(v for d, v in fs.items() if pstart <= d <= pend)
            plats.append({"名称": p["名称"], "期间": c, "上期": pv, "变化": ((c / pv - 1) * 100) if pv else None})
        plats.sort(key=lambda x: -x["期间"])
        lp = {"赛道期间合计": sum(cur) if cur else None, "赛道上期合计": sum(prev) if prev else None,
              "赛道变化": ((sum(cur) / sum(prev) - 1) * 100) if cur and prev and sum(prev) else None,
              "平台": plats, "有效天数": len(cur)}
    # 切换发生在规则变更当天的，注明「规则变更所致」（不是市场变了）
    rule_days = {i: [d for d in ds_ if start <= d <= end] for i, ds_ in LAYER_RULE_DATES.items()}
    by_day = {lg["日期"]: {lay["层"]: lay["短"] for lay in lg.get("层", [])} for lg in logs}
    days = sorted(by_day)

    def by_rule(i):
        for a, b in zip(days, days[1:]):
            if by_day[a].get(i) != by_day[b].get(i) and b in rule_days.get(i, []):
                return True
        return False
    moves = [f"{v['名称']}由「{v['期初']}」转为「{v['期末']}」" + ("（规则变更所致）" if by_rule(v["层"]) else "")
             for v in verdicts if v["期初"] != "—" and v["期初"] != v["期末"]]
    moves_en = [f"{v['名称EN']}: {en_of.get(v['期初'], v['期初'])} → {en_of.get(v['期末'], v['期末'])}" + (" (due to a rule change)" if by_rule(v["层"]) else "")
                for v in verdicts if v["期初"] != "—" and v["期初"] != v["期末"]]
    if moves:
        one, one_en = "；".join(moves) + "。", "; ".join(moves_en) + "."
    elif logs:
        one = "四层结论在这个区间内没有切换，" + "、".join(v["期末"] for v in verdicts if v["期末"] != "—") + "。"
        one_en = "No layer verdict changed during the period."
    else:
        one, one_en = "这个区间还没有日志，只做指标区间统计。", "No daily logs in this period; indicator statistics only."
    if lp and lp["赛道变化"] is not None:
        one += f"发射台赛道手续费环比{'上期' if kind == '周' else '上月'} {lp['赛道变化']:+.1f}%。"
        one_en += f" Launchpad fees {lp['赛道变化']:+.1f}% vs the previous {'week' if kind == '周' else 'month'}."
    return {"类型": kind, "版本": 2, "标签": label, "起": start, "止": end,
            "生成时间UTC": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M"),
            "一句话": one, "一句话EN": one_en, "指标": rows, "结论": verdicts, "预警": [{"日期": d, **a} for d, a in al],
            "日志天数": len(logs), "发射台": lp}


def week_bounds(label):
    y, w = label.split("-W")
    mon = dt.date.fromisocalendar(int(y), int(w), 1)
    return mon.isoformat(), (mon + dt.timedelta(days=6)).isoformat()


def week_label(d):
    y, w, _ = dt.date.fromisoformat(d).isocalendar()
    return f"{y}-W{w:02d}"


def month_bounds(label):
    y, m = map(int, label.split("-"))
    first = dt.date(y, m, 1)
    nxt = dt.date(y + (m == 12), m % 12 + 1, 1)
    return first.isoformat(), (nxt - dt.timedelta(days=1)).isoformat()


def weekly_review(label, S, logs, sd):
    a, b = week_bounds(label)
    return _period_review("周", label, a, b, S, [x for x in logs if a <= x["日期"] <= b], sd, None)


def monthly_review(label, S, logs, sd):
    a, b = month_bounds(label)
    return _period_review("月", label, a, b, S, [x for x in logs if a <= x["日期"] <= b], sd, None)


# ---------------------------------------------------------------- 详情页用：判定序列的全历史统计
def history_stats(S, ind, since=None):
    s = series_of(S, ind)
    vals = sorted(v for d, v in s.items() if v is not None and (since is None or d >= since))
    if len(vals) < 10:
        return None

    def q(p):
        k = (len(vals) - 1) * p
        lo, hi = math.floor(k), math.ceil(k)
        return vals[lo] + (vals[hi] - vals[lo]) * (k - lo)
    ds = sorted(d for d in s if since is None or d >= since)
    # 各区间历史占比（日度序列按天、周度序列按周）
    share = {}
    if not ind.get("classify") or ind["key"] in ("stable_expay13", "stable_bullets13", "real13"):
        for d in ds:
            z = band(s[d], ind["cuts"])[0]
            share[z] = share.get(z, 0) + 1
    tot = sum(share.values()) or 1
    return {"起": ds[0], "止": ds[-1], "样本": len(vals), "p05": q(.05), "p10": q(.10), "p25": q(.25), "p50": q(.5), "p75": q(.75),
            "p90": q(.90), "p95": q(.95), "min": vals[0], "max": vals[-1],
            "区间占比": [(c[1], c[2], c[3], share.get(c[1], 0) / tot * 100) for c in ind["cuts"]] if share else []}


# ---------------------------------------------------------------- L2 估值与持有者：把 l2_series.json 的全历史挂到 S 上
L2_METRICS = ("mvrv", "price_200wma", "psip", "rpl365", "lth_share", "green_black")


def attach_l2(S, ser):
    """data/l2/l2_series.json（l2_daily.py 输出，起点 + 逐日数组）→ S['l2_<指标>'] = {日期: 值}。"""
    if not ser or not ser.get("start"):
        return S
    d0 = dt.date.fromisoformat(ser["start"])
    for k in L2_METRICS:
        vals = (ser.get("series") or {}).get(k) or []
        S["l2_" + k] = {(d0 + dt.timedelta(days=i)).isoformat(): v for i, v in enumerate(vals) if v is not None}
    return S


# ---------------------------------------------------------------- L3 筹码层：把 l3_series.json 的全历史挂到 S 上
L3_METRICS = ("p1s", "p1s_gap", "sth_rp", "sth_gap", "conc", "vol30", "sth_mvrv", "sth_psip", "sth_sopr7", "whale", "whale4w_pct", "retail", "retail4w_pct")


def attach_l3(S, ser):
    """data/l3/l3_series.json（l3_daily.py 输出，起点 + 逐日数组）→ S['l3_<指标>'] = {日期: 值}。"""
    if not ser or not ser.get("start"):
        return S
    d0 = dt.date.fromisoformat(ser["start"])
    for k in L3_METRICS:
        vals = (ser.get("series") or {}).get(k) or []
        S["l3_" + k] = {(d0 + dt.timedelta(days=i)).isoformat(): v for i, v in enumerate(vals) if v is not None}
    return S


L3_POS = {   # 价格位置 code: (层结论短句, 英文, tone)
    "above": ("冲过压力区", "Through the pressure zone", "neutral"),
    "in_zone": ("在压力区", "In the pressure zone", "warn"),
    "between": ("压力区下方", "Below the pressure zone", "neutral"),
    "below": ("STH 成本下方", "Below STH cost", "neutral"),
}


def l3_ok(l3):
    return bool(l3 and (l3.get("position") or {}).get("code") in L3_POS and (l3.get("p1s") or {}).get("value"))


def l3_verdict(l3):
    """L3 层结论 = 价格位置（A4）+ 大波动预警（A3）。只描述位置和幅度，不给方向。"""
    if not l3_ok(l3):
        return {"层": 3, "结论": "数据不足", "结论EN": "Insufficient data", "短": "数据不足", "短EN": "No data",
                "tone": "neutral", "分": None, "依据": [], "依据EN": []}
    pos, w, a, b = l3["position"], l3.get("warning") or {}, l3["p1s"], l3.get("sth") or {}
    zh, en, tone = L3_POS[pos["code"]]
    on = bool(w.get("on"))
    m = lambda v: "—" if v is None else f"{v:,.0f}"
    pc = lambda v: "—" if v is None else f"{v:+.1f}%".replace("-", "\u2212")
    basis = [f"+1σ 压力区 {m(a.get('value'))}（{pc(a.get('pct_from_price'))}）", f"STH 成本 {m(b.get('value'))}（{pc(b.get('pct_from_price'))}）",
             f"30 天波动 {w.get('vol30')}% · 集中度 {w.get('conc')}%", f"数据截至 {l3.get('data_date')}"]
    basis_en = [f"+1σ pressure zone {m(a.get('value'))} ({pc(a.get('pct_from_price'))})", f"STH cost {m(b.get('value'))} ({pc(b.get('pct_from_price'))})",
                f"30d vol {w.get('vol30')}% · concentration {w.get('conc')}%", f"data as of {l3.get('data_date')}"]
    if (l3.get("data_status") or {}).get("stale"):
        basis.append("数据延迟")
        basis_en.append("stale data")
    return {"层": 3, "结论": pos["zh"] + ("；大波动预警亮" if on else ""), "结论EN": pos["en"] + ("; large-move warning on" if on else ""),
            "短": zh + ("·大波动预警" if on else ""), "短EN": en + (" · large-move warning" if on else ""),
            "tone": "warn" if on else tone, "分": None, "依据": basis, "依据EN": basis_en, "状态": pos["code"], "预警": on}


def l3_snapshot(l3):
    """写进日志的 L3 快照（写入即冻结）。"""
    if not l3_ok(l3):
        return None
    w = l3.get("warning") or {}
    return {"位置": l3["position"]["code"], "价格": l3.get("price"), "压力区": l3["p1s"].get("value"), "STH成本": (l3.get("sth") or {}).get("value"),
            "预警": bool(w.get("on")), "波动": w.get("vol30"), "集中度": w.get("conc"), "一行": l3.get("daily_line_zh"), "一行EN": l3.get("daily_line_en"),
            "数据日": l3.get("data_date"), "数据延迟": bool((l3.get("data_status") or {}).get("stale"))}


# ---------------------------------------------------------------- L4 情绪衍生品层（规则与计算全在 l4/l4_daily.py，这里只读 l4_latest.json）
L4_LEVELS = {   # 结论档: (层结论短句, 英文, tone, 英文档名)
    "信号": ("空头拥挤·资金费率转负", "Crowded shorts · funding below zero", "up", "signal"),
    "过热": ("短期温度过热", "Short-term temperature hot", "warn", "hot"),
    "偏热": ("短期温度偏热", "Short-term temperature warm", "warn", "warm"),
    "中性": ("短期温度中性", "Short-term temperature normal", "neutral", "normal"),
    "偏冷": ("短期温度偏冷", "Short-term temperature cool", "neutral", "cool"),
}
BAND_EN = {"过热": "hot", "偏热": "warm", "中性": "normal", "偏冷": "cool", "极冷": "cold"}


def l4_ok(l4):
    return bool(l4 and (l4.get("conclusion") or {}).get("level") in L4_LEVELS)


def l4_funding_stale(l4):
    """资金费率底层数据没取到（或超过 5 天没更新）：信号今天不判断。"""
    f = str((((l4 or {}).get("data_status") or {}).get("detail") or {}).get("funding", "ok"))
    return not f.startswith("ok")


def l4_verdict(l4):
    """L4 层结论 = l4_latest.json 的 conclusion.level（信号 / 过热 / 偏热 / 中性 / 偏冷）。只改节奏，不改风险预算和方向。"""
    if not l4_ok(l4):
        return {"层": 4, "结论": "数据不足", "结论EN": "Insufficient data", "短": "数据不足", "短EN": "No data",
                "tone": "neutral", "分": None, "依据": [], "依据EN": []}
    c, sg = l4["conclusion"], l4.get("signal") or {}
    zh, en, tone, _ = L4_LEVELS[c["level"]]
    v = sg.get("value_pct")
    vs_ = "—" if v is None else f"{v:+.1f}%".replace("-", "\u2212")
    basis = [f"资金费率 30 日均 {vs_}（年化）", f"杠杆{c.get('leverage_band_zh') or '—'} · 情绪{c.get('sentiment_band_zh') or '—'}",
             f"综合分位 {c.get('composite_pct')}", f"数据截至 {l4.get('data_date')}"]
    basis_en = [f"funding 30d avg {vs_} (ann.)", f"leverage {BAND_EN.get(c.get('leverage_band_zh'), '—')} · sentiment {BAND_EN.get(c.get('sentiment_band_zh'), '—')}",
                f"composite percentile {c.get('composite_pct')}", f"data as of {l4.get('data_date')}"]
    if (l4.get("data_status") or {}).get("stale"):
        basis.append("部分数据延迟")
        basis_en.append("some data delayed")
    return {"层": 4, "结论": zh, "结论EN": en, "短": zh, "短EN": en, "tone": tone, "分": None, "依据": basis, "依据EN": basis_en,
            "状态": c["level"], "信号": bool(sg.get("on"))}


def l4_snapshot(l4):
    """写进日志的 L4 快照（写入即冻结）。"""
    if not l4_ok(l4):
        return None
    c, sg = l4["conclusion"], l4.get("signal") or {}
    return {"档": c["level"], "信号": bool(sg.get("on")), "费率30日均": sg.get("value_pct"), "连续天数": sg.get("days_on"),
            "杠杆档": c.get("leverage_band_zh"), "情绪档": c.get("sentiment_band_zh"), "综合分位": c.get("composite_pct"),
            "关键读数": c.get("key_reading_zh"), "数据日": l4.get("data_date"), "数据延迟": bool((l4.get("data_status") or {}).get("stale"))}


# ---------------------------------------------------------------- 颜色按「对 BTC 意味着什么」（G6）：区间 tone → bias
BIAS = {"up": "tailwind", "dn": "headwind", "warn": "watch", "neutral": "neutral", "cool": "neutral"}

# ---------------------------------------------------------------- 统计窗口（D3）
# 1) L1 宏观：只用 2018 年以后（方法规则）；2) 链上周期类（L2 六个、L3 交易所）：2012-01-01 起（或有效起点）；
# 3) 百分比变化类：从上面的起点往后，若仍有 |变化率| > 100% 的点，推迟到此后再也没有的第一天（早期基数过小）。
PCT_CHG = ("ndx13", "netliq13", "usd13", "stable_expay13", "stable_bullets13", "stable_core13", "stable_yield13",
           "stable_tron13", "stable_pay13", "ex_balance", "l3_whale4w", "l3_retail4w")


def stats_window(S, ind):
    """返回 (统计起点或 None=全历史, 原因中文, 原因英文)。"""
    s = series_of(S, ind)
    ds = sorted(d for d in s if s[d] is not None)
    if not ds:
        return None, "", ""
    since, why, why_en = None, "", ""
    if ind["层"] == 1:
        since, why, why_en = "2018-01-01", "2018 年前不计入统计（方法规则）", "Pre-2018 data excluded from statistics (method rule)"
    elif ind.get("链上") or ind["层"] == 3:
        since, why, why_en = "2012-01-01", "2012 年前不计入统计（周期分析和状态机回放都从 2012 年开始）", "Pre-2012 data excluded (cycle analysis and the state-machine replay start in 2012)"
    if ind["key"] in PCT_CHG:
        base = since or ds[0]
        big = [d for d in ds if d >= base and abs(s[d]) > 100]
        if big:
            after = [d for d in ds if d > big[-1]]
            if after:
                since, why, why_en = after[0], "早期基数过小，不计入统计", "Early base too small, excluded from statistics"
    if since and since <= ds[0]:
        return None, "", ""
    return since, why, why_en


def stats_window_old(S, ind):
    """2026-10-08 之前的统计起点（更正记录里对照用）：L1 用 2018 年以后，其余全历史。"""
    s = series_of(S, ind)
    ds = sorted(d for d in s if s[d] is not None)
    if not ds:
        return None
    return max("2018-01-01", ds[0]) if ind["层"] == 1 else ds[0]


# ---------------------------------------------------------------- 自录指标「记录中」（D4：全站只一个门槛 RECORD_DAYS）
def recording_info(S, ind):
    if not ind.get("自录"):
        return None
    src = S.get(ind["raw"]) if ind.get("raw") else series_of(S, ind)
    ds = sorted(d for d, v in (src or {}).items() if v is not None)
    return {"days": len(ds), "required": RECORD_DAYS, "since": ds[0] if ds else None, "done": len(ds) >= RECORD_DAYS}


# ---------------------------------------------------------------- 区间切换记录（D2）
def zone_at(S, ind, d, v):
    """某一天读数所在的区间（不含「与价格同向 / 背离」这类附注），返回 (中文, 英文, tone) 或 None。"""
    if ind.get("classify") is classify_real:
        z = classify_real(v, {"S": S, "d": d})
        return z[0], z[1], z[2]
    if ind.get("classify") and ind["key"] in ("cme_basis", "deribit_basis"):
        return None
    if len(ind["cuts"]) == 1:
        return None
    z = band(v, ind["cuts"])
    return z[0], z[1], z[2]


def zone_switches(S, ind, limit=10):
    s = series_of(S, ind)
    ds = sorted(d for d in s if s[d] is not None)
    btc = S.get("btc_price") or {}
    bks = sorted(btc)
    out, cur, start = [], None, None
    for d in ds:
        z = zone_at(S, ind, d, s[d])
        if z is None:
            return []
        if cur is None:
            cur, start = z, d
            continue
        if z[0] != cur[0]:
            i = bisect.bisect_right(bks, d) - 1
            out.append({"日期": d, "从": cur[0], "从EN": cur[1], "到": z[0], "到EN": z[1], "tone": z[2],
                        "BTC": btc[bks[i]] if i >= 0 else None})
            cur, start = z, d
    for n, x in enumerate(out):                          # 持续天数：到下一次切换（或最新一天）
        end = out[n + 1]["日期"] if n + 1 < len(out) else ds[-1]
        x["天数"] = days_between(x["日期"], end) + (0 if n + 1 < len(out) else 1)
        x["进行中"] = n + 1 == len(out)
    return list(reversed(out[-limit:]))


# ---------------------------------------------------------------- 当前解读（D2：只写研究里测过的；没测过只写区间和分位）
L2_TAIL = ("相邻天高度重叠，独立段很少，只看方向，不是买卖信号。", "Adjacent days overlap heavily and independent episodes are few — read the direction only; not a trade signal.")
GENERIC_TAIL = ("分位只描述读数在自己历史里的位置，不是买卖信号。", "Percentiles describe position in its own history — not a trade signal.")


def interpret(S, ind, j, stt, since):
    if not j:
        return None
    zone = re_short(j["区间"])
    zone_en = re_short(j["区间EN"])
    t = ind.get("解读")
    if t:
        te = ind.get("解读EN")
        if isinstance(t, dict):
            t = t.get(zone) or t.get("*")
            te = te.get(zone) or te.get("*")
        zh = t.format(v=j["显示"], zone=zone)
        en = te.format(v=j["显示"], zone=zone_en)
        if ind.get("解读尾"):
            zh += ind["解读尾"]
            en += " " + ind["解读尾EN"]
        if ind["层"] == 2:
            zh += L2_TAIL[0]
            en += " " + L2_TAIL[1]
        return zh, en
    zh, en = f"当前 {j['显示']}，在「{zone}」区间。", f"Now {j['显示']}, in the '{zone_en}' zone."
    if stt:
        s = {d: v for d, v in series_of(S, ind).items() if since is None or d >= since}
        p = pct_rank(s, j["值"])
        share = next((z[3] for z in stt.get("区间占比", []) if re_short(z[0]) == zone), None)
        if p is not None:
            zh += f"在 {stt['起']} ~ {stt['止']} 的统计窗口里排第 {p:.0f} 百分位"
            en += f" It sits at the {p:.0f}th percentile of {stt['起']} – {stt['止']}"
            if share is not None:
                zh += f"，历史上 {share:.1f}% 的时间落在这个区间"
                en += f"; {share:.1f}% of history fell in this zone"
            zh += "。"
            en += "."
    return zh + GENERIC_TAIL[0], en + " " + GENERIC_TAIL[1]


def re_short(z):
    import re as _re
    return _re.sub(r"（.*?）|\(.*?\)", "", z or "").split("·与价格")[0].strip()


RULE_CHANGES.append(
    {"日期": "2026-10-29", "锚": "2026-10-29-close", "范围": "L2 / L3 价格口径", "EN范围": "L2 / L3 price basis",
     "原因": "L2、L3 原来在 Coin Metrics 还没出当天数据时，会用 bitview 在脚本运行那一刻的盘中价补上，所以刻度尺上的「现价」其实是 UTC 02:50 左右的盘中价，和一整天后的页面、和日更里的其他数据不在同一个时间点。全站统一改为 UTC 0 点收盘价。",
     "原因EN": "When Coin Metrics had not yet published the day, L2 and L3 used bitview's intraday price at run time, so the ruler's 'price' was a ~02:50 UTC intraday price, out of step with the rest of the site. Everything now uses the 00:00 UTC close.",
     "内容": "L2、L3 只用已收盘的 UTC 完整日：数据日从「运行当天」变为「前一天」，价格 = 该日 UTC 0 点收盘价；刻度尺、价格位置条改标「收盘价 + 收盘时刻」。L3 样本外记录写入后不改：2026-10-29 及以前各行是运行时的价格，之后各行是收盘价。",
     "EN": "L2 and L3 now use only closed UTC days: the data date moves from the run day to the previous day, and price = that day's 00:00 UTC close; the ruler and price bar now read 'close + close time'. L3's out-of-sample log is never rewritten: rows up to 2026-10-29 used the run-time price, later rows use the close."})

RULE_CHANGES.append(
    {"日期": "2026-11-09", "锚": "2026-11-09-gang", "范围": "AI Agent · 交易与发币", "EN范围": "AI Agent · trading and launches",
     "原因": "AI Agent 页的「买卖交易地址 / 成交 BNB / 新发币 / 毕业币」此前只统计 AgentPad 一家；AgentPad 10-24 后基本停摆，这四项长期接近 0，但 Agent ID 持有者实际在 Gang（gang.fun）上交易，Gang 合约强制只有持 Agent ID 的钱包能发币、买卖和打新，却因为源码不在 Sourcify / BscScan 上一直没算进去。",
     "原因EN": "The AI Agent page's traders / BNB volume / launches / graduations only counted AgentPad, which went almost idle after 10-24, so the four stayed near zero. Agent ID holders actually trade on Gang (gang.fun), whose contracts only let Agent ID holders launch, trade and mint, but it had been left out because its source isn't on Sourcify / BscScan.",
     "内容": "加入 Gang 全部内盘（按官方公开仓库 gangfun/gang-launchpad 的事件定义解码，证据 E3）：交易 = 曲线买卖；成交额 = 含费毛额，只算 BNB 计价的币；新发币 = 曲线 + 打新 + Flywheel 创建；毕业 = 曲线进池 + 打新满额开池。10-19 起全部重算；交叉核对 gang.fun 官网统计（2,160 币 / 24 毕业，截至 11-09）与本站 10-23～11-08 累计（2,082 / 23）基本一致。同日再加入 Flap（发币时设了 Binance Agent ID 门禁的币，依据 docs.flap.sh「Agent ID-Gated Internal Market」，事件 FlapNFTGated）与 Four.meme（TokenManager2 template 第 85 位 = Agent 钱包创建，依据官方仓库 four-meme-ai；买卖不限 ID，单独标注）；Four.meme 另一个未公开文档的合约 0xebe7…27f3 交易者不全持有 Agent ID，未计入。",
     "EN": "Added all Gang curve pads (decoded from the event definitions in the official public repo gangfun/gang-launchpad, grade E3): trades = curve buys/sells; volume = gross incl. fees, BNB-quoted tokens only; launches = curve + fair-mint + Flywheel creations; graduations = curve migrations + fair-mint launches. Recomputed from 10-19; cross-checked against gang.fun's own stats (2,160 tokens / 24 graduated as of 11-09) vs our 10-23..11-08 totals (2,082 / 23). The same day Flap (tokens launched with the Binance Agent ID gate, per docs.flap.sh, event FlapNFTGated) and Four.meme (TokenManager2 template bit 85 = created by an Agent wallet, per the official four-meme-ai repo; trading not ID-gated, labelled separately) were added; a separate undocumented Four.meme contract 0xebe7…27f3, whose traders do not all hold an Agent ID, is not counted."})

RULE_CHANGES.append(
    {"日期": "2026-11-06", "锚": "2026-11-06-carry", "范围": "发射台矩阵 · 延迟平台", "EN范围": "Launchpad matrix · delayed platforms",
     "原因": "DefiLlama 汇总接口对还没出前一天数据的平台，「当日」给的是它最后一天的值（2026-11-06 核实：StonkFun 11-05 未出数，接口给的 86,429 是 11-04 的值）。矩阵此前把这个值当成当天写进排行、合计、当日变化拆解与份额变化，没有任何标注；而且非 Top60 平台的这些格子之后也不会被更正。",
     "原因EN": "DefiLlama's overview gives platforms that have not yet published the previous day their last day's value as 'today' (verified 2026-11-06: StonkFun had no Nov 5 data and the overview's 86,429 was its Nov 4 value). The matrix used it as the current day in the ranking, totals, day-over-day breakdown and share changes without any tag, and for non-top-60 platforms those cells were never corrected.",
     "内容": "逐家拉逐日序列判断最后一天；还没出数的平台继续沿用最后一天的值（避免合计虚假下跌），但在排行、首页 Top6、头部指标、当日变化拆解里标「沿用 MM-DD」，头部写明沿用几家、占比多少；DefiLlama 补出后下一次日更自动换成真实值。规则写进口径页「延迟平台」。",
     "EN": "Each platform's daily series now sets its last day; platforms not yet published keep their last value (so totals don't drop falsely) but are tagged 'carried MM-DD' in the ranking, home top 6, headline and day-over-day breakdown, with the number carried and their share noted; the next daily run swaps in the real value once DefiLlama publishes it. The rule is in Methodology › delayed platforms."})

RULE_CHANGES.append(
    {"日期": "2026-11-06", "锚": "2026-11-06-utc", "范围": "全站时间显示", "EN范围": "Site-wide time display",
     "原因": "后端统计已在 2026-10-29 统一到 UTC+0（UTC 完整日，UTC 0 点收盘）；前端显示按读者所在区域换算更好读。中文站读者以新加坡 / 东八区为主，所以中文站的「北京时间」改为「新加坡时间」（同为 UTC+8，钟点不变）。",
     "原因EN": "Back-end statistics were aligned to UTC+0 on 2026-10-29 (full UTC days, closing at 00:00 UTC); display times are converted to the reader's region. The Chinese site now labels its UTC+8 times as Singapore time instead of Beijing time (same clock).",
     "内容": "后端统计一律 UTC+0，口径不变；前端显示：中文站新加坡时间（UTC+8），英文站美东时间（随夏令时）。数据更新、日志生成、定时任务、收盘时刻、事件日历都按这个规则显示。已写入的历史日志正文保持原样。",
     "EN": "Back-end statistics stay in UTC+0; display: Singapore time (UTC+8) on the Chinese site, US Eastern time (with daylight saving) on the English site — for data updates, log generation, job schedules, closes and the event calendar. Text in logs already written stays as it was."})

RULE_CHANGES.append(
    {"日期": "2026-11-02", "锚": "2026-11-02-lpstage", "范围": "发射台活动温度 · 阶段", "EN范围": "Launchpad activity temperature · stages",
     "原因": "旧规则只看单周涨跌有没有过 ±10%，没过就一律叫「盘整（变化不大）」。2026-10-22 起活动连续两周慢慢往下走（7 日平均 $3.73M → $3.39M，温度 41.6 → 35.3），每周都没跌满 10%，页面却一直写「变化不大」，和实际不符。另外「一般持续几天」把门槛附近来回跳 1 天的段也算一次，范围被压短。",
     "原因EN": "The old rule only checked whether the weekly change crossed ±10%; anything else was 'Steady (flat)'. From 2026-10-22 activity slid for two weeks ($3.73M → $3.39M 7-day average, temperature 41.6 → 35.3) without any single week falling 10%, yet the page kept saying 'flat'. Also, one-day threshold flickers counted as stretches and pulled 'usually lasts' too short.",
     "内容": "阶段新增「缓慢降温 / 缓慢升温」：前四条（退潮 / 盛夏 / 回暖 / 寒冬）都不满足时，近 14 天累计跌超 10% 且近一周仍在跌 = 缓慢降温，累计涨超 10% 且近一周仍在涨 = 缓慢升温，其余才是盘整。「一般持续几天」不计 ≤2 天的段，不足 5 次不给范围。历史每日阶段按新规则重算（1,871 天里 65 天的标签变了），stages.json 版本升为 v2。",
     "EN": "Added Slow cooling / Slow warming: when none of Cooling / Summer / Warming / Winter applies, a 14-day change ≤ −10% with the week still falling is Slow cooling, ≥ +10% with the week still rising is Slow warming; only the rest is Steady. 'Usually lasts' now skips stretches of ≤ 2 days and gives no range below 5 stretches. Daily stages were recomputed under the new rule (65 of 1,871 days changed label); stages.json is now v2."})

RULE_CHANGES.append(
    {"日期": "2026-11-13", "锚": "2026-11-13-lpresync", "范围": "发射台矩阵 · 逐日历史", "EN范围": "Launchpad matrix · daily history",
     "原因": "DefiLlama 对新上榜的平台会事后补历史，也会改前几天的数。2026-11-11 Montra、Ascend 上榜当天接口只给 11-09、11-10 两天，第二天补到了 11-05；矩阵只对前 60 名整段重拉，其余平台补不上。",
     "原因EN": "DefiLlama backfills new listings and revises recent days. On 2026-11-11 Montra and Ascend had only Nov 9–10 at listing and were backfilled to Nov 5 the next day; the matrix only re-pulled the top 60, so others never caught up.",
     "内容": "每天对矩阵上显示的所有平台，按 DefiLlama 逐日序列重新同步近 60 天；补出来的天数、改过的数直接替换。汇总趋势、温度和平台页的近期数字可能随之小幅变动。",
     "EN": "Every day, the last 60 days of every platform shown are re-synced from DefiLlama's daily series, replacing backfilled or revised days. Recent totals, the temperature gauge and platform pages may shift slightly."})

RULE_CHANGES.append(
    {"日期": "2026-11-14", "锚": "2026-11-14-corevol", "范围": "核心选币 · 成交额榜与基准篮子", "EN范围": "Core picks · volume board and benchmark",
     "原因": "大叔反馈：一个币的成交额不只是 USDT 现货和 U 本位永续；全市场基准也应该和宏观页「山寨整体」用同一个篮子。上线首日的榜单只算 USDT 现货 + USDT 永续，USDC / USD1 / FDUSD / BTC / 法币计价的现货、USDC 保证金合约、交割合约和币本位合约都没算。",
     "原因EN": "Feedback: a coin's volume is more than USDT spot plus USDT perps, and the benchmark should be the Macro page's altcoin basket. The first version counted only USDT spot and USDT perps.",
     "内容": "成交额 = 币安全部现货交易对（计价币按当天收盘折美元，没有 USDT 对的法币用 BTC 交叉汇率）+ U 本位（USDT、USDC 保证金，永续 + 交割）+ 币本位合约（标的币数 × 收盘），按币汇总。常客 / 新进榜 / 掉榜规则不变，改成贴在每个币后面的标签。等权篮子改读 leg/leg_data.py 的山寨篮子成员（成交额前 50 进、75 出、每月重排）。",
     "EN": "Volume = all Binance spot pairs (converted at the day's close; fiat without a USDT pair via the BTC cross) + USDⓈ-M (USDT and USDC margined, perpetual + delivery) + COIN-M (base volume × close), summed per coin. Regular / entrant / dropped rules unchanged, now shown as tags. The equal-weight basket now reads the Macro page's altcoin basket members."})

RULE_CHANGES.append(
    {"日期": "2026-11-14", "锚": "2026-11-14-corescore", "范围": "核心选币 · 评分与建仓条件", "EN范围": "Core picks · scoring and entry checks",
     "原因": "原型的 0–3 分阈值没有检验过。回测（core/score_backtest.py，38 个代币、2023-03 起每月、标准事先写死）R / C / V / D 和合计分全部未通过；大叔要求没验证的不能拿来打分。",
     "原因EN": "The prototype's 0–3 thresholds were never tested; in the backtest none of R/C/V/D or the total passed.",
     "内容": "立项一轮评分研究（core/research/评分研究立项.md，观测台「评分研究」页签）；研究出结论前页面不打分、不按分数排名，只摆读数与回测结论（分数仍在后台记录，留作样本外检验）。建仓条件判定只用已验证规则（闸门 1/2/3、R4）和流程规则（R1 六问卡）；R2、R3、R6 降为提示。",
     "EN": "Scores and score rankings removed from the page (still logged for out-of-sample tests). The entry verdict counts only verified rules (gates 1/2/3, R4) and the process rule R1; R2, R3 and R6 are info only."})

RULE_CHANGES.append(
    {"日期": "2026-11-15", "锚": "2026-11-15-corefact", "范围": "龙头选币 · 默认观测与事实条件分", "EN范围": "Leader picks · default watch and fact score",
     "原因": "评分研究 M2 / M3 / M3b 三轮检验 10 个预测读数和 R3 全部未通过，没有可用的预测分；大叔要求有一个默认观测列表，避免条件太严最后没东西可看。",
     "原因EN": "No predictive reading passed rounds M2 / M3 / M3b; a default watch list was still needed.",
     "内容": "名单按选币规则 v1 每天生成并冻结；默认观测 = 5 条可核实事实（流动性前 50、月收入 ≥ 100 万美元、收入在涨、持有人分到 ≥ 30%、回购 / 分红已执行）的条件分前 10，满分者额外加入。条件分只表示条件齐备度，不是涨跌预测。",
     "EN": "The list is generated and frozen daily under rules v1; the default watch is the top 10 by a five-fact condition score (full marks added). Condition completeness, not a forecast."})

RULE_CHANGES.append(
    {"日期": "2026-11-15", "锚": "alpha-2026-11-15", "范围": "Alpha 雷达 · 相近历史案例、自动打分、案例指标", "EN范围": "Alpha Radar · analogs, auto scores, case metrics",
     "原因": "上线第二天复核（alpha/review/fable_findings_20261115.md）：多数机会卡的「相近历史案例」只比上了类目和系统自动打的分，27 张里 19 张显示同一组案例，钱包类也显示「和 YFI 100% 相似」；"
             "需求独立性自动打 2 的门槛就是进榜门槛，所有卡都是 2；案例价格按报价自己的日期标，同一天撞两个、另一天空着，覆盖率被算成 80%–93%；Spacemesh 的完全稀释估值比当时流通市值至少高 33 倍。",
     "原因EN": "A day-two review found that most cards' analogs matched only on class and auto scores, the auto D=2 threshold equalled the list threshold, case price dates were mislabeled, and Spacemesh's FDV overstated its market cap by at least 33×.",
     "内容": "相似度不再用系统自动分；玩法一项都没查清时只列同类目案例、给最低–最高范围，不给中位数。需求独立性 D 不自动打分，收入过门槛只记事实。母协议有币的新上架产品研究前进预警观察。"
             "案例价格日期改按当日收盘对齐后重算，主口径改为「首周后一年内最高倍数」；Spacemesh 不算估值；Coin Metrics 口径更名「总供给市值」。团队有已证实不良记录记 -1；「代币经济」更名「解锁与抛压」。"
             "新增发现来源：有币协议收入新起量、手动线索。",
     "EN": "Analog matching ignores auto scores and shows a min–max range; D is not auto-scored; listings under a tokened parent wait on the watchlist; case prices re-aligned to daily closes with the 1-year max from week 1 as the main multiple; "
           "Spacemesh valuation dropped; team with a proven bad record scores −1; two new discovery sources (revenue ramp with token, manual leads)."})


RULE_CHANGES.append(
    {"日期": "2026-12-08", "锚": "2026-12-08-recovery", "范围": "周期图", "EN范围": "Cycle chart", "原因EN": "'Late bear → early bull' is confirmed after the fact; once a close broke the cycle low the bottom had not been confirmed, yet the chart kept the stretch coloured as confirmed.", "原因": "「熊末→牛初」是后置确认的阶段；12-03 收盘跌破本轮最低收盘 58,525 后，说明那段底部并没有确认，图上却仍按「底部已确认」着色。",
     "内容": "宏观页周期图的背景：凡「熊末→牛初」之后被收盘跌破、退回熊市 / 熊底区的那一段，按它之前的状态显示（本轮 8-27 至 12-02 显示为熊底区；2014-07 至 10 月显示为熊市）；最新一天换状态当天就画背景。只改图的显示列，l2_series、解读日志、台账保持当时的判定。",
     "EN": "On the macro-page cycle chart, any 'late bear → early bull' stretch later broken by a close (back to bear / bottom zone) is drawn as the state before it (Aug 27 – Dec 2 shows as bottom zone; Jul – Oct 2014 as bear); a state change on the latest day is drawn that day. Display column only; l2_series, logs and ledgers keep the verdicts of the time."})

RULE_CHANGES.append(
    {"日期": "2026-12-18", "锚": "2026-12-18-core-unified", "范围": "龙头选币 · BTC / SOL / NEAR", "EN范围": "Leader Picks · BTC / SOL / NEAR",
     "原因": "两个币各用一套价格尺：NEAR 页把 2029 情景价（$3.63 / $7 / $15）列成「卖出 1–4」，把情景锚当成挂单价；赔率分母一个用熊底、一个用尾部；SOL 没扣单客户端风险而 NEAR 扣了。统一后同一套规则可以直接给 HYPE、BNB 等新币上架。规则变更，不是价格驱动。",
     "原因EN": "Each coin had its own ruler: the NEAR page listed 2029 scenario prices ($3.63 / $7 / $15) as 'sell 1–4', treating scenario anchors as order prices; odds used different denominators; SOL skipped the single-client haircut that NEAR applied. One rule set now lets new coins (HYPE, BNB …) list by filling a parameter block. A rule change, not a price move.",
     "内容": "下行分母统一为压力底 D = min(β 路径, 比值路径)（BTC 压力底 $38,200，每月冻结）；2029 尾部情景不再做赔率分母；单客户端集中度越过本链共识门槛（SOL 60%、NEAR 2/3）→ 情景价 × 0.875 + R4 结构红（SOL R4 阈值 70 / 55 改为 60 / 33.3）；年化只保留算术 / 几何；区位 Z1–Z5 与执行许可（暂停 / 受限 / 放行）三币通用。NEAR 取消「卖出 1–4」，止盈改挂 EV ÷ 1.25、EV 和过热信号；SOL 决策台锚点：压力底 43.07、弱牛 113.75、EV 203.88，挂单档 60.74 / 54.85 / 50.92，止盈 163.10 / 203.88 + 信号档（Z5 且过热 ≥ 4/6，原先挂在弱牛情景价上）。12-17 收盘下 SOL「已触及第 1–2 档」→「已触及第 1 档」，NEAR「观察区」→「Z2 低估区」。已冻结的历史快照不改。",
     "EN": "Downside denominator is now the stress floor D = min(beta route, ratio route) (BTC stress floor $38,200, frozen monthly); the 2029 tail is no longer an odds denominator; single-client concentration past the chain's consensus threshold (SOL 60%, NEAR 2/3) → scenario prices × 0.875 + R4 structural red (SOL R4 70 / 55 → 60 / 33.3); annualized = arithmetic / geometric only; zones Z1–Z5 and execution permission (paused / limited / open) apply to all three. NEAR drops 'sell 1–4'; take-profit hangs on EV ÷ 1.25, EV and the overheat signal. SOL desk anchors: stress floor 43.07, weak bull 113.75, EV 203.88, bids 60.74 / 54.85 / 50.92, take-profit 163.10 / 203.88 + a signal tier (Z5 and overheat ≥ 4/6; previously hung on the weak-bull price). At the 12-17 close SOL went from 'tiers 1–2 touched' to 'tier 1 touched', NEAR from 'watch zone' to 'Z2 undervalued'. Frozen history is untouched."})
RULE_CHANGES.append(
    {"日期": "2026-12-18", "锚": "2026-12-18-core-unified-11", "范围": "龙头选币 · SOL / NEAR", "EN范围": "Leader Picks · SOL / NEAR",
     "原因": "1.0 的价格轴只画到止盈 2，2029 基准 / 乐观情景和概率在图上看不到，上行空间被砍没了。口径补充，不是价格驱动。",
     "原因EN": "The 1.0 ladder stopped at take-profit 2, hiding the 2029 base / bull scenarios and their probabilities. A rule clarification, not a price move.",
     "内容": "价格轴改对数刻度并加「2029 情景」轨道；止盈改四档各 25%：EV÷1.25、EV、基准情景锚、乐观情景锚（SOL 163.10 / 203.88 / 262.50 / 459.38；NEAR 4.03 / 5.03 / 7.00 / 15.00）；信号档 = Z5 内过热 ≥4/6 → 下一档提前执行；引擎规则：只有高于 EV 的情景锚能进兑现档，弱牛 / 尾部永远不能。压力底、挂单档、区位线不变，历史快照不改。",
     "EN": "Log-scaled ladder plus a 2029 scenario track; take-profit = four tiers of 25%: EV÷1.25, EV, base anchor, bull anchor (SOL 163.10 / 203.88 / 262.50 / 459.38; NEAR 4.03 / 5.03 / 7.00 / 15.00); signal tier = overheat ≥4/6 inside Z5 → next tier early; engine rule: only anchors above EV can be tiers, weak bull / tail never. Stress floor, bids and zone lines unchanged; history untouched."})
