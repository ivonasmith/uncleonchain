# -*- coding: utf-8 -*-
"""综合研判 · L1~L4 四层合成（纯函数，不联网）

分工沿用研究里定下的：L2 给方向的底色；L1 说宏观在推还是在拖、不管方向；L3 只描述价格离筹码压力区多远、波动会不会放大（不给方向）；L4 只描述短期温度。
一句话 =「{大周期定调}{，但 / ，且 / ，不过 / ，}{宏观、筹码、短期里有信号的几条}」（2026-11-30 起；之前是四段电报式拼接；12-13 起「不过」只在有反差时用，其余逗号顺接）。分段固定顺序：方向 · L2 → 节奏 · L1 → 筹码 · L3 → 短期 · L4。
2026-11-15 起按 docs/表达规范.md 只说状态和历史、不给动作（原「风险预算照常 / 打七折 / 不追高」去掉；研究框架的档位仍可由 方向 + L1档 推出）。
所有短句、逆风触发原因都在 config/composite.json，改措辞只改配置，不改代码。
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG_PATH = os.path.join(ROOT, "config", "composite.json")
RULE_DATE = "2026-10-08"          # 四层合成规则上线日（更正记录、日志列表分隔行用）


def load_cfg():
    with open(CFG_PATH, encoding="utf-8") as f:
        return json.load(f)


def _num(v):
    return f"{abs(v):,.0f}"


def l1_tier(v1):
    t = (v1 or {}).get("结论") or ""
    t = t.replace("·警戒", "")
    return t if t in ("顺风", "中性", "中性偏谨慎", "逆风") else None


def headwind_reason(v1, C):
    """逆风的触发原因：按配置表顺序取第一条实际成立的。"""
    st = (v1 or {}).get("状态") or {}
    surge = st.get("实际利率") == "急升"
    hits = [surge and (st.get("baa") or 0) > 0, surge and (st.get("nfci") or 0) > 0,
            surge and st.get("z") is not None and st["z"] < 0, bool((v1 or {}).get("闸门"))]
    for h, r in zip(hits, C["逆风原因"]):
        if h:
            return r["中文"], r["英文"]
    return "宏观条件转紧", "Macro conditions have tightened"


def l3_fill(l3):
    m = lambda v: "—" if v is None else f"{v:,.0f}"
    a, b, w = (l3 or {}).get("p1s") or {}, (l3 or {}).get("sth") or {}, (l3 or {}).get("warning") or {}
    g = a.get("pct_from_price")
    gap = "—" if g is None else f"{g:+.1f}%".replace("-", "\u2212")
    pct = lambda v: "—" if v is None else f"{v:.1f}%"
    return {"压力区": m(a.get("value")), "zone": m(a.get("value")), "STH成本": m(b.get("value")), "sth": m(b.get("value")),
            "距离": gap, "gap": gap, "STH13": m((l3 or {}).get("sth_13")), "sth13": m((l3 or {}).get("sth_13")),
            "波动": pct(w.get("vol30")), "vol": pct(w.get("vol30")), "集中度": pct(w.get("conc")), "conc": pct(w.get("conc"))}


def compose(vs, rs, l2, l3=None, l4=None):
    """vs = {层: 层结论}；rs = 当天全部读数；l2/l3/l4 = 各层 *_latest.json。返回写进日志 / 页面的综合研判。"""
    C = load_cfg()
    # ---- 方向 · L2
    code = ((l2 or {}).get("state") or {}).get("code")
    d2 = C["L2"].get(code) or C["L2"]["_缺"]
    direction = d2["方向"]
    st, cy = (l2 or {}).get("state") or {}, (l2 or {}).get("cycle") or {}
    n_zone = ((l2 or {}).get("counts") or {}).get("bottom_zone", 0)
    low = cy.get("cycle_low")
    fill = {"n": n_zone, "天数": st.get("days", "—"), "days": st.get("days", "—"), "价格": _num(low) if low else "—", "price": _num(low) if low else "—"}
    seg2 = (d2["分段"].format(**fill), d2["分段EN"].format(**fill))
    num2 = (f"第 {st.get('days')} 天", f"day {st.get('days')}") if st.get("days") else ("", "")
    # ---- 节奏 · L1
    v1 = vs.get(1) or {}
    tier = l1_tier(v1)
    d1 = C["L1"].get(tier) or C["L1"]["_缺"]
    if tier == "逆风":
        rz, re_ = headwind_reason(v1, C)
        seg1 = (d1["分段"].format(触发原因=rz), d1["分段EN"].format(trigger=re_))
    else:
        seg1 = (d1["分段"], d1["分段EN"])
    if v1.get("警戒"):
        seg1 = (seg1[0] + C["L1"]["警戒"]["分段"], seg1[1] + " " + C["L1"]["警戒"]["分段EN"])
    real = next((x for x in rs if x and x["key"] == "real13"), None)
    r13 = f"{real['值']:+.2f}".replace("-", "\u2212") if real else ""
    num1 = ((f"实际利率 {real['显示']}，13 周 {r13}pp", f"real yield {real['显示']}, 13w {r13}pp") if real else ("", ""))
    # ---- 筹码 · L3（只描述位置和幅度）
    C3 = C["L3"]
    code3 = ((l3 or {}).get("position") or {}).get("code")
    warn3 = bool(((l3 or {}).get("warning") or {}).get("on"))
    if code3 in C3["位置"] and ((l3 or {}).get("p1s") or {}).get("value"):
        fl = l3_fill(l3)
        d3 = C3["位置"][code3]
        seg3 = (d3["分段"].format(**fl), d3["分段EN"].format(**fl))
        if warn3:
            seg3 = (seg3[0] + C3["预警"]["分段"].format(**fl), seg3[1] + " " + C3["预警"]["分段EN"].format(**fl))
        num3 = (f"+1σ {fl['压力区']}（{fl['距离']}）", f"+1σ {fl['zone']} ({fl['gap']})")
        hint3 = C3["一句话"]["both"] if (warn3 and code3 == "in_zone") else (C3["一句话"]["预警"] if warn3 else (C3["一句话"]["in_zone"] if code3 == "in_zone" else ["", ""]))
    else:
        seg3, num3, hint3 = (C3["_缺"]["分段"], C3["_缺"]["分段EN"]), ("", ""), ["", ""]
    # ---- 短期 · L4（只有「信号」一档进动作，其余是温度描述）
    c4 = (l4 or {}).get("conclusion") or {}
    k4 = c4.get("level")
    d4 = C["L4"].get(k4) if k4 in ("信号", "过热", "偏热", "中性", "偏冷") else C["L4"]["_缺"]
    sg4 = (l4 or {}).get("signal") or {}
    kr = (c4.get("key_reading_zh") or "", c4.get("key_reading_zh") or "")
    v4 = sg4.get("value_pct")
    fill4 = {"段落": c4.get("paragraph_zh") or "", "档杠杆": c4.get("leverage_band_zh") or "数据暂缺", "档情绪": c4.get("sentiment_band_zh") or "数据暂缺",
             "关键读数": kr[0], "reading": kr[1] if kr[1] and not any("\u4e00" <= ch <= "\u9fff" for ch in kr[1]) else "see the L4 tab",
             "value": "—" if v4 is None else f"{v4:+.1f}%".replace("-", "\u2212"), "days": sg4.get("days_on", "—")}
    seg4 = (d4["分段"].format(**fill4), d4["分段EN"].format(**fill4))
    num4 = ((f"资金费率 30 日均 {fill4['value']}", f"funding 30d avg {fill4['value']}") if v4 is not None else ("", ""))
    # ---- 一句话（2026-11-30 大叔定）：「大周期定调」+ 连接词 + 宏观 / 筹码 / 短期补充，连成一句人话
    J = C.get("连接") or {"但": ["，但", "; but "], "不过": ["，不过", "; though "], "并列": ["，", ", "]}
    adv1 = (direction == "偏多" and tier in ("中性偏谨慎", "逆风")) or (direction in ("偏空", "防顶") and tier == "顺风")
    extra = []                                   # 主句后面的补充，按 宏观（非中性）→ 筹码 → 短期 的顺序
    if tier and tier != "中性":
        extra.append((d1["一句话"], d1["一句话EN"]))
    if hint3[0]:
        extra.append((hint3[0], hint3[1]))
    if d4.get("一句话"):
        extra.append((d4["一句话"], d4["一句话EN"]))
    if extra and tier == "中性":                  # 宏观中性：只在已经有别的补充时，放在句末交代一句
        extra.append((d1["一句话"], d1["一句话EN"]))
    main_zh, main_en = d2["一句话"], d2["一句话EN"]
    agree1 = tier and tier != "中性" and ((direction == "偏多" and tier == "顺风") or (direction in ("偏空", "防顶") and tier in ("中性偏谨慎", "逆风")))
    # 2026-12-13：「不过」只在第一个补充和大周期有反差时用。温度、波动预警、成本线位置只是描述、不带方向，
    # 和大周期构不成转折，直接用逗号顺接（原来一律「不过」，三句都偏弱时读着别扭）。
    # 有反差 = 带方向的已验证读数和大周期相反：偏多遇到筹码压力区；偏空 / 防顶遇到资金费率转负。
    bull, bear = direction == "偏多", direction in ("偏空", "防顶")
    first = extra[0][0] if extra else ""
    contrast = (bull and first == hint3[0] and code3 == "in_zone") or (bear and k4 == "信号" and first == d4.get("一句话"))
    if extra:
        con = J["但"] if adv1 else (J.get("且") or ["，且", ", and "]) if agree1 else J["不过"] if contrast else (J.get("顺接") or ["，", "; "])
        one = main_zh + con[0] + J["并列"][0].join(x[0] for x in extra) + "。"
        en_body = main_en + con[1] + J["并列"][1].join(x[1] for x in extra) + "."
    else:
        one, en_body = main_zh + "。", main_en + "."
    one_en = en_body[:1].upper() + en_body[1:]
    segs = [
        {"层": 2, "标签": "方向", "标签EN": "Direction", "文本": seg2[0], "文本EN": seg2[1], "数字": num2[0], "数字EN": num2[1],
         "tone": (vs.get(2) or {}).get("tone", "neutral"), "短": (vs.get(2) or {}).get("短"), "短EN": (vs.get(2) or {}).get("短EN")},
        {"层": 1, "标签": "节奏", "标签EN": "Pace", "文本": seg1[0], "文本EN": seg1[1], "数字": num1[0], "数字EN": num1[1],
         "tone": v1.get("tone", "neutral"), "短": v1.get("短"), "短EN": v1.get("短EN")},
        {"层": 3, "标签": "筹码", "标签EN": "Supply", "文本": seg3[0], "文本EN": seg3[1], "数字": num3[0], "数字EN": num3[1],
         "tone": (vs.get(3) or {}).get("tone", "neutral"), "短": (vs.get(3) or {}).get("短"), "短EN": (vs.get(3) or {}).get("短EN"),
         "关系": None, "关系EN": None, "关系类": None},
        {"层": 4, "标签": "短期", "标签EN": "Short term", "文本": seg4[0], "文本EN": seg4[1], "数字": num4[0], "数字EN": num4[1],
         "tone": (vs.get(4) or {}).get("tone", "neutral"), "短": (vs.get(4) or {}).get("短"), "短EN": (vs.get(4) or {}).get("短EN")},
    ]
    tags = [x.get("短") for x in (vs.get(i, {}) for i in (1, 2, 3, 4)) if x.get("短") and x.get("短") != "数据不足"]
    tags_en = [x.get("短EN") for x in (vs.get(i, {}) for i in (1, 2, 3, 4)) if x.get("短EN") and x.get("短") != "数据不足"]
    return {"规则": "四层合成", "一句话": one, "一句话EN": one_en, "段": segs, "小字": C["小字"][0], "小字EN": C["小字"][1],
            "方向": direction, "L1档": tier, "标签": tags, "标签EN": tags_en}
