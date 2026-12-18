"""HYPE 单币监控页（/core/hype/，V2.2）采集 + 计算：只写数值，不碰 AI 文本。随 leaders-hourly.yml 每小时跑一次。
  每小时：Hyperliquid Info API —— metaAndAssetCtxs（HYPE 现价 / 资金费率 / 持仓量 / 原生与 HIP-3 24h 成交额）、
          validatorSummaries（Hyper Foundation 5 节点占活跃质押权重）、vaultDetails（HLP 规模）
  每 UTC 日一次（缓存 data/leaders/hype/daily_cache.json）：HYPE 日线 = Hyperliquid candleSnapshot（部署包 HYPE 历史同口径、自 2024-12 起）；
          BTC / SOL 日线 = 币安现货（data-api.binance.vision）
  上游 BTC 宏观：只读本地构建产物 data/core/core_latest.json（BTC 日线日期判断是否过期）+ 解读日志 L1 档位（radar_summary.macro_ref）；不走公网直读。
产出 data/leaders/hype/：baseline / live_price / af_and_hlp / history_ohlc 四份 API JSON（/api/hype/*.json 改写到这里）+ page.json（页面用）。
降级规则：任何一路失败 → 沿用上一份有效值并标 stale: true、data_status = "unknown_pending_refresh"；没有上一份就退回部署包基线；不编、不拿近似值、AI 摘要不许覆盖数值。
人工 / 半自动字段（β、相对 BTC/SOL 超额、AQAv2 到账、AF 账本、ETF、监管）只读基线，各自带 as_of。"""
import datetime as dt, hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEADERS = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(LEADERS))
sys.path.insert(0, HERE)
sys.path.insert(0, LEADERS)
import hype_model as M            # noqa: E402
import leaders_sources as S       # noqa: E402

DATA = os.environ.get("LP_DATA") or os.path.join(ROOT, "data")
OUT = os.environ.get("HYPE_OUT") or os.path.join(DATA, "leaders", "hype")
BASE = M.BASE
HL = "https://api.hyperliquid.xyz/info"
SPOT = ["https://data-api.binance.vision", "https://api.binance.com"]
SINCE = "2024-12-05"             # 部署包 HYPE 日线起点（HL candleSnapshot 最早可取）
ERR = []


def utcnow():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def load(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:  # noqa
        return default


def hl(body):
    r = S.http(HL, body, timeout=45)
    if r is None:
        raise RuntimeError("HL 空响应")
    return r


def day(ms):
    return dt.datetime.fromtimestamp(int(ms) / 1000, dt.timezone.utc).strftime("%Y-%m-%d")


def hype_candles():
    """HL 日线 → [[日期, 开, 高, 低, 收]]，丢掉当天没收完的。"""
    st = int(dt.datetime.fromisoformat(SINCE).replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
    c = hl({"type": "candleSnapshot", "req": {"coin": "HYPE", "interval": "1d", "startTime": st, "endTime": int(utcnow().timestamp() * 1000)}})
    today = utcnow().strftime("%Y-%m-%d")
    return [[day(x["t"]), float(x["o"]), float(x["h"]), float(x["l"]), float(x["c"])] for x in c if day(x["t"]) < today]


def spot_klines(sym):
    start = int(dt.datetime.fromisoformat(SINCE).replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
    today = utcnow().strftime("%Y-%m-%d")
    out, err = [], None
    for b in SPOT:
        try:
            s, out = start, []
            while True:
                k = S.http(f"{b}/api/v3/klines?symbol={sym}&interval=1d&startTime={s}&limit=1000", timeout=45)
                if not k:
                    break
                out += k
                s = k[-1][0] + 86400000
                if len(k) < 1000:
                    break
            return [[day(x[0]), float(x[1]), float(x[2]), float(x[3]), float(x[4])] for x in out if day(x[0]) < today]
        except Exception as e:  # noqa
            err = e
    raise RuntimeError(str(err)[:160])


def daily_cache(now):
    """每 UTC 日只拉一次重数据；某一路失败就保留缓存里的旧值并记 stale。"""
    p = os.path.join(OUT, "daily_cache.json")
    old = load(p, {}) or {}
    day_ = now.strftime("%Y-%m-%d")
    if old.get("day") == day_ and not old.get("errors"):
        return old
    c = {"day": day_, "generated_at_utc": iso(now), "errors": [], "stale": {}, "asof": dict(old.get("asof") or {})}

    def take(key, fn):
        try:
            c[key] = fn()
            c["asof"][key] = iso(now)
        except Exception as e:  # noqa
            c["errors"].append(f"{key}: {str(e)[:140]}")
            if key in old:
                c[key] = old[key]
                c["stale"][key] = True
    take("d_HYPE", hype_candles)
    take("d_BTC", lambda: spot_klines("BTCUSDT"))
    take("d_SOL", lambda: spot_klines("SOLUSDT"))
    os.makedirs(OUT, exist_ok=True)
    json.dump(c, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    ERR.extend(c["errors"])
    return c


def sma(vals, n):
    return sum(vals[-n:]) / n if len(vals) >= n else None


def hourly_hl():
    """一次拿齐：HYPE 现价 / 资金费率 / 持仓；原生 + HIP-3 各 dex 24h 成交额。"""
    m = hl({"type": "metaAndAssetCtxs"})
    names = [u["name"] for u in m[0]["universe"]]
    ctx = m[1][names.index("HYPE")]
    native = sum(float(x.get("dayNtlVlm") or 0) for x in m[1])
    out = {"price": float(ctx["markPx"]), "mid": float(ctx.get("midPx") or ctx["markPx"]), "funding_hourly_pct": round(float(ctx["funding"]) * 100, 6),
           "oi_hype": float(ctx["openInterest"]), "oi_usd": round(float(ctx["openInterest"]) * float(ctx["markPx"])), "native_24h_usd": native}
    hip3 = {}
    for d in hl({"type": "perpDexs"}):
        if not d:
            continue
        try:
            mm = hl({"type": "metaAndAssetCtxs", "dex": d["name"]})
            hip3[d["name"]] = sum(float(x.get("dayNtlVlm") or 0) for x in mm[1])
        except Exception as e:  # noqa
            ERR.append(f"hip3 {d['name']}: {str(e)[:100]}")
    out["hip3_24h_by_dex_usd"] = {k: round(v) for k, v in hip3.items()}
    out["hip3_24h_usd"] = round(sum(hip3.values()))
    return out


def foundation():
    v = hl({"type": "validatorSummaries"})
    act = [x for x in v if x["isActive"]]
    tot = sum(x["stake"] for x in act)
    f = [x for x in act if x["name"].startswith("Hyper Foundation")]
    w = sorted(((x["name"], round(x["stake"] / tot * 100, 3)) for x in f), key=lambda t: t[0])
    cum, k = 0, 0
    for x in sorted(act, key=lambda x: -x["stake"]):
        cum += x["stake"]
        k += 1
        if cum > tot / 3:
            break
    return {"validators_active": len(act), "validators_total": len(v), "foundation_nodes": len(f), "foundation_stake_weight_pct": round(sum(t[1] for t in w), 2),
            "foundation_weights": [{"name": a, "pct": b} for a, b in w], "account_level_one_third_count": k}


def hlp_vault():
    d = hl({"type": "vaultDetails", "vaultAddress": "0xdfc24b077bc1425ad1dea75bcb6f8158e10df303"})
    day_ = next(p[1] for p in d["portfolio"] if p[0] == "day")
    tvl = float(day_["accountValueHistory"][-1][1])
    return {"hlp_tvl_usd_m": round(tvl / 1e6, 2), "hlp_apr_pct": round(float(d.get("apr") or 0) * 100, 2), "vault_closed": bool(d.get("isClosed")), "allow_deposits": bool(d.get("allowDeposits"))}


def upstream(today):
    """BTC 宏观：core_latest.json（本地构建产物）判断新鲜度 + BTC 日线读数；档位读 radar_summary.macro_ref（解读日志 L1，只读）。"""
    cl = load(os.path.join(DATA, "core", "core_latest.json"), {}) or {}
    b = cl.get("btc") or {}
    date = b.get("date") or cl.get("last_complete_day")
    age = (dt.date.fromisoformat(today) - dt.date.fromisoformat(date)).days if date else None
    stale = date is None or age > 2
    m = (load(os.path.join(DATA, "leaders", "current", "radar_summary.json"), {}) or {}).get("macro_ref") or {}
    mp = {"HEADWIND_ALERT": "CONTRACTION", "NEUTRAL": "NEUTRAL", "EXPANSION": "EXPANSION"}
    stale = stale or not m or bool(m.get("stale", True))
    return {"source_path": "local_build_artifact:core_latest.json", "as_of": date, "stale": stale,
            "macro_regime": None if stale else m.get("btc_regime"), "label": None if stale else m.get("label"),
            "btc_proxy_state": None if stale else mp.get(m.get("btc_regime")), "beta_gate": None if stale else m.get("budget_multiplier"),
            "btc_last": b.get("last"), "btc_ma200": b.get("ma200"),
            "display_zh": "上游 BTC 宏观数据过期，待同流水线同步" if stale else (m.get("label") or "—"),
            "note": "只读本地构建产物；本页不重算、不覆盖上游。过期时不显示任何信号。"}


def envelope(body, source, stale, now):
    raw = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    env = {"schema_version": M.SCHEMA, "as_of_utc": iso(now), "stale": bool(stale), "source": source, "raw_hash": "sha256:" + hashlib.sha256(raw).hexdigest()}
    if stale:
        env["data_status"] = "unknown_pending_refresh"
    return dict(env, **body)


def main():
    now = utcnow()
    today = now.strftime("%Y-%m-%d")
    os.makedirs(OUT, exist_ok=True)
    bad = M.check_params()
    if bad:
        raise SystemExit("基线与部署包计算引擎不一致：" + "; ".join(bad))
    prev = load(os.path.join(OUT, "page.json"), {}) or {}
    C = daily_cache(now)
    ms = BASE["market_snapshot"]
    sv = BASE["survival_layer_m3"]
    te = BASE["three_engines_and_af"]

    # ---- 每小时：HL 三个接口（各自失败各自沿用旧值）
    hr, st_hr = None, False
    try:
        hr = hourly_hl()
    except Exception as e:  # noqa
        ERR.append(f"metaAndAssetCtxs: {str(e)[:140]}")
        hr = dict((prev.get("live") or {}).get("hl") or {})
        st_hr = True
    fn, st_fn = None, False
    try:
        fn = foundation()
    except Exception as e:  # noqa
        ERR.append(f"validatorSummaries: {str(e)[:140]}")
        fn = dict((prev.get("af_and_hlp") or {}).get("validators") or {})
        st_fn = True
    hv, st_hv = None, False
    try:
        hv = hlp_vault()
    except Exception as e:  # noqa
        ERR.append(f"vaultDetails: {str(e)[:140]}")
        hv = dict((prev.get("af_and_hlp") or {}).get("hlp") or {})
        st_hv = True

    # ---- 现价：HL 标记价；失败退回上次值，再退回基线快照价
    price, price_src, st_px = None, "Hyperliquid metaAndAssetCtxs markPx", False
    if hr.get("price"):
        price = hr["price"]
    elif (prev.get("live") or {}).get("price_usd"):
        price, st_px = prev["live"]["price_usd"], True
    else:
        price, st_px, price_src = ms["price_usd"], True, "hype_baseline_v2.2.json（快照价）"
    st_px = st_px or st_hr

    # ---- 日线 / 200D MA
    hd = C.get("d_HYPE") or []
    kl_stale = bool(C["stale"].get("d_HYPE") or C["stale"].get("d_BTC") or C["stale"].get("d_SOL")) or not hd
    closes = [r[4] for r in hd]
    ma200 = sma(closes, 200)
    dev_ma = round((price / ma200 - 1) * 100, 2) if ma200 else None
    ev = M.evaluate(price)
    ath = max(ms["ath_intraday_usd"], price)
    up = upstream(today)
    ga = M.gate_view()

    # ---- HIP-3 量价（成交额占比实时；协议净费贡献代理 5.99% 是部署包人工口径，沿用并标 as_of）
    hip3_share = None
    if hr.get("native_24h_usd") is not None and hr.get("hip3_24h_usd") is not None and (hr["native_24h_usd"] + hr["hip3_24h_usd"]) > 0:
        hip3_share = round(hr["hip3_24h_usd"] / (hr["native_24h_usd"] + hr["hip3_24h_usd"]) * 100, 2)

    live = {"price_usd": round(price, 3), "observed_at_utc": iso(now), "source": price_src, "stale": st_px,
            "ma200_usd": round(ma200, 3) if ma200 else None, "ma200_deviation_pct": dev_ma, "drawdown_from_ath_pct": round((price / ath - 1) * 100, 2), "ath_intraday_usd": ath,
            "holder_yield_h_30d_ann_pct": ev["holder_yield_h_30d_ann_pct"], "holder_yield_note": "H = 近 365 日回购额（部署包 12-17 快照，$1,008.44M）÷ 现价 × 经济流通市值；回购额沿用快照，现价实时。",
            "model_a_state": ev["model_a_state"], "funding_hourly_pct": hr.get("funding_hourly_pct"), "perp_oi_hype_usd": hr.get("oi_usd"),
            "hl": hr, "hip3_volume_share_live_pct": hip3_share}
    live_api = envelope({"live": live, "evaluation": ev, "gate": ga, "upstream": up}, "Hyperliquid Info API + hype_v2.2_valuation_calc", st_px or kl_stale, now)

    val = dict(BASE["sotp_valuation"]["conditional_floor_unverified"])      # 数值保留供悬浮提示引用；render 由门禁决定（floor_render=false 时前端不画线）
    val["render"] = ga["floor_render"]
    ledger = {"af": {k: te[k] for k in ("af_hype_balance", "af_usdc_balance", "af_30d_daily_hype", "af_30d_daily_usd", "af_90d_daily_hype_est", "af_90d_daily_usd_est", "af_archived_ledger_entries", "af_archived_outflows")},
              "aqav2": {k: te[k] for k in ("aqav2_receipts", "aqav2_mean_usdc", "aqav2_annualized_usd_m", "aqav2_next_expected", "aqav2_rate_stress")}, "as_of_utc": BASE["as_of_utc"], "source": "hype_baseline_v2.2.json（部署包 12-17 取证，AF 账本为归档快照）"}
    afh_api = envelope({"validators": {**fn, "baseline_foundation_stake_weight_pct": sv["foundation_stake_weight_pct"], "stale": st_fn},
                        "hlp": {**hv, "baseline_hlp_tvl_usd_m": sv["hlp_tvl_usd_m"], "stale": st_hv},
                        "perps_24h": {"native_usd": hr.get("native_24h_usd"), "hip3_usd": hr.get("hip3_24h_usd"), "hip3_by_dex_usd": hr.get("hip3_24h_by_dex_usd"),
                                      "hip3_volume_share_pct_live": hip3_share, "hip3_volume_share_pct_baseline": te["hip3_volume_share_pct"],
                                      "af_net_contribution_proxy_pct_baseline": te["hip3_af_net_contribution_proxy_pct"], "scissors_gap_pp_baseline": te["hip3_scissors_gap_pp"],
                                      "growth_mode_volume_pct_baseline": te["trade_xyz_growth_mode_volume_pct"], "stale": st_hr},
                        "ledger": ledger, "conditional_floor": val, "floor_render": ga["floor_render"]},
                       "Hyperliquid Info API (validatorSummaries / vaultDetails / metaAndAssetCtxs) + baseline", st_hr or st_fn or st_hv, now)
    r4 = lambda x: float(f"{x:.6g}")
    hist_api = envelope({"interval": "1d", "columns": ["date_utc", "open", "high", "low", "close"], "hype": hd, "btc": C.get("d_BTC") or [], "sol": C.get("d_SOL") or [],
                         "asof": C["asof"], "note": "已收盘 UTC 日线；HYPE = Hyperliquid candleSnapshot，BTC / SOL = 币安现货。"}, "Hyperliquid candleSnapshot + Binance spot", kl_stale, now)
    base_api = envelope({"baseline": BASE}, "hype_baseline_v2.2.json（部署包 V2.2 唯一基线）", False, now)
    for k, v in (("baseline", base_api), ("live_price", live_api), ("af_and_hlp", afh_api), ("history_ohlc", hist_api)):
        json.dump(v, open(os.path.join(OUT, k + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=None if k == "history_ohlc" else 1)

    # ---- 页面数据（图表只带收盘）
    ser = lambda rows: [[r[0], r4(r[4])] for r in rows]
    page = {"schema_version": M.SCHEMA, "generated_at_utc": iso(now), "valid_until_utc": iso(now + dt.timedelta(hours=2)), "errors": ERR,
            "live": live, "gate": ga, "upstream": up, "ruler": M.ruler(ev), "eval": ev, "sim": M.sim_params(),
            "af_and_hlp": afh_api, "series": {"hype": ser(hd), "btc": ser(C.get("d_BTC") or []), "sol": ser(C.get("d_SOL") or []), "stale": kl_stale, "asof": C["asof"].get("d_HYPE")},
            "base": {k: BASE[k] for k in BASE if k not in ("sotp_valuation", "price_framework_zones")}, "base_sotp": {k: v for k, v in BASE["sotp_valuation"].items() if k != "conditional_floor_unverified"},
            "conditional_floor": val}
    json.dump(page, open(os.path.join(OUT, "page.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"[HYPE V2.2] {iso(now)}  price={live['price_usd']}  MA200 偏离={dev_ma}%  H={live['holder_yield_h_30d_ann_pct']}%  state={ev['model_a_state']}  gate={ga['gate_status']}  floor_render={ga['floor_render']}")
    print(f"  Foundation={fn.get('foundation_stake_weight_pct')}%  HLP TVL=${hv.get('hlp_tvl_usd_m')}M  HIP-3 量占比(实时)={hip3_share}%  上游宏观 stale={up['stale']}")
    if ERR:
        print("  取数失败（已沿用旧值并标 stale）:", *ERR, sep="\n   - ")


if __name__ == "__main__":
    main()
