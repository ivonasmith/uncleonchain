#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发射台日更 · 拉日度序列
口径：全部用手续费(fees)，UTC 日聚合，剔除今天那根不完整的点。
产出 日度数据.json（每次全量重拉，DefiLlama 事后修订的历史值会自动跟上）

⚠️ slug ≠ module，只能用 slug。
⚠️ https://api.llama.fi/overview/launchpads 返回 500，不存在，别调。
"""
import datetime as dt
from concurrent.futures import ThreadPoolExecutor
from common import get, day, today_utc, shift, save, load, groups

FOCUS = {
    "pump.fun": ("pump.fun", "Solana"),
    "pons-v1":  ("Pons V1", "Robinhood Chain"),
    "pons-v2":  ("Pons V2", "Robinhood Chain"),
    "pons-v3":  ("PONS(V3)", "Robinhood Chain"),
    # 2026-09-26 新增。⚠️ DefiLlama 对 stonkfun 的 fees 只记平台自己那份（=revenue），
    # 与 pump.fun 的 fees（含创作者费）不同口径，横向比较一律用 revenue。
    "stonkfun": ("StonkFun", "Solana"),
    "flap-sh":  ("Flap sh", "BSC + X Layer + Monad + RH"),
}
# 合并平台（config/launchpad_groups.json）的成员都要进深度追踪，新增版本只改配置
for _g, _gi in groups().items():
    for _m in _gi["成员"]:
        if _m not in FOCUS:
            FOCUS[_m] = (f"{_gi['名称']} {_m.rsplit('-', 1)[-1].upper()}", (FOCUS.get(_g) or ("", ""))[1])
# 发射台矩阵逐日历史从这天起保留（pump.fun 上线后的赛道全程），给网站的全网手续费汇总趋势图用
HIST_START = "2024-01-01"
# 已知返回 400，别重试
BAD = {"jup-studio", "bigpump", "seiyan-fun", "moonshot", "vectorfun", "daos.fun",
       "pools-trade", "ansem-io", "americafun", "user-fun"}


def series(slug, dtype):
    """返回 {YYYY-MM-DD: 美元}，已剔除今天；接口失败返回 None（区别于"真的是 0"）"""
    try:
        d = get(f"https://api.llama.fi/summary/fees/{slug}?dataType={dtype}", tries=3)
    except Exception:
        return None
    today = today_utc()
    out = {}
    for t, v in (d.get("totalDataChart") or []):
        k = day(t)
        if k >= today:            # 当天不完整，剔掉
            continue
        out[k] = out.get(k, 0) + (v or 0)
    return out


def main():
    expected = shift(today_utc(), -1)          # 应该拿到的最后一个完整日
    ov = get("https://api.llama.fi/overview/fees"
             "?excludeTotalDataChart=true&excludeTotalDataChartBreakdown=true")
    lp = [p for p in ov["protocols"] if p.get("category") == "Launchpad"]
    lp.sort(key=lambda p: p.get("total30d") or 0, reverse=True)
    top60 = [p["slug"] for p in lp[:60] if p.get("slug") and p["slug"] not in BAD]

    # 矩阵上会显示的协议（30 日 ≥ $1,000 或当日 ≥ $100）也拉逐日序列，只用来判断「最后一天是哪天」：
    # DefiLlama 汇总接口的 total24h 对还没出昨天数的协议给的是它最后一天的值（2026-11-06 核实 stonkfun），要标「沿用」
    shown = [p["slug"] for p in lp if p.get("slug") and p["slug"] not in BAD
             and ((p.get("total30d") or 0) >= 1000 or (p.get("total24h") or 0) >= 100)]
    GR = groups()                                        # 同一平台的多个版本（config/launchpad_groups.json）：成员都要拉
    members = {m for g in GR.values() for m in g["成员"]}
    jobs = [(s, "dailyFees") for s in set(top60) | set(FOCUS) | set(shown) | members]
    jobs += [(s, "dailyRevenue") for s in FOCUS]
    with ThreadPoolExecutor(max_workers=8) as ex:      # 8 线程对 DefiLlama 没有限流问题
        res = dict(zip(jobs, ex.map(lambda j: series(*j), jobs)))

    # 赛道当日总量 = Top60 加总（尾部未计入，实际总量略高）
    total = {}
    for s in top60:
        for k, v in (res.get((s, "dailyFees")) or {}).items():
            total[k] = total.get(k, 0) + v

    # 分母覆盖检查：前一天有数、目标日没数的协议（DefiLlama 延迟）会让份额虚高
    prev = shift(expected, -1)
    missing = []
    for s in top60:
        m = res.get((s, "dailyFees")) or {}
        if prev in m and expected not in m and m[prev] > 0:
            missing.append({"slug": s, "前一日手续费": m[prev]})
    miss_share = (sum(x["前一日手续费"] for x in missing) / total[prev]) if total.get(prev) else 0

    data = {
        "生成时间UTC": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "口径": "手续费(fees)，UTC 日聚合，已剔除当天不完整点；赛道总量为 Top60 加总，尾部未计入",
        "期望最后一天": expected,
        "赛道Top60日总量": total,
        "赛道分母缺失": {"日期": expected, "缺失协议": missing, "缺失占前一日总量": miss_share},
        "平台": {},
        "接口失败": [f"{s}:{t}" for (s, t), v in res.items() if v is None and s in FOCUS],
    }
    for slug, (name, chain) in FOCUS.items():
        fees = res.get((slug, "dailyFees")) or {}
        data["平台"][slug] = {
            "名称": name, "链": chain,
            "fees": fees,
            "revenue": res.get((slug, "dailyRevenue")) or {},
            "累计": next((p.get("totalAllTime") for p in lp if p["slug"] == slug), None),
            "最后一天": max(fees) if fees else None,
            "延迟": (max(fees) if fees else "") < expected,
        }
    data["Top60数量"] = len(top60)
    data["Launchpad协议总数"] = len(lp)

    # 发射台矩阵（网站用）：DefiLlama Launchpad 类目全部协议的当日 / 7 日 / 30 日与分链拆分，外加逐日历史
    # （Top60 用上面已经拉到的逐日序列回填到 HIST_START，其余协议从今天起逐日攒），给网站的跨链排行 + 汇总趋势 + 生态切流用
    snap = []
    for p in lp:
        if not p.get("slug"):
            continue
        m = res.get((p["slug"], "dailyFees"))
        last = max((k for k, v in (m or {}).items() if v is not None), default=None) if m else None
        snap.append({"数据日": last,
                     # True = DefiLlama 还没出 expected 这天，「当日」是沿用它最后一天（last）的值；None = 没拉序列 / 拉失败，判断不了
                     "沿用": (last < expected) if (m and last) else None,"slug": p["slug"], "名称": p.get("displayName") or p.get("name"), "链": p.get("chains") or [],
                     "当日": p.get("total24h"), "前日": p.get("total48hto24h"), "7日": p.get("total7d"),
                     "上7日": p.get("total14dto7d"), "30日": p.get("total30d"), "上30日": p.get("total60dto30d"),
                     "累计": p.get("totalAllTime"), "日环比": p.get("change_1d"),
                     "分链当日": {k: sum(v.values()) for k, v in (p.get("breakdown24h") or {}).items()},
                     "分链30日": {k: sum(v.values()) for k, v in (p.get("breakdown30d") or {}).items()},
                     "logo": p.get("logo"), "母协议": p.get("parentProtocol")})
    M = load("发射台矩阵.json", {}) or {}
    hist = M.get("历史", {})
    for s in top60:
        for k, v in (res.get((s, "dailyFees")) or {}).items():
            if k >= HIST_START and v:
                hist.setdefault(k, {})[s] = v
    # 矩阵上显示的平台：近 60 天按逐日序列重新同步。DefiLlama 对新上榜平台会事后补历史（2026-11-11 Montra / Ascend 上榜当天只给 2 天，
    # 第二天补到 11-05），也会改前几天的数；不在 Top60 的平台以前补不上
    resync = 0
    for s in shown:
        for k, v in (res.get((s, "dailyFees")) or {}).items():
            if k >= shift(expected, -60) and k >= HIST_START and v and hist.get(k, {}).get(s) != v:
                hist.setdefault(k, {})[s] = v
                resync += 1
    print(f"  矩阵历史：近 60 天按逐日序列同步 {resync} 格")
    hist.setdefault(expected, {})
    carried = M.get("沿用") or {}           # {日期: {slug: 实际沿用的那天}}：历史里哪些格子是拿最后一天的值顶上的
    for d_, cs in carried.items():          # 合并平台的沿用标记每次按成员重算，旧标记（含主 slug 上上次合并写的）先清掉
        for g_, gi_ in GR.items():
            for m_ in gi_["成员"]:
                cs.pop(m_, None)
    for x in snap:
        if x["当日"] is None or (x["30日"] or 0) < 1000:
            continue
        if x["沿用"]:                       # 序列里没有 expected：这一格只能是沿用值（之前的运行可能已经写过），一律打标
            hist[expected][x["slug"]] = x["当日"]
            carried.setdefault(expected, {})[x["slug"]] = x["数据日"]
        elif x["slug"] not in hist[expected]:
            hist[expected][x["slug"]] = x["当日"]
    # 之前沿用过的格子：DefiLlama 补出真实值后换成真实值，并去掉标记
    for d in list(carried):
        for s_ in list(carried[d]):
            m = res.get((s_, "dailyFees")) or {}
            if d in m:
                if m[d]:
                    hist.setdefault(d, {})[s_] = m[d]
                else:
                    hist.get(d, {}).pop(s_, None)
                del carried[d][s_]
        if not carried[d] or d < shift(expected, -60):
            del carried[d]
    # 同一平台多版本合并（Pons V1/V2/V3，config/launchpad_groups.json）。
    # 原则：每个版本、每个 UTC 日的手续费原始值单独存（成员原始），合计每次从原始值整段重算，绝不从已合并的格子反读；
    # 成员接口失败 → 保留上次存的原始值；成员最后一天还没出数 → 沿用它最后一天的值并带日期标记（沿用成员值），DefiLlama 补出真值后自动换掉。
    RAW = M.get("成员原始") or {}                 # {成员: {日: 手续费}}
    CV = M.get("沿用成员值") or {}                # {日: {成员: {"值": .., "数据日": ..}}}
    GINFO = {}                                    # {主slug: {complete, 沿用: {成员: 数据日}}} 给下面汇总表用
    for g, gi in GR.items():
        ms = gi["成员"]
        for m in ms:
            sm = res.get((m, "dailyFees"))
            if sm is not None:                    # 整段替换：DefiLlama 事后修订（含改成 0、删点）都跟上；None（接口失败）保留上次
                RAW[m] = {k: v for k, v in sm.items() if k >= HIST_START}
        for d_ in list(CV):
            for m in list(CV[d_]):
                if m in ms and d_ in (RAW.get(m) or {}):
                    del CV[d_][m]
            if not CV[d_] or d_ < shift(expected, -60):
                del CV[d_]
        for m in ms:                              # 最后一天缺数的成员：沿用其最后一天（3 天内；更久没数的当已停发，不沿用）
            r = RAW.get(m) or {}
            if r and expected not in r:
                ld = max(r)
                if ld >= shift(expected, -3):
                    CV.setdefault(expected, {})[m] = {"值": r[ld], "数据日": ld}

        def val(m, k, RAW=RAW, CV=CV):
            r = RAW.get(m) or {}
            if k in r:
                return r[k] or 0
            c = (CV.get(k) or {}).get(m)
            return c["值"] if c else 0

        complete = all(m in RAW for m in ms)      # 有成员从没拿到过原始值（首次就失败）：不重算，保留已有的合并格
        if complete:
            days_ = set(k for m in ms for k in RAW[m]) | set(CV)
            for k in days_:
                tot = sum(val(m, k) for m in ms)
                if tot > 0:
                    hist.setdefault(k, {})[g] = tot
                else:
                    hist.get(k, {}).pop(g, None)
            for k, row in hist.items():
                if k not in days_:
                    row.pop(g, None)
        for k, row in hist.items():
            for m in ms:
                if m != g:
                    row.pop(m, None)
        for cs in carried.values():               # 成员级的沿用标记（上面逐平台那一轮写的）清掉，只留合并后的主 slug 标记
            for m in ms:
                cs.pop(m, None)
        cm = {m: v["数据日"] for d_, row in CV.items() if d_ == expected for m, v in row.items() if m in ms}
        for d_, row in CV.items():
            hit = [v["数据日"] for m, v in row.items() if m in ms]
            if hit:
                carried.setdefault(d_, {})[g] = min(hit)
        GINFO[g] = {"complete": complete, "沿用": cm, "val": val}
    carried = {d_: cs for d_, cs in carried.items() if cs}
    hist = {k: hist[k] for k in sorted(hist) if k >= HIST_START}
    # 新上榜：DefiLlama Launchpad 类目里第一次出现的协议记下日期（2026-11-06 起）。
    # 第一次跑时名单里已有的都记成「基线」，不算新上榜；之后每天新冒出来的才算。
    first = M.get("首次出现")
    if first is None:
        # 基线：有逐日序列的，用「第一天有手续费」当出现日（近 60 天内的才当新上榜，否则记基线）
        first = {}
        for x in snap:
            m = res.get((x["slug"], "dailyFees")) or {}
            d0 = min((k for k, v in m.items() if v), default=None)
            first[x["slug"]] = d0 if d0 and d0 >= shift(expected, -60) else "基线"
    for x in snap:
        first.setdefault(x["slug"], expected)
    # 汇总表同样合并。当日 / 前日 / 7 日 / 30 日一律从合并后的逐日历史按 UTC 日对齐求和（不再加各版本的 total24h：
    # DefiLlama 汇总接口的「当日」可能比逐日序列多一天，成员之间日期会错开）；累计 = 各版本累计加总。
    for g, gi in GR.items():
        ms = gi["成员"]
        sm_ = [x for x in snap if x["slug"] in ms]
        if not sm_:
            continue
        base = dict(next((x for x in sm_ if x["slug"] == g), sm_[0]))
        gx = GINFO[g]
        cums = [x["累计"] for x in sm_ if x.get("累计") is not None]
        base["累计"] = sum(cums) if cums else None
        hv = lambda k, g=g: (hist.get(k) or {}).get(g, 0)
        rng = lambda n, off, hv=hv: sum(hv(shift(expected, -(off + i))) for i in range(n))
        if gx["complete"]:
            base["当日"], base["前日"] = hv(expected), hv(shift(expected, -1))
            base["7日"], base["上7日"] = rng(7, 0), rng(7, 7)
            base["30日"], base["上30日"] = rng(30, 0), rng(30, 30)
        else:                                          # 兜底：拿不到成员原始值时退回各版本汇总值加总
            for f in ("当日", "前日", "7日", "上7日", "30日", "上30日"):
                vs = [x[f] for x in sm_ if x.get(f) is not None]
                base[f] = sum(vs) if vs else None
        base["日环比"] = round((base["当日"] / base["前日"] - 1) * 100, 2) if base["当日"] is not None and base.get("前日") else None
        chains = list(dict.fromkeys(c for x in sm_ for c in x["链"]))
        for f, key in (("分链当日", "当日"), ("分链30日", "30日")):
            if len(chains) == 1 and base.get(key) is not None:
                ck = next(iter(set(c for x in sm_ for c in (x.get(f) or {})) or {chains[0]}))
                base[f] = {ck: base[key]}
            else:
                agg = {}
                for x in sm_:
                    for c, v in (x.get(f) or {}).items():
                        agg[c] = agg.get(c, 0) + v
                base[f] = agg
        base["slug"], base["名称"], base["链"] = g, gi["名称"] or base["名称"], chains
        carried_m = gx["沿用"]
        base["沿用"] = True if carried_m else (False if gx["complete"] else None)
        base["数据日"] = min(carried_m.values()) if carried_m else expected
        base["成员"] = {m: {"当日": gx["val"](m, expected), "数据日": carried_m.get(m, expected if expected in (RAW.get(m) or {}) else None), "沿用": m in carried_m} for m in ms}
        firsts = [first.get(x["slug"]) for x in sm_ if first.get(x["slug"])]
        first[g] = "基线" if "基线" in firsts else (min(firsts) if firsts else expected)
        snap = [x for x in snap if x["slug"] not in ms] + [base]
        for m in ms:
            if m != g:
                first.pop(m, None)
    snap.sort(key=lambda x: x.get("30日") or 0, reverse=True)
    for x in snap:
        x["首次出现"] = first.get(x["slug"])
    save("发射台矩阵.json", {"日期": expected, "生成时间UTC": data["生成时间UTC"], "协议": snap, "历史": hist,
                         "沿用": dict(sorted(carried.items())), "首次出现": dict(sorted(first.items())),
                         "成员原始": RAW, "沿用成员值": dict(sorted(CV.items()))})

    out = save("日度数据.json", data)
    print("写入", out, "期望最后一天", expected)
    for slug in FOCUS:
        p = data["平台"][slug]
        print(f"  {FOCUS[slug][0]:10s} 天数 {len(p['fees']):4d}  最后一天 {p['最后一天']}"
              + ("  ⚠️ 延迟" if p["延迟"] else ""))
    print("  赛道总量天数", len(total), " Top60", len(top60), " 全类目", len(lp),
          f" 分母缺失 {len(missing)} 家 占 {miss_share:.1%}")


if __name__ == "__main__":
    main()
