"""山寨篮子成员的流通市值（CoinGecko），给「市值加权（单币封顶 10%）」山寨指数用（大叔 11-30 定：和等权指数并行记录）。

python3 leg/alt_caps.py            # 日更：给当前 + 最近一年进过篮子的币补市值（新币自动补近 365 天，老币只补缺的日子）
python3 leg/alt_caps.py --backfill # 全部重补近 365 天（CoinGecko 免费接口最多给 365 天）

→ data/leg/alt_caps_history.json（自录数据，只追加不回改；早于 365 天的市值免费接口拿不到，丢了补不回来，见 docs/备份方案.md）
  {"map": {代码: {"id": gecko id, "n": 同代码候选数}}, "caps": {代码: {日期: 流通市值美元}}}
日期口径：CoinGecko 每日点在 UTC 0 点，记为前一天的收盘（和币安日线收盘对齐）。
代码 → gecko id：/coins/markets?symbols=…&include_tokens=top 取同代码里市值最大的那个；对不上的不猜，不进市值加权。
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "leg", "alt_caps_history.json")
API = "https://api.coingecko.com/api/v3"
PAUSE = 6.5            # 免费接口约每分钟 10 次，留余量
OVERRIDE = {"TON": "the-open-network", "EPIC": "epic-chain"}   # 11-30 核对：同代码市值最大的不是币安上那个（价格对不上）


def binance_last():
    """币安最近收盘（leg/leg_alt_cache.csv），用来挑同代码候选里价格对得上的那个。"""
    try:
        sys.path.insert(0, os.path.join(ROOT, "leg"))
        import leg_data as L
        return {k: v[max(v)][0] for k, v in L.load_alt_cache().items() if v}
    except Exception:  # noqa
        return {}


def get(url, tries=4):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "uncleonchain-research", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except Exception as e:  # noqa
            if k == tries - 1:
                raise
            time.sleep(20 * (k + 1) if "429" in str(e) else 5)


def members_wanted():
    """当前篮子 + 最近 400 天进过篮子的币（从 leg_latest 的 basket 和 leg_history 的进出记录取）。"""
    out = set()
    try:
        lt = json.load(open(os.path.join(ROOT, "data", "leg", "leg_latest.json"), encoding="utf-8"))
        out |= {m["symbol"] for m in ((lt.get("alt_leg") or {}).get("basket") or {}).get("members") or []}
    except Exception:  # noqa
        pass
    try:
        h = json.load(open(os.path.join(ROOT, "data", "leg", "leg_history.json"), encoding="utf-8"))
        since = (dt.date.today() - dt.timedelta(days=400)).isoformat()
        out |= {e["symbol"] for e in (((h.get("alt") or {}).get("basket") or {}).get("changes") or []) if e.get("date", "") >= since}
    except Exception:  # noqa
        pass
    return sorted(out)


def main():
    backfill = "--backfill" in sys.argv
    db = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {"map": {}, "caps": {}}
    db.setdefault("_说明", "山寨篮子成员流通市值（CoinGecko），日期 = 该日 UTC 收盘；自录只追加。leg/alt_caps.py 生成。")
    want = members_wanted()
    if not want:
        print("⚠ 没读到篮子成员，跳过")
        return
    # 1) 代码 → gecko id（只查没映射过的）
    for s, gid in OVERRIDE.items():   # 人工改过的映射：旧的错映射连同市值一起作废重补
        if s in db["map"] and db["map"][s].get("id") != gid:
            db["map"].pop(s); db["caps"].pop(s, None)
    need = [s for s in want if s not in db["map"]]
    last = binance_last() if need else {}
    for i in range(0, len(need), 40):
        chunk = need[i:i + 40]
        rows = get(f"{API}/coins/markets?vs_currency=usd&symbols={','.join(s.lower() for s in chunk)}&include_tokens=all&per_page=250")
        for s in chunk:
            cand = [r for r in rows if (r.get("symbol") or "").upper() == s and r.get("market_cap")]
            if s in OVERRIDE:
                db["map"][s] = {"id": OVERRIDE[s], "n": len(cand), "how": "manual"}
            elif cand:
                px = last.get(s)
                ok = [r for r in cand if px and r.get("current_price") and 0.8 < r["current_price"] / px < 1.25]
                best = max(ok or cand, key=lambda r: r["market_cap"])
                db["map"][s] = {"id": best["id"], "n": len(cand), "how": "price" if ok else "top-cap"}
            else:
                db["map"][s] = {"id": None, "n": 0}
        time.sleep(PAUSE)
    # 2) 当天：一次取全部成员的现值（日更主路径，便宜）
    ids = {v["id"]: s for s, v in db["map"].items() if v.get("id") and s in want}
    today = dt.datetime.now(dt.timezone.utc).date()
    for i in range(0, len(ids), 200):
        part = list(ids)[i:i + 200]
        rows = get(f"{API}/coins/markets?vs_currency=usd&ids={','.join(part)}&per_page=250")
        for r in rows:
            s = ids.get(r["id"])
            if s and r.get("market_cap"):
                db["caps"].setdefault(s, {})[(today - dt.timedelta(days=1)).isoformat()] = round(r["market_cap"])
        time.sleep(PAUSE)
    # 3) 历史：新币或 --backfill 补近 365 天
    n_hist = 0
    for gid, s in ids.items():
        have = db["caps"].get(s) or {}
        done = (db.setdefault("hist_done", {})).get(s)
        if not backfill and (len(have) >= 300 or (done and done >= (today - dt.timedelta(days=30)).isoformat())):
            continue   # 已补过（新币历史本来就短）：30 天内不重复补
        try:
            j = get(f"{API}/coins/{gid}/market_chart?vs_currency=usd&days=365&interval=daily")
        except Exception as e:  # noqa
            print(f"  ⚠ {s} 历史市值没取到：{e}")
            continue
        for ts, cap in j.get("market_caps") or []:
            d = (dt.datetime.fromtimestamp(ts / 1000, dt.timezone.utc).date() - dt.timedelta(days=1)).isoformat()
            if cap and d not in have:
                have[d] = round(cap)
        db["caps"][s] = dict(sorted(have.items()))
        db["hist_done"][s] = today.isoformat()
        n_hist += 1
        time.sleep(PAUSE)
    db["updated_utc"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(db, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    miss = [s for s in want if not (db["map"].get(s) or {}).get("id")]
    print(f"山寨市值：{len(want)} 个币，映射到 {len(want) - len(miss)} 个；补历史 {n_hist} 个；对不上：{', '.join(miss) or '无'}")


if __name__ == "__main__":
    main()
