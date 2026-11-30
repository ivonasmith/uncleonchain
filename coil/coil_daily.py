"""变盘预警（Volatility Coil）日更：python3 coil/coil_daily.py
读 涨跌腿同源收盘（leg_data.fetch_all）+ data/l3/l3_series.json（30 天波动、±5% 筹码集中度、L3 亮灯）
→ data/coil/coil_latest.json（当前读数 + 近 180 天走势 + 历史触发明细）
→ data/coil/coil_history.json（样本外记录：每天一行，只追加、不回填）
口径全在 coil_core.py；统计数字（分母、倍数）读 data/coil/coil_backtest.json（coil_backtest.py 手动跑，研究升版才重跑）。
"""
import json
import os
import sys
import datetime as dt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "coil"))
import coil_core as C  # noqa: E402

OUT = os.path.join(ROOT, "data", "coil")
TIER = [("常规波动", "Normal range"), ("波动收窄", "Narrowing"), ("压缩明显", "Compressed"), ("压缩超九成", "Beyond 9 in 10")]
SERIES_DAYS = 180
N_EVENTS = 10


def r(x, k=1):
    return None if x is None else round(x, k)


def main():
    D = C.load_inputs(fetch="--no-fetch" not in sys.argv)
    dates, closes = D["dates"], D["closes"]
    n = len(dates)
    F = C.factors(D)
    S = C.score_series(D, F)
    pct = S["pct"]
    box, amp = C.plan_b(closes, C.BOX_W)
    fwd30 = C.fwd_range(closes, 30)
    s0 = C.FROM_IDX(D, F)

    # 最后一天有读数（集中度最晚沿用 7 天；再缺就不出分数）
    i = n - 1
    lo_i = i - box[i]
    seg = closes[lo_i:i + 1]
    # 和过去已走完的横盘段比：箱体天数连续 ≥7 天算一段，峰值 = 这一段最长到几天
    peaks, s = [], None
    for k in range(n - 1):
        if box[k] >= 7 and s is None:
            s = k
        elif box[k] < 7 and s is not None:
            peaks.append(max(box[s:k]))
            s = None
    longer = sum(1 for p in peaks if box[i] > p)
    t = C.tier(pct[i])
    lamp = C.l3_lamp(D["vol"][i], D["conc"][i])
    conc_date = next((dates[k].isoformat() for k in range(i, max(i - 8, 0), -1)
                      if (json_l3_conc(k, D) is not None)), None)

    # 历史触发：首次进入 ≥75（冷却 30 天）；最高状态 = 触发后 30 天内到过的最高档
    ev = C.events(pct, C.CUTS[1], cool=30, start=s0)
    rows = []
    for e in ev[-N_EVENTS:][::-1]:
        hi = max((pct[k] for k in range(e, min(n, e + 31)) if pct[k] is not None), default=pct[e])
        done = e + 30 < n
        rows.append(dict(date=dates[e].isoformat(), pct=r(pct[e]), max_pct=r(hi), max_tier=C.tier(hi), box_days=box[e], amp=r(amp[e] * 100),
                         vol30=r(D["vol"][e]), conc=r(D["conc"][e]), lamp=C.l3_lamp(D["vol"][e], D["conc"][e]),
                         max_move=r(fwd30[e] * 100) if done else None, ret30=r((closes[e + 30] / closes[e] - 1) * 100) if done else None,
                         done=done))

    series = [dict(d=dates[k].isoformat(), p=r(pct[k]), f1=r(F["f1"][k]), f2=r(F["f2"][k]), box=box[k], conc=r(D["conc"][k], 2),
                   vol=r(D["vol"][k]), c=round(closes[k], 2)) for k in range(n - SERIES_DAYS, n)]

    bt = {}
    try:
        bt = json.load(open(os.path.join(OUT, "coil_backtest.json"), encoding="utf-8"))
    except Exception:  # noqa
        pass
    latest = dict(
        generated=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), asof=dates[i].isoformat(), src=D["src"],
        params=dict(box_w=C.BOX_W, combo=C.COMBO, cuts=list(C.CUTS), min_n=C.MIN_N, vol_th=C.VOL_TH, conc_th=C.CONC_TH,
                    near_vol=C.NEAR_VOL, near_conc=C.NEAR_CONC),
        grade="描述统计",
        score=dict(pct=r(pct[i]), raw=r(S["raw"][i]), tier=t, tier_zh=TIER[t][0] if t is not None else None, tier_en=TIER[t][1] if t is not None else None),
        box=dict(days=box[i], amp=r(amp[i] * 100), lo=round(min(seg), 2), hi=round(max(seg), 2), since=dates[lo_i].isoformat(),
                 close=round(closes[i], 2), pct=r(F["f1"][i]), n_peaks=len(peaks), longer=longer),
        l3=dict(lamp=lamp, vol30=r(D["vol"][i]), conc=r(D["conc"][i]), conc_pct=r(F["f2"][i]), conc_date=conc_date),
        stats=dict(asof=bt.get("asof"), sample_from=bt.get("sample_from"), base_hit15=bt.get("base_hit15"), base30=bt.get("base30"),
                   t75=(bt.get("task3") or {}).get("75"), t90=(bt.get("task3") or {}).get("90"),
                   rho=(bt.get("task2") or {}).get(C.COMBO), lamp=bt.get("lamp"),
                   f1=(bt.get("task2") or {}).get("f1"), f1a=(bt.get("task2") or {}).get("f1A"), c1a=(bt.get("task2") or {}).get("c1A"),
                   task1=bt.get("task1"), corr=bt.get("corr")),
        events=rows, n_events=len(ev), series=series)
    os.makedirs(OUT, exist_ok=True)
    json.dump(latest, open(os.path.join(OUT, "coil_latest.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    hp = os.path.join(OUT, "coil_history.json")
    hist = json.load(open(hp, encoding="utf-8")) if os.path.exists(hp) else []
    if not hist or hist[-1]["date"] < latest["asof"]:
        hist.append(dict(date=latest["asof"], pct=latest["score"]["pct"], tier=t, box_days=box[i], amp=latest["box"]["amp"],
                         vol30=latest["l3"]["vol30"], conc=latest["l3"]["conc"], lamp=lamp, recorded_utc=latest["generated"]))
        json.dump(hist, open(hp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"变盘预警 {latest['asof']}：分位 {latest['score']['pct']} · {latest['score']['tier_zh']} · 横盘 {box[i]} 天 振幅 {latest['box']['amp']}% · L3 {lamp}")


def json_l3_conc(k, D):
    """当天集中度是否是原始读数（不是沿用）：用 l3_series 原值判断。"""
    if not hasattr(json_l3_conc, "raw"):
        l3 = json.load(open(os.path.join(ROOT, "data", "l3", "l3_series.json"), encoding="utf-8"))
        d0 = dt.date.fromisoformat(l3["start"])
        json_l3_conc.raw = {(d0 + dt.timedelta(days=j)).isoformat(): v for j, v in enumerate(l3["series"]["conc"]) if v is not None}
    return json_l3_conc.raw.get(D["dates"][k].isoformat())


if __name__ == "__main__":
    main()
