#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发射台 · 回购对比的两个补充维度（日更，跑日更.py 里在 拉回购 之后）→ data/onchain/回购维度.json

  · 持币人数：GeckoTerminal 代币信息接口 attributes.holders.count（Solana / EVM 都有；没收录的写「待接入」+ 原因）。每天一个快照，只追加。
  · 未平仓合约 OI：Hyperliquid 永续（metaAndAssetCtxs）openInterest × markPx = 美元；用符号匹配（kXXX = 1000 枚一张），
    并要求标记价和平台币现价相差 ≤ 35%（防同名符号对错币）。Hyperliquid 没有这个币的永续 → 记「无永续」，不当 0。
    其他交易所（Binance / Bybit）需要放行域名后再接，这里不估。
范围：平台深度.json 里 kind=own 的平台币。不存小时数据。
"""
import os, time, json
from common import get, post_json, load, save, DATA

OUT = os.path.join(DATA, "onchain", "回购维度.json")
GT = {"accept": "application/json;version=20230302"}


def today():
    import datetime as dt
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")


def hl_map():
    m, c = post_json("https://api.hyperliquid.xyz/info", {"type": "metaAndAssetCtxs"}, tries=3)
    out = {}
    for u, x in zip(m["universe"], c):
        try:
            out[u["name"]] = (float(x["openInterest"]), float(x["markPx"]))
        except (KeyError, TypeError, ValueError):
            pass
    return out


def hl_oi(sym, px, hl):
    for name, scale in ((sym, 1), ("k" + sym, 1000)):
        if name in hl:
            n, mk = hl[name]
            if px and abs(mk / scale / px - 1) <= 0.35:
                return {"币": n * scale, "美元": n * mk, "合约": name, "来源": "Hyperliquid"}
    return None


def main():
    d = load(os.path.join(DATA, "平台深度.json"), {}) or {}
    toks = {s: t for s, t in (d.get("代币") or {}).items() if t.get("kind") == "own" and t.get("地址")}
    old = load(OUT, {}) or {}
    plat = old.get("平台") or {}
    try:
        hl = hl_map()
    except Exception as e:  # noqa
        print("  ⚠️ Hyperliquid 取不到：", str(e)[:80])
        hl = None
    day = today()
    nh = no = 0
    for s, t in toks.items():
        r = plat.setdefault(s, {"符号": t.get("符号")})
        net = t.get("dex链") or t.get("链")
        # 持币人数
        try:
            a = get(f"https://api.geckoterminal.com/api/v2/networks/{net}/tokens/{t['地址']}/info", headers=GT, tries=2)["data"]["attributes"]
            h = a.get("holders") or {}
            if h.get("count"):
                r.setdefault("持币人", {})[day] = int(h["count"])
                r["分布"] = h.get("distribution_percentage")
                r.pop("持币人待接入", None)
                nh += 1
            else:
                r["持币人待接入"] = "GeckoTerminal 没有这个币的持币人数"
        except Exception as e:  # noqa
            r["持币人待接入"] = f"GeckoTerminal 取不到（{str(e)[:40]}）"
        time.sleep(2.3)
        # OI
        if hl is not None:
            o = hl_oi((t.get("符号") or "").upper(), t.get("现价"), hl)
            if o:
                r.setdefault("OI", {})[day] = o
                r.pop("无永续", None)
                no += 1
            else:
                r["无永续"] = f"Hyperliquid 没有 {t.get('符号')} 的永续（{day} 查）"
    import datetime as dt
    save(OUT, {"生成时间UTC": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M"), "平台": plat})
    print(f"-> {OUT}：持币人数 {nh} 个、有永续 OI {no} 个（共 {len(toks)} 个平台币）")


if __name__ == "__main__":
    main()
