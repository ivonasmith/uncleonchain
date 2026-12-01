#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发射台起量预警 → data/发射台预警.json（2026-12-01，大叔：北极星 = 尽早发现新台子起量 + 它的币）

起因：Montra（Elysium）11-26 第二波放量，代币 MONTRA 几天涨了几倍，矩阵页上没有任何提醒。

规则（写死，改规则在 RULES_VERSION 加一版并在更正记录里说明；已写入的事件不改）：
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
from common import load, save, today_utc, shift

RULES_VERSION = "v1 · 2026-12-01"
FLOOR, K, BASE_N, COOL, HALF = 5000, 3, 14, 10, 0.5
RECENT = 14            # 起量日在近 14 天内的算「当前提醒」
TOKEN_JUMP = 1.0       # 币价 7 天 ≥ +100%


def _sh(d, n):
    return (dt.date.fromisoformat(d) + dt.timedelta(days=n)).isoformat()


def episodes(ser, ds):
    """ser {日期: 手续费}；返回这一平台的全部波次（按时间）。"""
    first = next((d for d in ds if (ser.get(d) or 0) > 0), None)
    if not first:
        return []
    eps, cur, cold = [], None, 0
    for d in ds:
        if d < first:
            continue
        a3 = sum(ser.get(_sh(d, -k)) or 0 for k in range(3)) / 3
        prior = [ser.get(_sh(d, -k)) or 0 for k in range(3, 3 + BASE_N) if _sh(d, -k) >= first]
        base = st.median(prior) if prior else 0
        hot = a3 >= FLOOR and a3 >= K * base
        if cur:
            if a3 > cur["峰值"]:
                cur["峰值"], cur["峰值日"] = a3, d
            if hot:
                cold = 0
            else:
                cold += 1
                a7 = sum(ser.get(_sh(d, -k)) or 0 for k in range(7)) / 7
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
        # 单日尖峰：起量日前后 2 天里只有 1 天手续费 ≥ $5,000（一天的大数，之后没跟上；常见于一次性大单或数据口径问题）
        w = [_sh(e["起量日"], k) for k in range(-2, 3)]
        e["尖峰"] = sum(1 for d in w if (ser.get(d) or 0) >= FLOOR) <= 1 and _sh(e["起量日"], 2) <= ds[-1]
    return eps


def level(e, prev):
    if e.get("尖峰"):
        return "观察"
    age = (dt.date.fromisoformat(e["起量日"]) - dt.date.fromisoformat(e["首日"])).days
    if 2 <= e["第几次"] <= 3 and age <= 180:
        return "重点"
    if e["第几次"] == 1 or (prev and e["峰值"] > prev["峰值"]):
        return "提醒"
    return "观察"


def px_on(t, d, back=0):
    """d 那天（UTC 收盘）的价格；没有就往前找 back 天。"""
    p = (t or {}).get("价格") or {}
    for k in range(back + 1):
        v = p.get(_sh(d, -k))
        if v:
            return v
    return None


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
    allep, cur = [], []
    slugs = set().union(*[set(v) for v in hist.values()])
    for s in sorted(slugs):
        ser = {d: hist[d].get(s) or 0 for d in ds}
        eps = episodes(ser, ds)
        for i, e in enumerate(eps):
            e["slug"] = s
            e["级别"] = level(e, eps[i - 1] if i else None)
            e["上一波峰值"] = eps[i - 1]["峰值"] if i else None
            e["上一波峰值日"] = eps[i - 1]["峰值日"] if i else None
            e["当前a3"] = round(sum(ser.get(_sh(end, -k)) or 0 for k in range(3)) / 3)
            allep.append(e)
            if e["起量日"] >= _sh(end, -RECENT):
                cur.append(e)
    # 币价异动：own 币 7 天 ≥ +100%，平台没有进行中的波次
    live = {e["slug"] for e in allep if not e["结束"]}
    jumps = []
    for s, t in toks.items():
        if t.get("kind") != "own" or s in live or s not in names:
            continue
        a, b = px_on(t, _sh(end, 1), 1), px_on(t, _sh(end, -6), 2)
        if a and b and a / b - 1 >= TOKEN_JUMP:
            jumps.append({"slug": s, "类型": "币价异动", "级别": "提醒", "起量日": end, "7日涨跌": round(a / b - 1, 4)})

    def tok_now(s):
        t = toks.get(s) or {}
        if not t:
            return None
        return {k: t.get(k) for k in ("符号", "kind", "现价", "市值", "FDV", "流动性", "24h成交", "图表", "gecko_id", "链", "地址")}

    # 冻结：第一次看到的事件记下当时读数（DefiLlama 事后补数可能让起量日挪一两天：同平台同波次、起量日相差 ≤ 3 天当同一条）
    for e in cur + jumps:
        s = e["slug"]
        typ = e.get("类型") or ("首次起量" if e["第几次"] == 1 else "二次起量" if e["第几次"] == 2 else f"第 {e['第几次']} 次起量")
        key = next((k for k, v in ev.items() if v["slug"] == s and v["类型"] == typ and abs((dt.date.fromisoformat(v["起量日"]) - dt.date.fromisoformat(e["起量日"])).days) <= 3), None)
        if key:
            continue
        key = f"{s}:{e['起量日']}:{typ}"
        p = names.get(s) or {}
        ev[key] = {"slug": s, "名称": p.get("名称") or s, "链": p.get("链") or [], "类型": typ, "级别": e["级别"], "起量日": e["起量日"],
                   "发现日": today, "规则": RULES_VERSION,
                   "当时": {"a3": e.get("a3"), "base": e.get("base"), "上一波峰值": e.get("上一波峰值"), "上一波峰值日": e.get("上一波峰值日"),
                          "7日": p.get("7日"), "上7日": p.get("上7日"), "7日涨跌": e.get("7日涨跌")},
                   "代币": tok_now(s)}
    # 回看：起量后平台币表现（只用 own 币、有逐日价格的波次）
    look = []
    for e in allep:
        t = toks.get(e["slug"])
        if not t or t.get("kind") != "own":
            continue
        d0 = _sh(e["起量日"], 1)                       # 数据日的下一天才看得到 → 用那天收盘
        p0 = px_on(t, d0)
        if not p0:
            continue
        r = {"slug": e["slug"], "第几次": e["第几次"], "级别": e["级别"], "起量日": e["起量日"], "买入日": d0, "p0": p0}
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
    # 当前列表（给页面）：近 14 天起量的 + 币价异动，按级别、起量日排
    rank = {"重点": 0, "提醒": 1, "观察": 2}
    current = []
    for e in cur + jumps:
        s = e["slug"]
        typ = e.get("类型") or ("首次起量" if e["第几次"] == 1 else "二次起量" if e["第几次"] == 2 else f"第 {e['第几次']} 次起量")
        fz = next((v for v in ev.values() if v["slug"] == s and v["类型"] == typ and abs((dt.date.fromisoformat(v["起量日"]) - dt.date.fromisoformat(e["起量日"])).days) <= 3), {})
        t = toks.get(s) or {}
        d0 = _sh(e["起量日"], 1)
        p0 = px_on(t, d0) or ((fz.get("代币") or {}).get("现价"))
        pnow = t.get("现价")
        p7a, p7b = px_on(t, _sh(end, 1), 1), px_on(t, _sh(end, -6), 2)
        p = names.get(s) or {}
        current.append({**{k: e.get(k) for k in ("slug", "第几次", "起量日", "a3", "base", "峰值", "峰值日", "结束", "上一波峰值", "上一波峰值日", "当前a3", "首日", "级别", "尖峰")},
                        "类型": typ, "名称": p.get("名称") or s, "链": p.get("链") or [], "logo": p.get("logo"),
                        "7日": p.get("7日"), "上7日": p.get("上7日"), "发现日": fz.get("发现日"),
                        "代币": tok_now(s), "币_起量后": round(pnow / p0 - 1, 4) if (p0 and pnow) else None, "币_买入日": d0 if px_on(t, d0) else fz.get("发现日"),
                        "币_7日": round(p7a / p7b - 1, 4) if (p7a and p7b) else None})
    current = sorted(current, key=lambda x: (rank.get(x["级别"], 3), -(x.get("当前a3") or 0)))
    out = {"规则": RULES_VERSION, "数据日": end, "生成时间UTC": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "参数": {"floor": FLOOR, "k": K, "base_days": BASE_N, "cool": COOL, "recent": RECENT, "token_jump": TOKEN_JUMP},
           "当前": current, "事件": dict(sorted(ev.items(), key=lambda kv: kv[1]["发现日"])),
           "波次": {s: [{k: e[k] for k in ("第几次", "起量日", "a3", "base", "峰值", "峰值日", "结束", "级别", "尖峰")} for e in allep if e["slug"] == s]
                  for s in sorted({e["slug"] for e in allep})},
           "回看": {"明细": look, "统计": stats}}
    save("发射台预警.json", out)
    print(f"发射台预警：当前 {len(current)} 条（重点 {sum(1 for x in current if x['级别'] == '重点')}），历史波次 {len(allep)}，冻结事件 {len(ev)}，回看样本 {len(look)}")
    for x in current:
        tk = x["代币"] or {}
        print(f"  [{x['级别']}] {x['名称']} {x['类型']} {x['起量日']} a3 ${x['a3'] or 0:,} base ${x['base'] or 0:,} · 币 {tk.get('符号') or '—'} "
              f"{'' if x['币_起量后'] is None else f'起量后 {x['币_起量后']:+.0%}'}")


if __name__ == "__main__":
    main()
