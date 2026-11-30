"""变盘预警（Volatility Coil）历史回测：任务单《BTC 横盘震荡（方案 A vs B）与变盘压力合成》。

手动跑：python3 coil/coil_backtest.py  → coil/research/回测报告.md（人读）+ data/coil/coil_backtest.json（页面读）
零后视镜：每天只用当天及以前的收盘；分位 = 当天读数在「此前全部日子」里的位置（扩张窗口）。
判定标准写在 coil/research/回测报告.md 头部，跑完不许为了结果改标准。
"""
import json
import math
import os
import sys
import datetime as dt
from statistics import median

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "leg"))
sys.path.insert(0, os.path.join(ROOT, "coil"))
import coil_core as C  # noqa: E402


def q(xs, p):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    k = (len(xs) - 1) * p
    f = math.floor(k)
    c = min(f + 1, len(xs) - 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def rank(xs):
    idx = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(idx):
        j = i
        while j + 1 < len(idx) and xs[idx[j + 1]] == xs[idx[i]]:
            j += 1
        for k in range(i, j + 1):
            r[idx[k]] = (i + j) / 2
        i = j + 1
    return r


def spearman(a, b):
    pr = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    if len(pr) < 30:
        return None, len(pr)
    ra, rb = rank([p[0] for p in pr]), rank([p[1] for p in pr])
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    va = math.sqrt(sum((x - ma) ** 2 for x in ra))
    vb = math.sqrt(sum((y - mb) ** 2 for y in rb))
    return round(cov / (va * vb), 3), len(pr)


def episodes(vals, k):
    """vals 逐日计数；返回 ≥k 的独立段 [(起点 idx, 终点 idx, 峰值)]。"""
    out, s = [], None
    for i, v in enumerate(vals):
        if v is not None and v >= k:
            if s is None:
                s = i
        elif s is not None:
            out.append((s, i - 1, max(vals[s:i])))
            s = None
    if s is not None:
        out.append((s, len(vals) - 1, max(vals[s:])))
    return out


def run_peaks(vals):
    """计数从 0 往上走到重置前的峰值（每段横盘的最终长度，含正在进行的最后一段）。"""
    out = []
    for i, v in enumerate(vals):
        if v is None:
            continue
        nxt = vals[i + 1] if i + 1 < len(vals) else None
        if nxt is None or nxt <= v - 1 and nxt < v:
            if v > 0:
                out.append((i, v))
    return out


def main():
    D = C.load_inputs()
    dates, closes = D["dates"], D["closes"]
    n = len(dates)
    i17 = next(i for i, d in enumerate(dates) if d >= dt.date(2017, 1, 1))
    i22 = next(i for i, d in enumerate(dates) if d >= dt.date(2022, 1, 1))
    rep = []
    say = rep.append

    # ---------- 任务 1 ----------
    A = {tol: C.plan_a(closes, tol) for tol in (0.0, 0.01, 0.02)}
    B = {w: C.plan_b(closes, w)[0] for w in (0.10, 0.12)}
    plans = [("A · 0%", A[0.0]), ("A · 1%", A[0.01]), ("A · 2%", A[0.02]), ("B · 10%", B[0.10]), ("B · 12%", B[0.12])]
    say("## 任务 1 · 横盘口径对比\n")
    say("独立事件 = 计数连续 ≥ k 天的一段算一次（中途不跌回 k 以下）。峰值 = 该段走到的最长天数。\n")
    say("| 口径 | 样本 | ≥7 天 | ≥14 天 | ≥21 天 | 峰值中位（≥7 段） | 峰值九成（≥7 段） | 单日插针假清零 |")
    say("|---|---|---|---|---|---|---|---|")
    t1 = {}
    for nm, v in plans:
        for lab, a0 in (("2017–2026", i17), ("2022–2026", i22)):
            sub = v[a0:]
            e7, e14, e21 = (episodes(sub, k) for k in (7, 14, 21))
            pk = [p for _, _, p in e7]
            # 假清零：计数 ≥7 时清零，且 3 天内收盘又回到旧极值另一侧（= 旧极值仍有效）→ 视为插针
            fake = resets = 0
            if nm.startswith("A"):
                for i in range(a0 + 1, n - 3):
                    if v[i - 1] is not None and v[i - 1] >= 7 and v[i] == 0 and D["state"][i] and D["state"][i - 1] and D["state"][i][:2] == D["state"][i - 1][:2]:
                        resets += 1
                        ref = closes[i - 1 - v[i - 1]]
                        dn = D["state"][i][0] == "down"
                        fake += all((closes[j] > ref) if dn else (closes[j] < ref) for j in range(i + 1, i + 4))
            row = dict(n7=len(e7), n14=len(e14), n21=len(e21), med=q(pk, .5), p90=q(pk, .9), resets=resets, fake=fake)
            t1[f"{nm}|{lab}"] = row
            fk = f"{fake} / {resets}" if nm.startswith("A") else "—"
            say(f"| {nm} | {lab} | {len(e7)} | {len(e14)} | {len(e21)} | {row['med']:.0f} | {row['p90']:.0f} | {fk} |")
    say("\n「假清零」= 已磨 ≥7 天的计数被一根收盘清零，但之后 3 天收盘全回到旧极值内侧（跌腿 = 回到旧低点上方）。\n")

    say("### 最近 60 天逐日读数\n")
    say("| 日期 | 收盘 | 腿 | A 0% | A 1% | A 2% | B 10% | B 10% 区间振幅 | B 12% |")
    say("|---|---|---|---|---|---|---|---|---|")
    _, bamp = C.plan_b(closes, 0.10)
    for i in range(n - 60, n):
        st = D["state"][i]
        say(f"| {dates[i]} | {closes[i]:,.0f} | {('涨' if st[0] == 'up' else '跌') if st else '—'} | {A[0.0][i]} | {A[0.01][i]} | {A[0.02][i]} | {B[0.10][i]} | {bamp[i]*100:.1f}% | {B[0.12][i]} |")

    # ---------- 任务 2 ----------
    FA = C.factors(D, plan="A")
    F = C.factors(D, plan="B")
    f1a, f1, f2, f3, fl = FA["f1"], F["f1"], F["f2"], F["f3"], F["fleg"]
    s0 = C.FROM_IDX(D, F)
    say("\n## 任务 2 · 相关性与合成\n")
    say("F1A = 方案 A（1% 容差）天数的历史分位；F1B = 方案 B（10% 箱体）天数的历史分位；F2 = ±5% 筹码集中度分位；F3 = 30 天年化波动反向分位；Fleg = 当前腿天数分位。"
        "分位一律是扩张窗口（当天在此前全部日子里的位置，至少 365 天），零后视镜。\n")
    corr = {}
    names = [("F1A", f1a), ("F1B", f1), ("F2", f2), ("F3", f3), ("Fleg", fl)]
    say("| | " + " | ".join(k for k, _ in names) + " |")
    say("|---" * (len(names) + 1) + "|")
    for a_, va in names:
        cells = []
        for b_, vb in names:
            r, m = spearman(va[s0:], vb[s0:])
            corr[f"{a_}|{b_}"] = r
            cells.append(f"{r:+.2f}" if r is not None else "—")
        say(f"| {a_} | " + " | ".join(cells) + " |")
    say(f"\n样本：{dates[s0]} 起（筹码集中度 2012 年起有读数，先攒 365 天再出分位）。\n")

    fwd14 = C.fwd_range(closes, 14)
    fwd30 = C.fwd_range(closes, 30)
    # 年代基准：同一天前后各 365 天所有日子的 30 天波幅中位（只用于评估，不进读数）——BTC 早年整体波动大，直接比绝对幅度会被年代混淆
    eb = [None] * n
    for i in range(s0, n - 30):
        w = [x for x in fwd30[max(s0, i - 365):min(n - 30, i + 365)] if x is not None]
        eb[i] = median(w)
    rel = [fwd30[i] / eb[i] if eb[i] else None for i in range(n)]
    combos = {
        "c1A": ("组合 1（方案 A）· 0.5 F1A + 0.5 F2", lambda i: C.wavg([(f1a[i], .5), (f2[i], .5)])),
        "c1": ("组合 1（方案 B）· 0.5 F1B + 0.5 F2", lambda i: C.wavg([(f1[i], .5), (f2[i], .5)])),
        "c2": ("组合 2（方案 B）· 0.4 F1B + 0.4 F2 + 0.2 F3", lambda i: C.wavg([(f1[i], .4), (f2[i], .4), (f3[i], .2)])),
        "c1l": ("对照 · 组合 1（B）× 0.9 + 0.1 Fleg", lambda i: C.wavg([(f1[i], .45), (f2[i], .45), (fl[i], .1)])),
        "f1A": ("单因子 · F1A", lambda i: f1a[i]),
        "f1": ("单因子 · F1B", lambda i: f1[i]),
        "f2": ("单因子 · F2", lambda i: f2[i]),
        "f3": ("单因子 · F3", lambda i: f3[i]),
    }
    say("### 预测力：分位 vs 之后 30 天最大单边波幅\n")
    say("最大单边波幅 = 之后 30 天内收盘相对今天的最大涨幅、最大跌幅取绝对值大的。「年代调整倍数」= 当天波幅 ÷ 前后一年所有日子的波幅中位（1.00 = 和同年代普通日子一样）。\n")
    say("| 合成 | Spearman 全段 | 2014–2016 | 2017–2021 | 2022–2026 | 分位 ≥75 年代调整倍数 | 分位 ≥90 年代调整倍数 |")
    say("|---|---|---|---|---|---|---|")
    t2 = {}
    for key, (nm, fn) in combos.items():
        raw = [fn(i) if i >= s0 else None for i in range(n)]
        pct = C.expanding_pct(raw)
        r_all = spearman(pct[s0:n - 30], rel[s0:n - 30])[0]
        r_0 = spearman(pct[s0:i17], rel[s0:i17])[0]
        r_a = spearman(pct[i17:i22], rel[i17:i22])[0]
        r_b = spearman(pct[i22:n - 30], rel[i22:n - 30])[0]
        m75 = median([rel[i] for i in range(s0, n - 30) if pct[i] is not None and pct[i] >= 75])
        m90 = median([rel[i] for i in range(s0, n - 30) if pct[i] is not None and pct[i] >= 90])
        t2[key] = dict(name=nm, rho=r_all, rho_1416=r_0, rho_1721=r_a, rho_2226=r_b, rel75=m75, rel90=m90)
        say(f"| {nm} | {r_all:+.3f} | {r_0:+.3f} | {r_a:+.3f} | {r_b:+.3f} | {m75:.2f}× | {m90:.2f}× |")
    lamp_i = [i for i in range(s0, n - 30) if D["warn"][i] == 1]
    lamp = dict(days=len(lamp_i), med30=median([fwd30[i] for i in lamp_i]), rel=median([rel[i] for i in lamp_i]),
                hit15=sum(1 for i in lamp_i if fwd30[i] >= .15) / len(lamp_i))
    say(f"\n对照：L3 大波动预警亮灯的日子（{lamp['days']} 天）之后 30 天波幅中位 {lamp['med30']*100:.1f}%，年代调整倍数 {lamp['rel']:.2f}×。\n")

    # ---------- 任务 3 ----------
    say("\n## 任务 3 · 四档阈值与公开对账（组合 1 · 方案 B）\n")
    S = C.score_series(D, F)
    pct = S["pct"]
    base30 = median([x for x in fwd30[s0:n - 30] if x is not None])
    base14 = median([x for x in fwd14[s0:n - 14] if x is not None])
    base_hit = sum(1 for x in fwd30[s0:n - 30] if x >= .15) / len(fwd30[s0:n - 30])
    base_hit14 = sum(1 for x in fwd14[s0:n - 14] if x >= .15) / len(fwd14[s0:n - 14])
    say(f"基准（{dates[s0]} 起全部日子）：14 天最大单边波幅中位 {base14*100:.1f}%，30 天 {base30*100:.1f}%；之后 14 天出现 ≥15% 单边 {base_hit14*100:.0f}%，30 天 {base_hit*100:.0f}%。\n")
    t3 = {}
    say("| 档位 | 独立事件（冷却 30 天） | 14 天 ≥15% | 30 天 ≥15% | 30 天波幅中位 | ÷ 全样本基准 | 年代调整倍数 | 30 天收涨 : 收跌 |")
    say("|---|---|---|---|---|---|---|---|")
    for lv, th in (("≥75", 75), ("≥90", 90)):
        ev = C.events(pct, th, cool=30, start=s0)
        done = [i for i in ev if i + 30 < n]
        h14 = sum(1 for i in done if fwd14[i] >= .15)
        h30 = sum(1 for i in done if fwd30[i] >= .15)
        md = median([fwd30[i] for i in done])
        mr = median([rel[i] for i in done if rel[i] is not None])
        up = sum(1 for i in done if closes[i + 30] > closes[i])
        t3[th] = dict(n=len(ev), n_done=len(done), h14=h14, h30=h30, med30=md, ratio=md / base30, rel=mr, up=up, dn=len(done) - up,
                      oos=[dict(era=e, **C.era_stats(done, fwd30, closes, dates, e),
                                rel=(median([rel[i] for i in done if rel[i] is not None and int(e[:4]) <= dates[i].year <= int(e[5:])]) if any(int(e[:4]) <= dates[i].year <= int(e[5:]) for i in done) else None))
                           for e in ("2014-2016", "2017-2021", "2022-2026")])
        say(f"| {lv} | {len(ev)}（满 30 天 {len(done)}） | {h14} / {len(done)} | {h30} / {len(done)} | {md*100:.1f}% | {md/base30:.2f}× | {mr:.2f}× | {up} : {len(done)-up} |")
    say("\n分年代（样本外稳定性）：\n")
    say("| 档位 | 年代 | 事件 | 30 天 ≥15% | 波幅中位 | 年代调整倍数 | 收涨 : 收跌 |")
    say("|---|---|---|---|---|---|---|")
    for th, r in t3.items():
        for o in r["oos"]:
            md = f"{o['med']*100:.1f}%" if o["med"] is not None else "—"
            rr = f"{o['rel']:.2f}×" if o.get("rel") is not None else "—"
            say(f"| ≥{th} | {o['era']} | {o['n']} | {o['h30']} / {o['n']} | {md} | {rr} | {o['up']} : {o['n']-o['up']} |")

    out = dict(generated=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), asof=dates[-1].isoformat(), sample_from=dates[s0].isoformat(),
               win_tol=C.WIN_TOL, box_w=C.BOX_W, plan="B", base_hit14=base_hit14, combo=C.COMBO, task1=t1, task2=t2, corr=corr, base14=base14, base30=base30, base_hit15=base_hit,
               task3={str(k): v for k, v in t3.items()}, lamp=lamp)
    os.makedirs(os.path.join(ROOT, "data", "coil"), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, "data", "coil", "coil_backtest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n".join(rep))


if __name__ == "__main__":
    main()
