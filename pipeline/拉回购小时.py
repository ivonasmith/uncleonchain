#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发射台 · 回购小时档（每 4 小时一次，hourly.yml）→ data/onchain/回购小时.json

每个 config/launchpad_buyback.json 里的平台币：
  · 小时 / 日线 OHLCV：GeckoTerminal 最深池（小时 ≤ 1000 根，日线 ≤ 180 根），成交量 = 池子美元成交量
  · 回购销毁：链上 Transfer → dEaD / 0x0，按区块时间归到 UTC 小时（增量，记「最后块」；首次回补 BACKFILL_DAYS 天）
  · 销毁额 = 枚数 × 该小时收盘价（价格口径同日线，只描述）
协议手续费 DefiLlama 只有日度，这里不造小时手续费。拿不到的小时留空，不补 0。
读销毁.py 的 PONS 日度销毁口径（日界余额差）不动，这里只做小时切片，日合计和它对不上时以日更为准。
"""
import os, sys, time, datetime as dt
from common import get, post_json, load, save

BACKFILL_DAYS = int(os.environ.get("BB_BACKFILL_DAYS", "14"))
KEEP_H = 45 * 24
TOPIC_T = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
SINKS = ["0x" + "0" * 24 + "000000000000000000000000000000000000dead", "0x" + "0" * 64]
BUDGET = int(os.environ.get("BB_BUDGET", "480"))   # 秒
T0 = time.time()


def cfg():
    import json
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "launchpad_buyback.json")
    d = json.load(open(p, encoding="utf-8"))
    return {k: v for k, v in d.items() if not k.startswith("_")}


def hkey(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%dT%H")


def ohlcv(c, agg, limit):
    d = get(f"https://api.geckoterminal.com/api/v2/networks/{c['gt链']}/pools/{c['pool']}/ohlcv/{agg}?aggregate=1&limit={limit}&currency=usd&token=base", timeout=40, tries=3)
    return (d.get("data") or {}).get("attributes", {}).get("ohlcv_list") or []


def rpc(url, method, params):
    d = post_json(url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, tries=3)
    if "error" in d:
        raise RuntimeError(d["error"])
    return d["result"]


def block_ts(url, n, cache):
    if n not in cache:
        cache[n] = int(rpc(url, "eth_getBlockByNumber", [hex(n), False])["timestamp"], 16)
    return cache[n]


def block_at(url, ts, head, cache):
    """第一个时间戳 ≥ ts 的块（二分）"""
    lo, hi = 1, head
    while lo < hi:
        mid = (lo + hi) // 2
        if block_ts(url, mid, cache) < ts:
            lo = mid + 1
        else:
            hi = mid
    return lo


def scan(c, rec, now):
    url, tok = c["rpc"], c["token"]
    cache = {}
    head = int(rpc(url, "eth_blockNumber", []), 16)
    start = rec.get("最后块")
    if start is None:
        since = max(int(dt.datetime.strptime(c["起算日"], "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp()), now - BACKFILL_DAYS * 86400)
        start = block_at(url, since, head, cache)
    else:
        start += 1
    burns = rec.setdefault("销毁", {})
    span, n = c["跨度"], start
    done = start - 1
    while n <= head and time.time() - T0 < BUDGET:
        e = min(head, n + span - 1)
        try:
            logs = rpc(url, "eth_getLogs", [{"address": tok, "fromBlock": hex(n), "toBlock": hex(e), "topics": [TOPIC_T, None, SINKS]}])
        except Exception as ex:
            if span <= 2000:
                raise
            span //= 2
            print(f"  getLogs 失败，跨度减半 {span}：{str(ex)[:80]}")
            continue
        for lg in logs:
            b = int(lg["blockNumber"], 16)
            k = hkey(block_ts(url, b, cache))
            burns[k] = burns.get(k, 0) + int(lg["data"], 16) / 1e18
        done, n = e, e + 1
    rec["最后块"] = done
    rec["已追到"] = hkey(block_ts(url, done, cache)) if done >= 1 else None
    rec["追平"] = done >= head
    for k in sorted(burns)[:-KEEP_H]:
        burns.pop(k)


def export_site(out, path, hours=168):
    """给页面 JS 的瘦身版：{slug: {s: 符号, h: [[小时, 价, 量, 烧枚], ...最近 hours 小时]}}。每个小时都出一行，没数据的留 null。"""
    import json
    res = {"t": out.get("生成时间UTC"), "p": {}}
    for slug, r in (out.get("平台") or {}).items():
        hs = sorted(r.get("小时") or {})
        if not hs:
            continue
        last = dt.datetime.strptime(hs[-1], "%Y-%m-%dT%H")
        rows = []
        for i in range(hours - 1, -1, -1):
            k = (last - dt.timedelta(hours=i)).strftime("%Y-%m-%dT%H")
            h = (r.get("小时") or {}).get(k) or {}
            b = (r.get("销毁") or {}).get(k)
            ok_b = r.get("已追到") and k <= r["已追到"]
            rows.append([k, h.get("价"), h.get("量"), round(b, 2) if b else (0 if ok_b else None)])
        res["p"][slug] = {"s": r.get("符号"), "ok": bool(r.get("追平")), "h": rows}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, separators=(",", ":"))


def main():
    out = load("onchain/回购小时.json", {}) or {}
    now = int(time.time())
    out["生成时间UTC"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
    pl = out.setdefault("平台", {})
    for slug, c in cfg().items():
        r = pl.setdefault(slug, {})
        r.update({"符号": c["符号"], "供应": c.get("供应")})
        r["错误"] = []
        try:
            hrs = r.setdefault("小时", {})
            for t, o, h, l, cl, v in ohlcv(c, "hour", 1000):
                hrs[hkey(t)] = {"价": cl, "量": round(v, 2)}
            for k in sorted(hrs)[:-KEEP_H]:
                hrs.pop(k)
            r["日线"] = {hkey(t)[:10]: [o, h, l, cl, round(v, 2)] for t, o, h, l, cl, v in ohlcv(c, "day", 180)}
        except Exception as ex:
            r["错误"].append(f"OHLCV：{str(ex)[:120]}")
        try:
            scan(c, r, now)
        except Exception as ex:
            r["错误"].append(f"销毁扫描：{str(ex)[:120]}")
        print(slug, "小时", len(r.get("小时", {})), "日线", len(r.get("日线", {})), "销毁小时", len(r.get("销毁", {})), "追到", r.get("已追到"), r["错误"] or "")
    save("onchain/回购小时.json", out)
    export_site(out, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site", "data", "launchpad", "bb-hourly.json"))


if __name__ == "__main__":
    main()
