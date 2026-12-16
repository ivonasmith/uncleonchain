#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发射台 · 平台深度数据 + 平台币监控 → data/平台深度.json（2026-12-01，大叔：北极星 = 找到新台子的币）

原「深度追踪平台」只盯 5 家（拉日度.FOCUS）。改成：凡是有二级页面的平台（份额进过 0.1% 的，发射台名录.platform_slugs）都拉
  ① DefiLlama 逐日 协议收入 dailyRevenue / 给持币人 dailyHoldersRevenue（口径里有 HoldersRevenue 才拉）——手续费已在矩阵历史里；
  ② 平台币：DefiLlama 协议详情登记的 symbol / gecko_id / address（发射台名录.fetch_platform_details 存在 data/onchain/平台资料.json），
     人工修正在 config/launchpad_tokens.json（币的归属 kind：own = 平台自己的币 / parent = 母协议的币 / eco = 生态或 meme 币，和平台收入无关）。
     行情：DexScreener 按合约取流动性最大的池子（现价、市值、FDV、24h 成交 / 涨跌、流动性）；
     逐日价格：有 gecko_id 走 CoinGecko market_chart（365 天，带市值），没有走 GeckoTerminal 该池日线（最多 180 天，只有价格）。
  自录快照 `快照`：每天一行（现价 / 市值 / FDV / 流动性），只追加——DEX 币的历史市值别处补不回来。

口径：
  市值   DexScreener / CoinGecko 给的流通市值，没做销毁调整；PUMP / STONK / PONS 的 burn-adjusted 估值仍以 拉估值.py 为准（页面优先用它）。
  市盈率 只对 own 币算：市值 ÷ (近 30 日协议收入 × 365 / 30)；回购市盈率用给持币人收入。parent / eco 币不算（收入不归这个币）。
失败不拦日更：哪个源挂了，对应字段留空并记在 `错误`。
"""
import os, json, time, datetime as dt, urllib.parse, urllib.error
from concurrent.futures import ThreadPoolExecutor
from common import get, day, today_utc, shift, load, save, DATA, groups

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
KEEP_DAYS = 400          # 收入序列保留天数（手续费全历史在矩阵里）
GT_NET = {}              # DexScreener chainId → GeckoTerminal network（一般同名；不同的在这里写）
GT_NET.update({"ethereum": "eth", "polygon": "polygon_pos", "avalanche": "avax", "arbitrum": "arbitrum", "bsc": "bsc"})


def _load_json(p, d=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return d


def series(slug, dtype):
    try:
        d = get(f"https://api.llama.fi/summary/fees/{urllib.parse.quote(slug)}?dataType={dtype}", tries=3)
    except urllib.error.HTTPError as e:
        if e.code in (400, 404):          # 这个协议没有这个口径的端点（比如 Pons V2 / V3 没有给持币人收入）：空，不是故障
            return {}
        return None
    except Exception:
        return None
    t0, cut = today_utc(), shift(today_utc(), -KEEP_DAYS)
    out = {}
    for t, v in (d.get("totalDataChart") or []):
        k = day(t)
        if cut <= k < t0:
            out[k] = round(out.get(k, 0) + (v or 0), 2)
    return out


def token_list(info, cfg):
    """{slug: 代币身份}：DefiLlama 登记 + 人工修正。"""
    out = {}
    for slug, v in info.items():
        c = cfg.get(slug) or {}
        if c.get("kind") == "none":
            continue
        sym = c.get("symbol") or v.get("代币")
        if not sym:
            continue
        addr = c.get("address") or v.get("合约")
        chain = c.get("chain")
        if addr and ":" in addr and not chain:
            chain, addr = addr.split(":", 1)
        kind = c.get("kind") or ("parent" if v.get("母协议") else "own")
        out[slug] = {"符号": sym, "gecko_id": c.get("gecko_id") or v.get("gecko_id"), "链": chain, "地址": addr, "kind": kind,
                     "母协议": v.get("母协议"), "说明": c.get("note")}
    return out


def dex_snapshot(t):
    """DexScreener：同一合约所有池子里流动性最大的那个。"""
    if not t.get("地址"):
        return None
    d = get(f"https://api.dexscreener.com/latest/dex/tokens/{t['地址']}", timeout=30, tries=2)
    ps = [p for p in (d.get("pairs") or []) if (p.get("baseToken") or {}).get("address", "").lower() == t["地址"].lower()]
    if t.get("链"):
        ps = [p for p in ps if p.get("chainId") == t["链"]] or ps
    if not ps:
        return None
    p = max(ps, key=lambda p: ((p.get("liquidity") or {}).get("usd") or 0))
    vol = sum(((q.get("volume") or {}).get("h24") or 0) for q in ps)
    return {"现价": float(p["priceUsd"]) if p.get("priceUsd") else None, "市值": p.get("marketCap"), "FDV": p.get("fdv"),
            "24h涨跌": (p.get("priceChange") or {}).get("h24"), "24h成交": round(vol), "流动性": (p.get("liquidity") or {}).get("usd"),
            "池子": p.get("pairAddress"), "dex链": p.get("chainId"), "图表": p.get("url"),
            "池子创建": dt.datetime.fromtimestamp(p["pairCreatedAt"] / 1000, dt.timezone.utc).date().isoformat() if p.get("pairCreatedAt") else None}


def gecko_hist(gid):
    d = get(f"https://api.coingecko.com/api/v3/coins/{gid}/market_chart?vs_currency=usd&days=365&interval=daily", timeout=60, tries=3)
    px, mc = {}, {}
    t0 = today_utc()
    for (t, v) in d.get("prices") or []:
        k = day(t / 1000)
        if k < t0 and v:
            px[k] = v                     # 同一天多点取最后一个（= 收盘）
    for (t, v) in d.get("market_caps") or []:
        k = day(t / 1000)
        if k < t0 and v:
            mc[k] = round(v)
    return px, mc


def gt_hist(net, pool):
    d = get(f"https://api.geckoterminal.com/api/v2/networks/{net}/pools/{pool}/ohlcv/day?limit=180&currency=usd&token=base", timeout=40, tries=3)
    out = {}
    t0 = today_utc()
    for x in (d.get("data") or {}).get("attributes", {}).get("ohlcv_list") or []:
        k = day(x[0])
        if k < t0:
            out[k] = x[4]
    return out


def main():
    import 发射台名录 as DIR
    matrix = load("发射台矩阵.json", {}) or {}
    info = DIR.platform_info()
    cfg = {k: v for k, v in (_load_json(os.path.join(ROOT, "config", "launchpad_tokens.json"), {}) or {}).items() if not k.startswith("_")}
    old = load("平台深度.json", {}) or {}
    known = {p["slug"] for p in matrix.get("协议") or []}
    slugs = sorted((set(DIR.platform_slugs(matrix)) | set(info)) & known)
    err = []

    # ① 收入 / 给持币人（同一平台多个版本：config/launchpad_groups.json，逐日加总到主 slug）
    GR = groups()

    def mem(s):
        return GR[s]["成员"] if s in GR else [s]

    def sources(s, dtype):
        """某平台某口径的取数成员：收入 = 全部成员加总；给持币人收入 = 配置里指定的唯一来源（见 launchpad_groups.json）。"""
        if dtype == "dailyHoldersRevenue" and s in GR and GR[s].get("持币人收入来源"):
            return [GR[s]["持币人收入来源"]]
        return mem(s)

    jobs = [(m, "dailyRevenue") for s in slugs for m in mem(s)]
    jobs += [(m, "dailyHoldersRevenue") for s in slugs for m in sources(s, "dailyHoldersRevenue")
             if (info.get(m, {}).get("口径") or {}).get("HoldersRevenue") or s in GR]
    jobs = list(dict.fromkeys(jobs))
    with ThreadPoolExecutor(max_workers=8) as ex:
        res = dict(zip(jobs, ex.map(lambda j: series(*j), jobs)))

    def merged(s, dtype):
        """成员逐日加总（UTC 日对齐）。任一成员接口失败 → None（沿用上次，不拿缺了版本的总数冒充）；
        成员最后一天不齐（有版本晚一天出数）→ 只发布到各版本都有数的最后一天，不把半截的当天总数写进去。"""
        parts = {m: res[(m, dtype)] for m in sources(s, dtype) if (m, dtype) in res}
        if not parts or any(x is None for x in parts.values()):
            return None
        live = [x for x in parts.values() if x and max(x) >= shift(today_utc(), -4)]
        cut = min(max(x) for x in live) if live else None
        out = {}
        for x in parts.values():
            for k, v in x.items():
                if cut is None or k <= cut:
                    out[k] = round(out.get(k, 0) + v, 2)
        return out

    plat = {}
    for s in slugs:
        r, h = merged(s, "dailyRevenue"), merged(s, "dailyHoldersRevenue")
        o = (old.get("平台") or {}).get(s) or {}
        # 上次的缓存只在成员集合一致时才能沿用（合并前缓存的是单版本数，不能当合并后的数）
        same_set = sorted(o.get("成员") or [s]) == sorted(mem(s))
        if r is None and any((m, "dailyRevenue") in res for m in mem(s)):
            err.append(f"{s}:revenue")
        if h is None and any((m, "dailyHoldersRevenue") in res for m in sources(s, "dailyHoldersRevenue")):
            err.append(f"{s}:holders")
        plat[s] = {"收入": r if r is not None else (o.get("收入") if same_set else None) or {},
                   "持币人收入": h if h is not None else (o.get("持币人收入") if same_set else None) or {}}
        plat[s] = {k: v for k, v in plat[s].items() if v}
        if s in GR:
            plat[s]["成员"] = mem(s)

    # ② 平台币
    toks = token_list({s: info.get(s) or {} for s in slugs}, cfg)
    for s, c in cfg.items():                     # 人工登记、DefiLlama 没记代币的
        if s in known and s not in toks and c.get("kind") not in (None, "none") and c.get("symbol"):
            toks[s] = {"符号": c["symbol"], "gecko_id": c.get("gecko_id"), "链": c.get("chain"), "地址": c.get("address"), "kind": c["kind"],
                       "母协议": None, "说明": c.get("note")}
    oldt = old.get("代币") or {}
    snap_day = today_utc()
    for s, t in toks.items():
        o = oldt.get(s) or {}
        try:
            m = dex_snapshot(t)
        except Exception as ex:
            m = None
            err.append(f"{s}:dexscreener {str(ex)[:60]}")
        time.sleep(0.3)
        if m:
            t.update(m)
        px, mc = {}, {}
        try:
            if t.get("gecko_id"):
                px, mc = gecko_hist(t["gecko_id"])
                time.sleep(2.5)
                t["历史来源"] = "CoinGecko"
            elif m and m.get("池子") and m.get("dex链"):
                px = gt_hist(GT_NET.get(m["dex链"], m["dex链"]), m["池子"])
                time.sleep(3)
                t["历史来源"] = "GeckoTerminal"
        except Exception as ex:
            err.append(f"{s}:history {str(ex)[:60]}")
        # 历史价格：本次拿到的盖旧的，窗口外的旧点保留
        t["价格"] = {**(o.get("价格") or {}), **{k: (round(v, 10) if v < 1 else round(v, 6)) for k, v in px.items()}}
        t["市值序列"] = {**(o.get("市值序列") or {}), **mc}
        if not t.get("现价") and t["价格"]:          # DexScreener 没收的：用最后一个收盘
            t["现价"] = t["价格"][max(t["价格"])]
            t["市值"] = t["市值"] or (mc[max(mc)] if mc else None)
        if not t.get("现价"):
            t["价格来源"] = None
        ks = o.get("快照") or {}
        if t.get("现价"):
            ks[snap_day] = {k: t.get(k) for k in ("现价", "市值", "FDV", "流动性", "24h成交")}
        t["快照"] = dict(sorted(ks.items()))
        toks[s] = t
    out = {"生成时间UTC": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "数据日": shift(today_utc(), -1),
           "平台": plat, "代币": toks, "错误": err}
    p = save("平台深度.json", out)
    print(f"写入 {p}：平台 {len(plat)} 个（有收入 {sum(1 for v in plat.values() if v.get('收入'))}、有给持币人 {sum(1 for v in plat.values() if v.get('持币人收入'))}），"
          f"平台币 {len(toks)} 个（有现价 {sum(1 for v in toks.values() if v.get('现价'))}、有逐日价格 {sum(1 for v in toks.values() if v.get('价格'))}）；失败 {len(err)}")
    for e in err[:20]:
        print("  ⚠️", e)


if __name__ == "__main__":
    main()
