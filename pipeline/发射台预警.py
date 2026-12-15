#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发射台起量预警 → data/发射台预警.json（2026-12-01，大叔：北极星 = 尽早发现新台子起量 + 它的币）

起因：Montra（Elysium）11-26 第二波放量，代币 MONTRA 几天涨了几倍，矩阵页上没有任何提醒。

规则（写死，改规则在 RULES_VERSION 加一版并在更正记录里说明；已写入的事件不改）。v2（12-01）：加规模档、链上发币起量：
  a3   = 近 3 天日均手续费（DefiLlama Launchpad 逐日，矩阵历史）
  base = 再往前 14 天（不含近 3 天）的日中位数；平台上线不满 14 天就用已有的天数，没有就是 0
  起量 = a3 ≥ $5,000/天 且 a3 ≥ 3 × base
  一波 = 从第一天起量开始；连续 10 天没起量 且 近 7 天日均 < 这一波 a3 峰值的一半 → 这一波结束
  第 N 次起量 = 本站记录里这个平台的第 N 波（非 Top60 平台 2026-09 前的历史不全，「首次」只说本站记录里第一次）
级别：
  重点 = 第 2、3 波，且起量时平台第一天有手续费距今 ≤ 180 天（新台子回来了）
  提醒 = 第 1 波（新台子 / 新上榜第一次放量），或老平台再放量但这一波已超过上一波峰值
  观察 = 其余（老平台的又一次放量）
  单日尖峰（起量日前后 2 天里只有 1 天 ≥ $5,000）→ 观察，类型后标「单日尖峰」
另加「币价异动」：平台自己的币（kind = own）近 7 天收盘涨 ≥ 100%，且这个平台没有进行中的起量 → 提醒。

每条事件第一次被发现时冻结：发现日、当时的平台读数、当时的币价 / 市值（之后 30 / 90 天对账用），只追加不改。
回看：历史上每一波起量后平台币的表现（起量数据日的下一天收盘价 → +7 / +30 天、至今），只用有逐日价格的 own 币，按级别分组；描述统计，样本小，不是检验。
只描述发生了什么，不给买卖建议。
"""
import datetime as dt, statistics as st
from common import load, save, today_utc, shift, group_of

RULES_VERSION = "v2 · 2026-12-01"
FLOOR, K, BASE_N, COOL, HALF = 5000, 3, 14, 10, 0.5
RECENT = 14            # 起量日在近 14 天内的算「当前提醒」
TOKEN_JUMP = 1.0       # 币价 7 天 ≥ +100%
OC_FLOOR = 300         # 链上发币：近 3 天日均 ≥ 300 个新币
# 规模档（大叔 12-01：不同台子体量不一样，预警要分级）：这一波峰值时的 3 日均占全赛道同期的份额
TIERS = [(0.03, "大"), (0.01, "中"), (0.002, "小")]          # 手续费：占 DefiLlama 矩阵当日合计
OC_TIERS = [(0.05, "大"), (0.01, "中"), (0.003, "小")]       # 链上发币：占本站扫描的全部 EVM 链新币
# 级别 = 波次类型 × 规模档
LEVEL = {"new2": {"大": "重点", "中": "重点", "小": "提醒", "微": "观察"},
         "first": {"大": "重点", "中": "提醒", "小": "提醒", "微": "观察"},
         "old_beat": {"大": "提醒", "中": "提醒", "小": "观察", "微": "观察"},
         "old": {"大": "提醒", "中": "观察", "小": "观察", "微": "观察"}}


def _sh(d, n):
    return (dt.date.fromisoformat(d) + dt.timedelta(days=n)).isoformat()


def episodes(ser, ds, floor=FLOOR, gap=False):
    """ser {日期: 数值}；返回全部波次（按时间）。gap=True（链上发币）：0 / 缺当作没扫到，不进均值和基线。"""
    first = next((d for d in ds if (ser.get(d) or 0) > 0), None)
    if not first:
        return []
    val = (lambda d: ser.get(d) if (ser.get(d) or 0) > 0 else None) if gap else (lambda d: ser.get(d) or 0)  # noqa: E731

    def mean(xs, need):
        xs = [x for x in xs if x is not None]
        return sum(xs) / len(xs) if len(xs) >= need else None
    eps, cur, cold = [], None, 0
    for d in ds:
        if d < first:
            continue
        a3 = mean([val(_sh(d, -k)) for k in range(3)], 2 if gap else 1)
        if a3 is None:
            continue
        prior = [v for v in (val(_sh(d, -k)) for k in range(3, 3 + BASE_N) if _sh(d, -k) >= first) if v is not None]
        base = st.median(prior) if prior else 0
        hot = a3 >= floor and a3 >= K * base
        if cur:
            if a3 > cur["峰值"]:
                cur["峰值"], cur["峰值日"] = a3, d
            if hot:
                cold = 0
            else:
                cold += 1
                a7 = mean([val(_sh(d, -k)) for k in range(7)], 1) or 0
                if cold >= COOL and a7 < HALF * cur["峰值"]:
                    cur["结束"] = d
                    cur = None
        elif hot:
            cur = {"起量日": d, "第几次": len(eps) + 1, "a3": round(a3), "base": round(base), "峰值": a3, "峰值日": d, "结束": None,
                   "首日": first}
            eps.append(cur)
            cold = 0
    for e in eps:
        e["峰值"] = round(e["峰值"])
        # 单日尖峰：起量日前后 2 天里只有 1 天 ≥ 门槛（一天的大数，之后没跟上；常见于一次性大单、刷量或数据口径问题）
        w = [_sh(e["起量日"], k) for k in range(-2, 3)]
        e["尖峰"] = sum(1 for d in w if (ser.get(d) or 0) >= floor) <= 1 and _sh(e["起量日"], 2) <= ds[-1]
    return eps


def kind_of(e, prev):
    if e.get("尖峰"):
        return "spike"
    age = (dt.date.fromisoformat(e["起量日"]) - dt.date.fromisoformat(e["首日"])).days
    if 2 <= e["第几次"] <= 3 and age <= 180:
        return "new2"
    if e["第几次"] == 1:
        return "first"
    return "old_beat" if (prev and e["峰值"] > prev["峰值"]) else "old"


def tier_of(share, tiers):
    return next((n for th, n in tiers if (share or 0) >= th), "微")


def level(kind, tier):
    return "观察" if kind == "spike" else LEVEL[kind][tier]


def a3_of(tot, d):
    xs = [tot.get(_sh(d, -k)) for k in range(3)]
    xs = [x for x in xs if x]
    return sum(xs) / len(xs) if xs else None


def type_name(e):
    n = e["第几次"]
    return "首次起量" if n == 1 else "二次起量" if n == 2 else f"第 {n} 次起量"


def px_on(t, d, back=0):
    """d 那天（UTC 收盘）的价格；没有就往前找 back 天。"""
    p = (t or {}).get("价格") or {}
    for k in range(back + 1):
        v = p.get(_sh(d, -k))
        if v:
            return v
    return None


def onchain_series():
    """链上发币：按名录实体（发射台名录.collect，多条链 / 多个工厂已合并）逐日新币数；外加全部 EVM 链逐日新币合计。"""
    import os
    import 发射台名录 as DIR
    ents = DIR.collect()
    days, tot = {}, {}
    for f in sorted(os.listdir(DIR.OC)):
        if not f.endswith(".json") or f in DIR.SKIP_FILES:
            continue
        z = (load(os.path.join("onchain", f), {}) or {}).get("逐日") or {}
        days[f[:-5]] = z
        for d, v in z.items():
            tot[d] = tot.get(d, 0) + (v.get("新币") or 0)
    out = []
    for e in ents:
        ser = {}
        for (c, a, _) in e.get("地址") or []:
            for d, v in (days.get(c) or {}).items():
                x = (v.get("工厂") or {}).get(a)
                if x:
                    ser[d] = ser.get(d, 0) + x[0]
        if ser:
            out.append((e, ser))
    return out, tot


def main():
    m = load("发射台矩阵.json", {}) or {}
    deep = load("平台深度.json", {}) or {}
    toks = deep.get("代币") or {}
    hist = m.get("历史") or {}
    ds = sorted(hist)
    if not ds:
        print("没有矩阵历史，跳过")
        return
    end = m.get("日期") or ds[-1]
    names = {p["slug"]: p for p in m.get("协议") or []}
    log = load("发射台预警.json", {}) or {}
    ev = log.get("事件") or {}
    today = today_utc()
    tot = {d: sum((hist[d] or {}).values()) for d in ds}
    first_fee = {}
    allep, cur = [], []
    slugs = set().union(*[set(v) for v in hist.values()])
    for s in sorted(slugs):
        ser = {d: hist[d].get(s) or 0 for d in ds}
        eps = episodes(ser, ds)
        first_fee[s] = next((d for d in ds if ser[d] > 0), None)
        for i, e in enumerate(eps):
            prev = eps[i - 1] if i else None
            sh = e["峰值"] / (a3_of(tot, e["峰值日"]) or 1)
            e.update({"id": s, "slug": s, "来源": "手续费", "类型": type_name(e), "kind": kind_of(e, prev), "份额": round(sh, 4)})
            e["规模"] = tier_of(sh, TIERS)
            e["级别"] = level(e["kind"], e["规模"])
            e["上一波峰值"] = prev["峰值"] if prev else None
            e["上一波峰值日"] = prev["峰值日"] if prev else None
            e["当前a3"] = round(sum(ser.get(_sh(end, -k)) or 0 for k in range(3)) / 3)
            e["当前份额"] = round(e["当前a3"] / (a3_of(tot, end) or 1), 4)
            allep.append(e)
            if e["起量日"] >= _sh(end, -RECENT):
                cur.append(e)
    # ---- 链上发币起量（大叔 12-01：发币数常比手续费先动；没上 DefiLlama 的新台也能看到）
    oc_all, oc_n = [], 0
    try:
        ents, octot = onchain_series()
    except Exception as ex:      # 名录 / 链上数据坏了不拦预警
        print("  ⚠️ 链上发币读取失败：", ex)
        ents, octot = [], {}
    ocds = sorted(octot)
    oc_end = ocds[-1] if ocds else end
    fee_cur = {e["slug"]: e for e in cur}
    for ent, ser in ents:
        eps = episodes(ser, ocds, OC_FLOOR, gap=True)
        slug = ent.get("defillama") if ent.get("defillama") in names else None
        for i, e in enumerate(eps):
            prev = eps[i - 1] if i else None
            if slug and first_fee.get(slug):            # 平台年龄优先用 DefiLlama 第一天有手续费（链上扫描 10-30 才开始）
                e["首日"] = min(e["首日"], first_fee[slug])
            sh = e["峰值"] / (a3_of(octot, e["峰值日"]) or 1)
            xs = [ser.get(_sh(oc_end, -k)) for k in range(3)]
            xs = [x for x in xs if x]
            kd = kind_of(e, prev)
            if kd == "first" and (dt.date.fromisoformat(e["起量日"]) - dt.date.fromisoformat(e["首日"])).days > 180:
                kd = "old"                                # 链上扫描 10-30 才开始：老平台的「第一波」只是扫描里第一次
            e.update({"id": slug or f"oc:{ent['key']}", "slug": slug, "来源": "链上发币", "类型": "链上发币" + type_name(e),
                      "kind": kd, "份额": round(sh, 4), "名称": ent.get("名称"), "链key": ent.get("链") or [],
                      "当前a3": round(sum(xs) / len(xs)) if xs else 0, "上一波峰值": prev["峰值"] if prev else None,
                      "上一波峰值日": prev["峰值日"] if prev else None, "官网": ent.get("官网")})
            e["_ser"] = ser
            e["规模"] = tier_of(sh, OC_TIERS)
            e["级别"] = level(e["kind"], e["规模"])
            e["当前份额"] = round(e["当前a3"] / (a3_of(octot, oc_end) or 1), 4)
            oc_all.append(e)
            if e["起量日"] < _sh(oc_end, -RECENT):
                continue
            oc_n += 1
            f = fee_cur.get(slug) if slug else None
            if f:                                         # 同一平台手续费也在起量：并进那一条，级别取高的
                f["链上"] = {k: e[k] for k in ("起量日", "第几次", "a3", "base", "当前a3", "峰值", "份额", "规模", "级别")}
                if {"重点": 0, "提醒": 1, "观察": 2}[e["级别"]] < {"重点": 0, "提醒": 1, "观察": 2}[f["级别"]]:
                    f["级别"] = e["级别"]
            else:
                cur.append(e)
    # 币价异动：own 币 7 天 ≥ +100%，平台没有进行中的波次
    live = {e["slug"] for e in allep if not e["结束"]}
    for e in cur:
        live.add(e.get("slug"))
    for s, t in toks.items():
        if t.get("kind") != "own" or s in live or s not in names:
            continue
        a, b = px_on(t, _sh(end, 1), 1), px_on(t, _sh(end, -6), 2)
        if a and b and a / b - 1 >= TOKEN_JUMP:
            cur.append({"id": s, "slug": s, "来源": "币价", "类型": "币价异动", "级别": "提醒", "起量日": end, "7日涨跌": round(a / b - 1, 4), "第几次": None})

    def tok_now(s):
        t = toks.get(s) or {} if s else {}
        if not t:
            return None
        return {k: t.get(k) for k in ("符号", "kind", "现价", "市值", "FDV", "流动性", "24h成交", "图表", "gecko_id", "链", "地址")}

    GO = group_of()                                   # 合并平台（Pons V1/V2/V3）：合并前冻结的 pons-v3 事件和合并后的 pons-v2 事件算同一个平台

    def same(v, e):
        return GO.get(v.get("id", v["slug"]), v.get("id", v["slug"])) == GO.get(e["id"], e["id"]) and v["类型"] == e["类型"] and abs((dt.date.fromisoformat(v["起量日"]) - dt.date.fromisoformat(e["起量日"])).days) <= 3

    # 冻结：第一次看到的事件记下当时读数（DefiLlama 事后补数可能让起量日挪一两天：同平台同类型、起量日相差 ≤ 3 天当同一条）
    for e in cur:
        if any(same(v, e) for v in ev.values()):
            continue
        s = e.get("slug")
        p = names.get(s) or {}
        ev[f"{e['id']}:{e['起量日']}:{e['类型']}"] = {
            "id": e["id"], "slug": s, "名称": p.get("名称") or e.get("名称") or e["id"], "链": p.get("链") or e.get("链key") or [],
            "来源": e["来源"], "类型": e["类型"], "级别": e["级别"], "规模": e.get("规模"), "起量日": e["起量日"], "发现日": today, "规则": RULES_VERSION,
            "当时": {k: e.get(k) for k in ("a3", "base", "份额", "上一波峰值", "上一波峰值日", "7日涨跌", "链上")} | {"7日": p.get("7日"), "上7日": p.get("上7日")},
            "代币": tok_now(s)}
    # 回看：起量后平台币表现（只用 own 币、有逐日价格的手续费波次）
    look = []
    for e in allep:
        t = toks.get(e["slug"])
        if not t or t.get("kind") != "own":
            continue
        d0 = _sh(e["起量日"], 1)                       # 数据日的下一天才看得到 → 用那天收盘
        p0 = px_on(t, d0)
        if not p0:
            continue
        r = {"slug": e["slug"], "第几次": e["第几次"], "级别": e["级别"], "规模": e["规模"], "起量日": e["起量日"], "买入日": d0, "p0": p0}
        for n in (7, 30):
            if _sh(d0, n) < today:
                pn = px_on(t, _sh(d0, n), 1)
                r[f"r{n}"] = round(pn / p0 - 1, 4) if pn else None
        pl = t.get("现价") or px_on(t, shift(today, -1), 2)
        r["至今"] = round(pl / p0 - 1, 4) if pl else None
        look.append(r)

    def summ(xs, k):
        v = [x[k] for x in xs if x.get(k) is not None]
        return {"n": len(v), "中位": round(st.median(v), 4) if v else None, "上涨占比": round(sum(1 for x in v if x > 0) / len(v), 3) if v else None}
    stats = {g: {k: summ([x for x in look if x["级别"] == g], k) for k in ("r7", "r30", "至今")} for g in ("重点", "提醒", "观察")}
    # 当前列表（给页面）
    rank, trank = {"重点": 0, "提醒": 1, "观察": 2}, {"大": 0, "中": 1, "小": 2, "微": 3}
    current = []
    for e in cur:
        s = e.get("slug")
        fz = next((v for v in ev.values() if same(v, e)), {})
        t = toks.get(s) or {} if s else {}
        d0 = _sh(e["起量日"], 1)
        p0 = px_on(t, d0) or ((fz.get("代币") or {}).get("现价"))
        pnow = t.get("现价")
        p7a, p7b = px_on(t, _sh(end, 1), 1), px_on(t, _sh(end, -6), 2)
        p = names.get(s) or {}
        current.append({**{k: e.get(k) for k in ("id", "slug", "来源", "类型", "第几次", "起量日", "a3", "base", "峰值", "峰值日", "结束", "上一波峰值", "上一波峰值日",
                                               "当前a3", "当前份额", "份额", "规模", "首日", "级别", "尖峰", "链上", "7日涨跌", "官网")},
                        "名称": p.get("名称") or e.get("名称") or e["id"], "链": p.get("链") or [], "链key": e.get("链key") or [], "logo": p.get("logo"),
                        "7日": p.get("7日"), "上7日": p.get("上7日"), "发现日": fz.get("发现日"),
                        "代币": tok_now(s), "币_起量后": round(pnow / p0 - 1, 4) if (p0 and pnow) else None, "币_买入日": d0 if px_on(t, d0) else fz.get("发现日"),
                        "币_7日": round(p7a / p7b - 1, 4) if (p7a and p7b) else None})
    # 卡片小图：近 45 天逐日（手续费 / 链上新币；链上缺的日子记 null）
    for x, e in zip(current, cur):
        if e.get("来源") == "链上发币":
            dd = ocds[-45:]
            x["序列"] = {"d": dd, "v": [e["_ser"].get(d) for d in dd], "单位": "个"}
        elif x.get("slug"):
            dd = ds[-45:]
            x["序列"] = {"d": dd, "v": [round(hist[d].get(x["slug"]) or 0) for d in dd], "单位": "usd"}
    current = sorted(current, key=lambda x: (rank.get(x["级别"], 3), trank.get(x.get("规模"), 4), -(x.get("当前份额") or 0)))
    out = {"规则": RULES_VERSION, "数据日": end, "链上数据日": oc_end, "生成时间UTC": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "参数": {"floor": FLOOR, "oc_floor": OC_FLOOR, "k": K, "base_days": BASE_N, "cool": COOL, "recent": RECENT, "token_jump": TOKEN_JUMP,
                  "tiers": TIERS, "oc_tiers": OC_TIERS, "level": LEVEL},
           "当前": current, "事件": dict(sorted(ev.items(), key=lambda kv: kv[1]["发现日"])),
           "波次": {s: [{k: e[k] for k in ("第几次", "起量日", "a3", "base", "峰值", "峰值日", "结束", "级别", "尖峰", "规模", "份额")} for e in allep if e["slug"] == s]
                  for s in sorted({e["slug"] for e in allep})},
           "链上波次": {e["id"]: [{k: x[k] for k in ("第几次", "起量日", "a3", "base", "峰值", "峰值日", "结束", "级别", "尖峰", "规模", "份额")}
                              for x in oc_all if x["id"] == e["id"]] for e in oc_all},
           "回看": {"明细": look, "统计": stats}}
    save("发射台预警.json", out)
    print(f"发射台预警：当前 {len(current)} 条（重点 {sum(1 for x in current if x['级别'] == '重点')}、提醒 {sum(1 for x in current if x['级别'] == '提醒')}），"
          f"手续费波次 {len(allep)}，链上波次 {len(oc_all)}（近 {RECENT} 天 {oc_n}），冻结事件 {len(ev)}，回看样本 {len(look)}")
    for x in current:
        tk = x["代币"] or {}
        lk = x.get("链上") or {}
        print(f"  [{x['级别']}·{x.get('规模') or '-'}] {x['名称']} {x['类型']} {x['起量日']} a3 {x['a3'] or 0:,} 份额 {(x.get('份额') or 0):.1%}"
              f"{' + 链上' + lk.get('起量日', '') if lk else ''} · 币 {tk.get('符号') or '—'} {'' if x['币_起量后'] is None else f'起量后 {x['币_起量后']:+.0%}'}")


if __name__ == "__main__":
    main()
