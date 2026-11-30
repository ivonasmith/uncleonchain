"""变盘预警（Volatility Coil）口径的唯一实现：回测（coil_backtest.py）和日更（coil_daily.py）都调这里。

横盘 = 方案 B（独立滚动 10% 箱体天数，BOX_W）；方案 A（极值后驻留天数）只在回测里做对照。
合成 = COMBO（回测选定，见 coil/research/回测报告.md）。分位一律是扩张窗口：当天读数在此前全部日子里的位置，零后视镜。
改口径先改研究报告、重跑回测，再改这里。
"""
import bisect
import json
import os
import sys
import datetime as dt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "leg"))
import leg_data as L  # noqa: E402

THR = L.THR          # 涨跌腿反转确认 10%（和涨跌腿卡同一套）
WIN_TOL = 0.01       # 方案 A（对照）防毛刺容差：跌腿收盘跌破原低点不超过 1% 不清零（涨腿对称）
BOX_W = 0.10         # 方案 B（上线口径）：截至当天最长连续多少天收盘振幅 (最高 − 最低) / 最低 ≤ 10%
COMBO = "c1"         # 0.5 × F1（横盘时间分位）+ 0.5 × F2（±5% 筹码集中度分位）
MIN_N = 365          # 分位至少要有 365 个历史日子
CUTS = (50, 75, 90)  # 常规波动 / 准备蓄力 / 变盘在即 / 一触即发
VOL_TH, CONC_TH = 40.0, 12.0   # L3 大波动预警亮灯线（l3_daily.py 同值）
NEAR_VOL, NEAR_CONC = 45.0, 10.0   # 「接近亮灯」：两条里一条已满足、另一条在这个范围内


def load_inputs(fetch=True):
    """收盘 = 涨跌腿同一份（Coin Metrics 早期 + 币安 BTCUSDT 已收盘日线）；取不到退回 l3_series 的 Coin Metrics 收盘。"""
    l3 = json.load(open(os.path.join(ROOT, "data", "l3", "l3_series.json"), encoding="utf-8"))
    l3d0 = dt.date.fromisoformat(l3["start"])
    ser = l3["series"]
    src = "leg"
    try:
        if not fetch:
            raise RuntimeError("no fetch")
        dates, closes, _ = L.fetch_all()
    except Exception as e:  # noqa
        print(f"⚠ 涨跌腿收盘取数失败（{e}），改用 l3_series 收盘", file=sys.stderr)
        dates = [l3d0 + dt.timedelta(days=k) for k in range(len(ser["price"]))]
        closes = list(ser["price"])
        keep = [(d, c) for d, c in zip(dates, closes) if c]
        dates, closes = [k[0] for k in keep], [k[1] for k in keep]
        src = "l3"
    # 日线必须连续
    for a, b in zip(dates, dates[1:]):
        if (b - a).days != 1:
            raise RuntimeError(f"日线不连续：{a} → {b}")

    def align(key, ffill=0):
        v = ser.get(key) or []
        out, last, age = [], None, 99
        for d in dates:
            k = (d - l3d0).days
            x = v[k] if 0 <= k < len(v) else None
            if x is not None:
                last, age = x, 0
            else:
                age += 1
            out.append(x if x is not None else (last if age <= ffill else None))
        return out
    conc = align("conc", ffill=7)          # 种子每周一张：一周内沿用最近一张（和 l3_daily.build 同一规则）
    vol = align("vol30", ffill=3)          # L3 比收盘晚一天出：最多沿用 3 天
    warn = align("warn", ffill=0)
    state = L.daily_state(closes, THR)
    return dict(dates=dates, closes=closes, conc=conc, vol=vol, warn=warn, state=state, src=src)


def plan_a(closes, tol, detail=False):
    """方案 A：当前腿内，自最近一次创出极值以来的天数；收盘越过原极值不超过 tol 不清零。换腿当天归零。"""
    st = L.daily_state(closes, THR)
    n = len(closes)
    out = [None] * n
    ref_of = [None] * n
    prev = None
    ref_i = None
    for i in range(n):
        s = st[i]
        if s is None:
            continue
        mode, st_i, ext_i = s
        if prev is None or (mode, st_i) != prev:
            ref_i = ext_i
        else:
            c, ref = closes[i], closes[ref_i]
            if (mode == "down" and c < ref * (1 - tol) - 1e-9) or (mode == "up" and c > ref * (1 + tol) + 1e-9):
                ref_i = i
        prev = (mode, st_i)
        out[i] = i - ref_i
        ref_of[i] = ref_i
    return (out, ref_of) if detail else out


def plan_b(closes, w):
    """方案 B：截至当天，最长连续多少天收盘满足 (最高 − 最低) / 最低 ≤ w。返回 (天数, 振幅)。天数按间隔算（区间首日 = 第 0 天）。"""
    n = len(closes)
    days, amp = [None] * n, [None] * n
    for i in range(n):
        mx = mn = closes[i]
        j = i
        while j - 1 >= 0:
            c = closes[j - 1]
            nmx, nmn = max(mx, c), min(mn, c)
            if nmx / nmn - 1 > w + 1e-12:
                break
            mx, mn, j = nmx, nmn, j - 1
        days[i], amp[i] = i - j, mx / mn - 1
    return days, amp


def expanding_pct(vals, min_n=MIN_N):
    """当天读数在此前全部有读数的日子里的分位（0–100，并列算一半）。"""
    seen, out = [], []
    for v in vals:
        if v is None:
            out.append(None)
            continue
        m = len(seen)
        if m >= min_n:
            lo = bisect.bisect_left(seen, v)
            hi = bisect.bisect_right(seen, v)
            out.append(100.0 * (lo + 0.5 * (hi - lo)) / m)
        else:
            out.append(None)
        bisect.insort(seen, v)
    return out


def wavg(pairs):
    if any(v is None for v, _ in pairs):
        return None
    return sum(v * w for v, w in pairs) / sum(w for _, w in pairs)


def factors(D, plan="B"):
    a = plan_b(D["closes"], BOX_W)[0] if plan == "B" else plan_a(D["closes"], WIN_TOL)
    f1 = expanding_pct(a)
    f2 = expanding_pct(D["conc"])
    f3 = [None if p is None else 100 - p for p in expanding_pct(D["vol"])]
    legd = [None if s is None else i - s[1] for i, s in enumerate(D["state"])]
    fleg = expanding_pct(legd)
    return dict(a=a, f1=f1, f2=f2, f3=f3, fleg=fleg, legd=legd)


def raw_score(F, i, combo=COMBO):
    if combo == "c1":
        return wavg([(F["f1"][i], .5), (F["f2"][i], .5)])
    if combo == "c2":
        return wavg([(F["f1"][i], .4), (F["f2"][i], .4), (F["f3"][i], .2)])
    raise ValueError(combo)


def score_series(D, F, combo=COMBO):
    raw = [raw_score(F, i, combo) for i in range(len(D["dates"]))]
    return dict(raw=raw, pct=expanding_pct(raw))


def FROM_IDX(D, F=None):
    """回测起点：三个因子分位都有读数、合成分数也有分位的第一天。"""
    F = F or factors(D)
    S = score_series(D, F)
    return next(i for i, v in enumerate(S["pct"]) if v is not None and F["f3"][i] is not None)


def fwd_range(closes, h):
    """之后 h 天内收盘相对今天的最大单边波幅（最大涨幅、最大跌幅取绝对值大的）。"""
    n = len(closes)
    out = [None] * n
    for i in range(n - h):
        c = closes[i]
        w = closes[i + 1:i + h + 1]
        out[i] = max(max(w) / c - 1, 1 - min(w) / c)
    return out


def events(pct, th, cool=30, start=0):
    """独立触发：当天分位 ≥ th、前一天 < th，且离上一次触发超过 cool 天。"""
    ev, last = [], None
    for i in range(max(start, 1), len(pct)):
        v, p = pct[i], pct[i - 1]
        if v is not None and v >= th and (p is None or p < th) and (last is None or i - last > cool):
            ev.append(i)
            last = i
    return ev


def era_stats(idx, fwd, closes, dates, era):
    a, b = (int(x) for x in era.split("-"))
    sel = [i for i in idx if a <= dates[i].year <= b]
    xs = sorted(fwd[i] for i in sel)
    return dict(n=len(sel), h30=sum(1 for i in sel if fwd[i] >= .15),
                med=(xs[len(xs) // 2] if len(xs) % 2 else (xs[len(xs) // 2 - 1] + xs[len(xs) // 2]) / 2) if xs else None,
                up=sum(1 for i in sel if closes[i + 30] > closes[i]))


def tier(p):
    if p is None:
        return None
    return 0 if p < CUTS[0] else 1 if p < CUTS[1] else 2 if p < CUTS[2] else 3


def l3_lamp(vol, conc):
    """L3 大波动预警：on / near / off。"""
    if vol is None or conc is None:
        return None
    if vol < VOL_TH and conc >= CONC_TH:
        return "on"
    if (vol < VOL_TH and conc >= NEAR_CONC) or (conc >= CONC_TH and vol < NEAR_VOL):
        return "near"
    return "off"
