#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发射台 · 平台币日线与链上回购销毁（日更，跑日更.py 里在 拉平台深度 之后）→ data/onchain/回购日度.json

config/launchpad_buyback.json 里每个平台币：
  · 日线 OHLCV（GeckoTerminal 最深池，最近 180 根）：收盘价 + 池子成交量
  · 销毁枚数（逐日）："销毁源" = "链上" 才扫：Transfer → dEaD / 0x0，按区块时间归 UTC 日，增量（记最后块），首次回补到「起算日」。
    PONS 已有 读销毁.py 的日界口径（销毁逐日.json），这里不重复扫。
不存小时数据（大叔 12-04：小时记录价值不大）。拿不到的日子留空不补 0；追到的那天不算完整日。
"""
import os, sys, time, json, datetime as dt
from common import get, post_json, load, save

BUDGET = int(os.environ.get("BB_BUDGET", "600"))
TOPIC_T = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
SINKS = ["0x" + "0" * 24 + "000000000000000000000000000000000000dead", "0x" + "0" * 64]
T0 = time.time()


def cfg():
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "launchpad_buyback.json")
    return {k: v for k, v in json.load(open(p, encoding="utf-8")).items() if not k.startswith("_")}


def dkey(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d")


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
    lo, hi = 1, head
    while lo < hi:
        mid = (lo + hi) // 2
        if block_ts(url, mid, cache) < ts:
            lo = mid + 1
        else:
            hi = mid
    return lo


def scan(c, rec):
    url, tok, cache = c["rpc"], c["token"], {}
    head = int(rpc(url, "eth_blockNumber", []), 16)
    start = rec.get("最后块")
    if start is None:
        since = int(dt.datetime.strptime(c["起算日"], "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp())
        start = block_at(url, since, head, cache)
    else:
        start += 1
    burns = rec.setdefault("销毁", {})
    span, n, done = c["跨度"], start, start - 1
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
            k = dkey(block_ts(url, int(lg["blockNumber"], 16), cache))
            burns[k] = burns.get(k, 0) + int(lg["data"], 16) / 1e18
        done, n = e, e + 1
    rec["最后块"] = done
    rec["已追到"] = dkey(block_ts(url, done, cache)) if done >= 1 else None     # 这一天还没追完，不算完整日
    rec["追平"] = done >= head


def main():
    out = load("onchain/回购日度.json", {}) or {}
    out["生成时间UTC"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
    pl = out.setdefault("平台", {})
    for slug, c in cfg().items():
        r = pl.setdefault(slug, {})
        r.update({"符号": c["符号"], "供应": c.get("供应"), "错误": []})
        try:
            d = get(f"https://api.geckoterminal.com/api/v2/networks/{c['gt链']}/pools/{c['pool']}/ohlcv/day?aggregate=1&limit=180&currency=usd&token=base", timeout=40, tries=3)
            r["日线"] = {dkey(t): [o, h, l, cl, round(v, 2)] for t, o, h, l, cl, v in (d.get("data") or {}).get("attributes", {}).get("ohlcv_list") or []}
        except Exception as ex:
            r["错误"].append(f"日线：{str(ex)[:120]}")
        if c.get("销毁源") == "链上":
            try:
                scan(c, r)
            except Exception as ex:
                r["错误"].append(f"销毁扫描：{str(ex)[:120]}")
        print(slug, "日线", len(r.get("日线", {})), "销毁天", len(r.get("销毁", {})), "追到", r.get("已追到"), r["错误"] or "")
    save("onchain/回购日度.json", out)


if __name__ == "__main__":
    main()
