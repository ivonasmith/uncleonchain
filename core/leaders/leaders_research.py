"""决策台二级研究维度（L1 公链 M1–M7）的实时计算部分。

全部来自免费公开源，按 UTC 日缓存（同一天只拉一次，小时任务直接复用）：
  SOL/BTC 全历史日线与分位：Binance 现货 SOLBTC 日 K（data-api.binance.vision）
  BTC 涨跌周的条件 Beta：Binance SOLUSDT / BTCUSDT 周 K（2023-01-02 起）
  SOL / BTC 周期高低点：Binance 日 K 最高 / 最低价（盘中极值）
  流通量 / 总量 / 通胀：Solana 主网 RPC getSupply / getInflationRate
取不到的字段写 None，前端显示「待接入」，不拿近似值补。"""
import datetime as dt
import json
import os

try:
    from . import leaders_sources as S
except ImportError:  # 直接运行
    import leaders_sources as S

KL = "https://data-api.binance.vision/api/v3/klines"
C2_START = "2023-01-01"


def klines(sym, interval="1d", start_ms=0):
    out = []
    while True:
        rows = S.http(f"{KL}?symbol={sym}&interval={interval}&limit=1000&startTime={start_ms}")
        if not rows:
            break
        out += rows
        if len(rows) < 1000:
            break
        start_ms = rows[-1][0] + 1
    return [{"d": dt.datetime.fromtimestamp(r[0] / 1000, dt.timezone.utc).strftime("%Y-%m-%d"),
             "h": float(r[2]), "l": float(r[3]), "c": float(r[4]), "close_ms": r[6]} for r in out]


def closed(rows, now_ms):
    """只留已收盘的 K 线。"""
    return [r for r in rows if r["close_ms"] < now_ms]


def pct_rank(vals, x):
    return round(100 * sum(1 for v in vals if v <= x) / len(vals), 1) if vals else None


def quant(vals, q):
    s = sorted(vals)
    if not s:
        return None
    k = (len(s) - 1) * q
    f = int(k)
    c = min(f + 1, len(s) - 1)
    return s[f] + (s[c] - s[f]) * (k - f)


def solbtc_block(rows):
    vals = [r["c"] for r in rows]
    c2 = [r["c"] for r in rows if r["d"] >= C2_START]
    cur = rows[-1]
    qs = {f"p{int(q * 100)}": round(quant(c2, q), 6) for q in (0.1, 0.25, 0.5, 0.75, 0.9)}
    step = 7  # 周采样画图，末点保留
    series = [[r["d"], round(r["c"], 7)] for r in rows[::step]]
    if series[-1][0] != cur["d"]:
        series.append([cur["d"], round(cur["c"], 7)])
    return {"first_date": rows[0]["d"], "days": len(rows), "asof": cur["d"], "value": round(cur["c"], 7),
            "pct_all": pct_rank(vals, cur["c"]), "pct_c2": pct_rank(c2, cur["c"]), "c2_start": C2_START,
            "c2_quantiles": qs, "all_max": round(max(vals), 6), "series": series}


def beta_block(sol_w, btc_w, th=5.0):
    b = {r["d"]: r["c"] for r in btc_w}
    s = {r["d"]: r["c"] for r in sol_w}
    ds = sorted(d for d in b if d in s and d >= "2023-01-02")
    rets = []
    for a, z in zip(ds, ds[1:]):
        rets.append(((b[z] / b[a] - 1) * 100, (s[z] / s[a] - 1) * 100))
    down = [x for x in rets if x[0] < -th]
    up = [x for x in rets if x[0] > th]
    avg = lambda xs, i: sum(x[i] for x in xs) / len(xs) if xs else None

    def side(xs):
        if not xs:
            return {"n": 0, "btc": None, "sol": None, "beta": None}
        bb, ss = avg(xs, 0), avg(xs, 1)
        return {"n": len(xs), "btc": round(bb, 2), "sol": round(ss, 2), "beta": round(ss / bb, 2)}
    return {"weeks": len(rets), "from": ds[0] if ds else None, "to": ds[-1] if ds else None, "threshold_pct": th,
            "down": side(down), "up": side(up)}


def cycle(rows, peak_from, peak_to, trough_to=None):
    seg = [r for r in rows if peak_from <= r["d"] <= peak_to]
    if not seg:
        return None
    pk = max(seg, key=lambda r: r["h"])
    after = [r for r in rows if r["d"] >= pk["d"] and (trough_to is None or r["d"] <= trough_to)]
    tr = min(after, key=lambda r: r["l"])
    return {"peak_date": pk["d"], "peak": pk["h"], "trough_date": tr["d"], "trough": tr["l"],
            "drawdown_pct": round((tr["l"] / pk["h"] - 1) * 100, 2), "ongoing": trough_to is None}


def cycles_block(sol, btc):
    out = {}
    for k, rows in (("SOL", sol), ("BTC", btc)):
        c1 = cycle(rows, "2021-01-01", "2022-06-30", "2023-06-30")
        c2 = cycle(rows, "2023-07-01", "2099-12-31")
        if c1 and c2:
            c2["rally_from_c1_trough_x"] = round(c2["peak"] / c1["trough"], 2)
        out[k] = {"c1": c1, "c2": c2}
    return out


def supply_block():
    try:
        sp = S.rpc("getSupply", [{"excludeNonCirculatingAccountsList": True}])["value"]
        inf = S.rpc("getInflationRate")
        return {"total": round(sp["total"] / 1e9 / 1e6, 2), "circulating": round(sp["circulating"] / 1e9 / 1e6, 2),
                "inflation_pct": round(inf["total"] * 100, 3), "epoch": inf.get("epoch")}
    except Exception as e:  # noqa
        return {"total": None, "circulating": None, "inflation_pct": None, "error": str(e)[:120]}


def build(cache_path, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    day = now.strftime("%Y-%m-%d")
    if os.path.exists(cache_path):
        try:
            c = json.load(open(cache_path, encoding="utf-8"))
            if c.get("day") == day and not c.get("errors"):
                return c
        except Exception:  # noqa
            pass
    now_ms = int(now.timestamp() * 1000)
    out, err = {"day": day, "generated_at_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ")}, []
    try:
        out["solbtc"] = solbtc_block(closed(klines("SOLBTC"), now_ms))
    except Exception as e:  # noqa
        err.append(f"solbtc: {str(e)[:100]}")
    try:
        w0 = int(dt.datetime(2022, 12, 26, tzinfo=dt.timezone.utc).timestamp() * 1000)
        out["beta"] = beta_block(closed(klines("SOLUSDT", "1w", w0), now_ms), closed(klines("BTCUSDT", "1w", w0), now_ms))
    except Exception as e:  # noqa
        err.append(f"beta: {str(e)[:100]}")
    try:
        d0 = int(dt.datetime(2020, 8, 1, tzinfo=dt.timezone.utc).timestamp() * 1000)
        out["cycles"] = cycles_block(klines("SOLUSDT", "1d", d0), klines("BTCUSDT", "1d", d0))
    except Exception as e:  # noqa
        err.append(f"cycles: {str(e)[:100]}")
    out["supply"] = supply_block()
    if out["supply"].get("error"):
        err.append("supply: " + out["supply"]["error"])
    out["errors"] = err
    os.makedirs(os.path.dirname(cache_path), exist_ok=True)
    json.dump(out, open(cache_path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    return out


if __name__ == "__main__":
    r = build("/tmp/claude-0/s/566512621873/scratchpad/research_cache.json")
    print(json.dumps({k: v for k, v in r.items() if k != "solbtc"}, ensure_ascii=False, indent=1)[:3000])
    sb = r.get("solbtc", {})
    print({k: v for k, v in sb.items() if k != "series"}, len(sb.get("series", [])))
