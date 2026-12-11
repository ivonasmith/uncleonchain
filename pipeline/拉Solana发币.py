#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发射台 · Solana 平台逐日发币数（日更，跑日更.py 里在 拉回购维度 之后）→ data/onchain/Solana发币.json

config/launchpad_solana_launch.json：slug → 账户（每发一个币必有签名的账户）。拉该账户 getSignaturesForAddress（Alchemy Solana，env ALCHEMY_KEY；
没 key 就整步跳过），只数成功交易，按 UTC 日计数。增量：记「已追到日」，首跑回补 14 天；只存完整日（翻页没翻到起算时刻的，最老那天不算）。
口径 = 该账户的成功交易数（下限，不是去重后的币数），页面标「待接入」直到有数。预算 BUDGET 秒，翻不完下次接着。
"""
import os, sys, time, json, datetime as dt
from common import post_json, load, save, DATA

BUDGET = int(os.environ.get("SOL_BUDGET", "480"))
BACK = 14
T0 = time.time()
OUT = "onchain/Solana发币.json"


def day(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d")


def main():
    key = (os.environ.get("ALCHEMY_KEY") or "").strip()
    if not key:
        print("  没配 ALCHEMY_KEY，跳过 Solana 发币计数")
        return
    url = f"https://solana-mainnet.g.alchemy.com/v2/{key}"
    cfg = {k: v for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "launchpad_solana_launch.json"), encoding="utf-8")).items() if not k.startswith("_")}
    db = load(OUT, {}) or {}
    plat = db.setdefault("平台", {})
    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    for slug, c in cfg.items():
        rec = plat.setdefault(slug, {"账户": c["账户"], "逐日": {}})
        done = rec.get("已追到")        # 最后一个已存的完整日
        start_day = (dt.datetime.strptime(done, "%Y-%m-%d") + dt.timedelta(days=1)).strftime("%Y-%m-%d") if done else (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=BACK)).strftime("%Y-%m-%d")
        start_ts = int(dt.datetime.strptime(start_day, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp())
        cnt, before, oldest, reached = {}, None, None, False
        while time.time() - T0 < BUDGET:
            opts = {"limit": 1000}
            if before:
                opts["before"] = before
            try:
                r = post_json(url, {"jsonrpc": "2.0", "id": 1, "method": "getSignaturesForAddress", "params": [c["账户"], opts]}, tries=3).get("result") or []
            except Exception as e:  # noqa
                print(f"  ⚠️ {slug}：RPC 失败 {str(e)[:60]}")
                break
            if not r:
                reached = True
                break
            for x in r:
                bt = x.get("blockTime")
                if not bt:
                    continue
                oldest = bt if oldest is None else min(oldest, bt)
                if bt >= start_ts and day(bt) < today and not x.get("err"):
                    cnt[day(bt)] = cnt.get(day(bt), 0) + 1
            before = r[-1]["signature"]
            if oldest is not None and oldest < start_ts:
                reached = True
                break
        if oldest is None:
            continue
        # 完整日：从起算日（翻到了起算时刻）或最老那天的次日（没翻完）到昨天
        first = start_day if reached else day(oldest + 86400)
        d = dt.datetime.strptime(first, "%Y-%m-%d")
        yest = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).strftime("%Y-%m-%d")
        while d.strftime("%Y-%m-%d") <= yest:
            k = d.strftime("%Y-%m-%d")
            if k >= start_day:
                rec["逐日"][k] = cnt.get(k, 0)
                rec["已追到"] = k
            d += dt.timedelta(days=1)
        print(f"  {slug}：已追到 {rec.get('已追到')}，近 3 日 {[rec['逐日'].get(k) for k in sorted(rec['逐日'])[-3:]]}")
    import datetime
    db["生成时间UTC"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")
    save(OUT, db)


if __name__ == "__main__":
    main()
