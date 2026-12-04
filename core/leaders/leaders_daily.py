"""龙头选币·核心标的决策台日更：取数 → 引擎 → 单币详情 JSON → 投影总表 → 校验 → 原子切换。
单一权威计算：同一 snapshot_id 先产出全部 coins/<id>.json，再由它们投影 radar_summary.json；总表字段只来自详情，不另算。
产出 data/leaders/current/{radar_summary.json, coins/<asset_id>.json}（目录整体换指针）。取不到的源标「待接入 / 过期」，不编数。"""
import csv, datetime as dt, glob, io, json, os, shutil, sys, urllib.error, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import leaders_engine as E          # noqa: E402
import leaders_events as EV         # noqa: E402

DATA = os.environ.get("LP_DATA") or os.path.join(ROOT, "data")
OUT = os.environ.get("LEADERS_OUT") or os.path.join(DATA, "leaders")
SPOT = ["https://data-api.binance.vision", "https://api.binance.com"]
ARCH = "https://data.binance.vision"
UA = {"User-Agent": "uncleonchain-leaders/1.0"}
CFG = json.load(open(os.path.join(HERE, "leaders_config.json"), encoding="utf-8"))
ERR = []


def utcnow():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def get(url, raw=False, tries=2, timeout=25):
    err = None
    for _ in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                b = r.read()
                return b if raw else json.loads(b)
        except urllib.error.HTTPError as e:
            err = e
            if e.code in (400, 404):
                return None
        except Exception as e:  # noqa
            err = e
    raise RuntimeError(f"{url[:100]}: {err}")


def spot(path):
    err = None
    for h in SPOT:
        try:
            return get(h + path)
        except Exception as e:  # noqa
            err = e
    raise RuntimeError(err)


def sma(a, n):
    return sum(a[-n:]) / n if len(a) >= n else None


def rsi(c, n=14):
    if len(c) < n + 1:
        return None
    g = [max(c[i] - c[i - 1], 0) for i in range(1, len(c))]
    l = [max(c[i - 1] - c[i], 0) for i in range(1, len(c))]
    ag, al = sum(g[:n]) / n, sum(l[:n]) / n
    for i in range(n, len(g)):
        ag, al = (ag * (n - 1) + g[i]) / n, (al * (n - 1) + l[i]) / n
    return 100.0 if al == 0 else 100 - 100 / (1 + ag / al)


def closes(sym, limit=120):
    """日线收盘（UTC 日），去掉未收盘的当天。返回 (dates, closes)。"""
    k = spot(f"/api/v3/klines?symbol={sym}&interval=1d&limit={limit}")
    today = utcnow().strftime("%Y-%m-%d")
    rows = [(dt.datetime.fromtimestamp(x[0] / 1000, dt.timezone.utc).strftime("%Y-%m-%d"), float(x[4])) for x in k]
    rows = [r for r in rows if r[0] < today]
    return [r[0] for r in rows], [r[1] for r in rows]


def oi_series(sym, days=9):
    """永续未平仓价值（data.binance.vision 日度 metrics，滞后约 1 天）。返回 [(date, oi_usd)]。"""
    out, d = [], utcnow().date()
    for i in range(1, days + 3):
        day = (d - dt.timedelta(days=i)).strftime("%Y-%m-%d")
        try:
            b = get(f"{ARCH}/data/futures/um/daily/metrics/{sym}/{sym}-metrics-{day}.zip", raw=True)
        except Exception:  # noqa
            continue
        if not b:
            continue
        try:
            z = zipfile.ZipFile(io.BytesIO(b))
            rows = list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]))))
            out.append((day, float(rows[-1]["sum_open_interest_value"])))
        except Exception:  # noqa
            continue
        if len(out) >= days:
            break
    return sorted(out)


def stable_series(chain):
    r = get(f"https://stablecoins.llama.fi/stablecoincharts/{chain}", timeout=60)
    return [(dt.datetime.fromtimestamp(int(x["date"]), dt.timezone.utc).strftime("%Y-%m-%d"), (x.get("totalCirculatingUSD") or {}).get("peggedUSD")) for x in (r or [])]


def macro_ref(now):
    """上游 BTC 宏观档位：读最新一份日志里 L1 层结论（和宏观页同一口径）。读不到 / 数据不足 → available False（P0）。"""
    fs = sorted(glob.glob(os.path.join(DATA, "解读日志", "日", "*.json")))
    if not fs:
        return {"available": False, "btc_regime": None, "label": "宏观读数不可用", "multiplier": None, "observed_at_utc": None, "age_h": None, "stale": True}
    lg = json.load(open(fs[-1], encoding="utf-8"))
    obs = (lg.get("生成时间UTC") or "").replace(" ", "T") + ":00Z"
    try:
        age = (now - dt.datetime.strptime(obs, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)).total_seconds() / 3600
    except ValueError:
        age = None
    l1 = next((x for x in lg.get("层", []) if x.get("层") == 1), {}).get("结论") or ""
    key = next((CFG["macro_map"][k] for k in sorted(CFG["macro_map"], key=len, reverse=True) if l1.startswith(k)), None)
    b = CFG["macro_budget"].get(key) if key else None
    return {"available": bool(b), "btc_regime": key, "label": b["label"] if b else f"宏观读数不可用（L1：{l1 or '无'}）",
            "multiplier": b["multiplier"] if b else None, "observed_at_utc": obs, "age_h": age,
            "stale": (not b) or age is None or age > CFG["macro_stale_hours"]}


def r_layer(asset, now):
    out = []
    age = (now - dt.datetime.strptime(asset["last_reviewed_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)).days
    for r in asset["r_layer"]:
        r = {k: v for k, v in r.items() if not k.startswith("_")}
        r.setdefault("is_known_structural", False)
        if r["status"] == "AUTO_ANCHOR_AGE":
            r["status"] = "GREEN" if age <= 90 else "YELLOW" if age <= CFG["anchor_stale_days"] else "RED"
            r["reading"] = f"估值锚距上次复核 {age} 天（超 {CFG['anchor_stale_days']} 天转数据过期）"
        r["is_veto"] = False
        out.append(r)
    return out, age


def build_asset(asset, now, mref, prev_state):
    sym = asset["symbol"]
    stale = []
    px, px_obs = None, None
    try:
        t = spot(f"/api/v3/ticker/price?symbol={asset['binance_spot']}")
        px, px_obs = float(t["price"]), utcnow()
    except Exception as e:  # noqa
        ERR.append(f"{sym} 现价：{e}")
        stale.append("price")
    dates, cl, rdates, rcl = [], [], [], []
    try:
        dates, cl = closes(asset["binance_spot"])
        rdates, rcl = closes(asset["binance_ratio"])
    except Exception as e:  # noqa
        ERR.append(f"{sym} 日线：{e}")
        stale.append("klines")
    ma50 = sma(cl, 50)
    rma30 = sma(rcl, 30)
    close = cl[-1] if cl else None
    r7 = (cl[-1] / cl[-8] - 1) * 100 if len(cl) >= 8 else None
    ratio7 = (rcl[-1] / rcl[-8] - 1) * 100 if len(rcl) >= 8 else None
    ratio30 = (rcl[-1] / rcl[-31] - 1) * 100 if len(rcl) >= 31 else None
    rsi14 = rsi(cl)
    # --- 3 桶
    oi = []
    try:
        oi = oi_series(asset["binance_perp"])
    except Exception as e:  # noqa
        ERR.append(f"{sym} OI：{e}")
    oi7 = (oi[-1][1] / oi[-8][1] - 1) * 100 if len(oi) >= 8 else None
    if oi7 is None:
        stale.append("oi")
    stab = []
    try:
        stab = [x for x in stable_series(asset["llama_stable_chain"]) if x[1]]
    except Exception as e:  # noqa
        ERR.append(f"{sym} 稳定币：{e}")
    st7 = (stab[-1][1] / stab[-8][1] - 1) * 100 if len(stab) >= 8 else None
    if st7 is None:
        stale.append("stablecoin")
    flow = asset["manual_signals"]["flow"]
    buckets = [
        {"bucket": "FLOW", "name": "资金流桶", "status": flow["status"], "summary": flow["summary"]},
        {"bucket": "LEVERAGE", "name": "杠杆桶", "status": "NA" if oi7 is None else "GREEN" if oi7 <= -10 else "RED" if oi7 >= 20 else "YELLOW",
         "summary": "永续未平仓 7 日变化待接入（资金费率、清算额源待接入）" if oi7 is None else f"永续未平仓 7 日 {oi7:+.1f}%（截至 {oi[-1][0]}）；资金费率、清算额待接入"},
        {"bucket": "FUNDAMENTAL", "name": "基本面桶", "status": "NA" if st7 is None else "GREEN" if st7 >= 1 else "RED" if st7 <= -1 else "YELLOW",
         "summary": "链上稳定币供给待接入" if st7 is None else f"链上稳定币供给 7 日 {st7:+.2f}%（截至 {stab[-1][0]}）；非 Meme REV 待接入"},
    ]
    sig = {"rsi": None if rsi14 is None else rsi14 >= 75,
           "ma50": None if not (ma50 and close) else close / ma50 - 1 >= 0.40,
           "r7": None if r7 is None else r7 >= 40,
           "ratio30": None if ratio30 is None else ratio30 >= 40,
           "oi7": None if oi7 is None else oi7 >= 50,
           "stable7": None if (st7 is None or r7 is None) else (st7 >= 5 and r7 >= 25)}
    rl, anchor_age = r_layer(asset, now)
    known = sum(1 for r in rl if r["status"] == "RED" and r["is_known_structural"])
    dyn = sum(1 for r in rl if r["status"] == "RED" and not r["is_known_structural"])
    cfg = dict(CFG, **{k: asset[k] for k in ("anchors", "tier_trigger_prices", "base_cap_pct", "r_discount_per_red", "ev_cap_multiple", "ratio_7d_max_drop_pct", "overheat")})
    inp = {"price": px, "close": close, "price_age_h": 0 if px_obs else None,
           "macro": {"available": mref["available"], "multiplier": mref["multiplier"] or 0, "age_h": mref["age_h"]},
           "anchor_age_d": anchor_age, "new_dynamic_reds": dyn, "known_structural_reds": known, "fatal": [f for f in asset["fatal_candidates"] if f.get("active")],
           "ratio7_pct": ratio7, "above_ma50": None if not (ma50 and close) else close > ma50,
           "ratio_above_ma30": None if not (rma30 and rcl) else rcl[-1] > rma30,
           "buckets": {b["bucket"]: b["status"] for b in buckets}, "overheat": sig}
    res = E.evaluate(inp, cfg, prev_state)
    return dict(asset=asset, cfg=cfg, res=res, px=px, px_obs=px_obs, close=close, close_date=dates[-1] if dates else None, buckets=buckets,
                rl=rl, known=known, dyn=dyn, stale=stale, ratio7=ratio7, ma50=ma50, ratio_ma30=rma30, ratio_last=rcl[-1] if rcl else None,
                r7=r7, rsi=rsi14, anchor_age=anchor_age, sig=sig, mref=mref)


def pub(state):
    ic, label, guide = E.PUBLIC[state]
    return label, guide


def one_liner(x, nxt_label, pct, mult):
    st, a = x["res"]["state"], x["cfg"]["anchors"]
    rc = x["res"]["reason_codes"]
    m = x["mref"]
    mtxt = f"当前宏观{m['label']}" if m["available"] else "宏观读数不可用"
    if st == "INSUFFICIENT_DATA":
        why = {"PRICE_MISSING": "现价缺失", "PRICE_STALE": "现价超 2 小时未更新", "MACRO_STALE": "宏观读数过期或不可用（BTC 宏观档位需 48 小时内有效）", "ANCHOR_STALE": "估值锚超 120 天未复核"}
        return "、".join(why.get(c, c) for c in rc) + "，暂不出信号"
    if st == "VETO_OR_BREACH":
        return "现价跌破压力底 ($%.2f)，赔率不再计算，参考暂停新增并重审论点" % a["stress_floor"] if "STRESS_BREACHED" in rc else "致命候选事件或新增红灯 ≥ 2，待人工 48 小时内确认或解除"
    if st == "TAKE_PROFIT_ZONE":
        return "现价进入过热 / 兑现观察区，参考分档兑现节奏（${:.0f} / ${:.0f} / ${:.0f}）".format(*a["take_profit_tiers"])
    if st == "LEFT_VALUE_ZONE":
        return f"已进入左侧参考区，修正盈亏比 {E.rr_display(x['rr']) or '—'}；{mtxt}，参考权重按 {mult}x 折算"
    if st == "RIGHT_TREND_ZONE":
        return f"宏观、均线与信号桶共振；{mtxt}，参考补足至框架上限"
    tail = f"；{mtxt}，若触发参考按 {mult}x 预算折算" if m["available"] and mult is not None else ""
    if pct is not None and nxt_label:
        return f"距{nxt_label}还差 {pct:+.2f}%{tail}"
    fl = x["fs"]
    if fl == "FLOOR_BREACHED":
        return f"现价已在熊底 (${a['bear_floor']}) 之下，暂停按熊底点亮左侧参考；按压力底 ($%.0f) 另列参考赔率" % a["stress_floor"]
    return "条件未齐：" + "、".join({"RR_BELOW_3_0": "修正盈亏比 < 3:1", "DYNAMIC_REDS": "动态红灯过多", "SOLBTC_7D_DROP": "7 日相对 BTC 跌幅过大", "EV_CAP_EXCEEDED": "超出估值帽（EV/P < 1.5x）", "CONDITIONS_NOT_MET": "趋势共振条件未齐"}.get(c, c) for c in x["res"]["reason_codes"]) + tail


def project(x, snap, gen, valid, event):
    a, asset = x["cfg"]["anchors"], x["asset"]
    p = x["px"]
    fs = E.floor_status(p, a)
    rr = E.rr_adj(p, a)
    x["rr"], x["fs"] = rr, fs
    tiers = [{"tier": t["tier"], "name": t["name"], "trigger_price": asset["tier_trigger_prices"][i], "rr_adj": t["rr_adj"], "base_weight_pct": t["base_weight_pct"]} for i, t in enumerate(asset["left_tiers"])]
    for t, calc in zip(tiers, [E.tier_price(t["rr_adj"], a) for t in tiers]):
        assert abs(t["trigger_price"] - calc) < 0.011, f"台阶触发价与公式不符 {t} {calc}"
    E.validate_weights(tiers)
    mult = x["mref"]["multiplier"]
    for t in tiers:
        t["effective_weight_pct"] = None if mult is None else round(t["base_weight_pct"] * mult, 2)
    st = x["res"]["state"]
    nl, nt = E.next_trigger(p, st, a, tiers) if p else (None, None)
    pct = E.pct_to(p, nt)
    label, guide = pub(st)
    ref_p = p
    ev_mult = a["ev_target"] / p if p else None
    pg = E.position_guidance(x["cfg"], x["known"], mult if mult is not None else 0)
    pg["effective_cap_pct"] = None if mult is None else pg["effective_cap_pct"]
    pg["macro_multiplier"] = mult
    hot = E.overheat_count(x["sig"])
    cap = 10 if event.get("scan_status") == "OK" and event.get("active") else 0
    return {
        "schema_version": CFG["schema_version"], "snapshot_id": snap, "asset_id": asset["asset_id"], "symbol": asset["symbol"], "name": asset["name"],
        "protocol_id": asset["protocol_id"], "quote_currency": "USD", "sector_label": asset["sector_label"], "generated_at_utc": gen, "valid_until_utc": valid,
        "evaluation_status": "VALID" if st != "INSUFFICIENT_DATA" else "STALE",
        "macro_ref": {k: x["mref"][k] for k in ("btc_regime", "label", "multiplier", "observed_at_utc", "stale")} | {"budget_multiplier": mult},
        "decision_switch": {"state": st, "state_icon": E.PUBLIC[st][0], "public_label": label, "one_liner": one_liner(x, nl, pct, mult), "guidance": guide,
                            "position_guidance": pg, "reason_codes": x["res"]["reason_codes"], "state_basis": "UTC 日收盘 %s + 5%% 迟滞（P0/P1 用即时价）" % x["close_date"]},
        "valuation": {"anchor_mode": asset["anchor_mode"], "last_reviewed_utc": asset["last_reviewed_utc"], "post_hoc_revised": asset["post_hoc_revised"],
                      "current_price": p, "close_price": x["close"], "close_date": x["close_date"], "price_observed_at_utc": iso(x["px_obs"]) if x["px_obs"] else None,
                      "anchors": a,
                      "computed": {"rr_adj": E.r2(rr), "rr_display": E.rr_display(rr), "rr_stress_ref": E.r2(E.rr_stress_ref(p, a)) if p else None,
                                   "ev_multiple": E.r2(ev_mult), "floor_status": fs, "pct_to_next_trigger": E.r2(pct), "next_trigger_label": nl, "next_trigger_price": nt},
                      "left_tiers": tiers},
        "r_layer_thesis": x["rl"],
        "s_layer_buckets": x["buckets"],
        "overheat": {"hit": hot[0], "known": hot[1], "total": x["cfg"]["overheat"]["total"], "need": x["cfg"]["overheat"]["need"],
                     "signals": [dict(s, state=x["sig"].get(s["id"])) for s in x["cfg"]["overheat"]["signals"]]},
        "trend_gate": {"above_ma50": x["res"] and (None if not x["ma50"] or not x["close"] else x["close"] > x["ma50"]), "ma50": E.r2(x["ma50"]),
                       "ratio_above_ma30": None if not x["ratio_ma30"] else x["ratio_last"] > x["ratio_ma30"], "ratio_7d_pct": E.r2(x["ratio7"]), "r7_pct": E.r2(x["r7"]), "rsi14": E.r2(x["rsi"], 1)},
        "ai_event_card": event,
        "evidence_drawer": {"show_rule_vs_executed": asset["ledger"]["show_rule_vs_executed"], "model_version": asset["model_version"], "stale_fields": x["stale"]},
    }


def summary_item(c):
    v, d = c["valuation"], c["decision_switch"]
    n_red = sum(1 for r in c["r_layer_thesis"] if r["status"] == "RED")
    return {"asset_id": c["asset_id"], "symbol": c["symbol"], "name": c["name"], "sector_label": c["sector_label"], "evaluation_status": c["evaluation_status"],
            "decision_state": d["state"], "state_icon": d["state_icon"], "public_label": d["public_label"], "current_price": v["current_price"],
            "pct_to_next_trigger": v["computed"]["pct_to_next_trigger"], "next_trigger_label": v["computed"]["next_trigger_label"], "rr_adj": v["computed"]["rr_adj"],
            "rr_display": v["computed"]["rr_display"], "known_structural_reds": sum(1 for r in c["r_layer_thesis"] if r["status"] == "RED" and r["is_known_structural"]),
            "dynamic_reds": sum(1 for r in c["r_layer_thesis"] if r["status"] == "RED" and not r["is_known_structural"]), "red_total": n_red,
            "has_active_event": bool(c["ai_event_card"].get("active")), "valid_until_utc": c["valid_until_utc"], "in_window": d["state"] in ("LEFT_VALUE_ZONE", "RIGHT_TREND_ZONE", "TAKE_PROFIT_ZONE") and c["evaluation_status"] == "VALID"}


def verify(summary, coins):
    for it in summary["items"]:
        c = coins[it["asset_id"]]
        for a, b in ((it["current_price"], c["valuation"]["current_price"]), (it["rr_adj"], c["valuation"]["computed"]["rr_adj"]), (it["decision_state"], c["decision_switch"]["state"]),
                     (it["valid_until_utc"], c["valid_until_utc"]), (summary["snapshot_id"], c["snapshot_id"])):
            if a != b:
                raise RuntimeError(f"总表与详情不一致 {it['asset_id']}: {a} != {b}")


def publish(summary, coins):
    """先写临时目录，校验通过再把旧 current 挪开、新目录改名为 current（目录级指针切换）。"""
    tmp, cur, old = OUT + "/_tmp", OUT + "/current", OUT + "/_old"
    for d in (tmp, old):
        shutil.rmtree(d, ignore_errors=True)
    os.makedirs(tmp + "/coins")
    dump = lambda p, o: json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    for k, c in coins.items():
        dump(f"{tmp}/coins/{k}.json", c)
    dump(tmp + "/radar_summary.json", summary)
    if os.path.isdir(cur):
        os.rename(cur, old)
    os.rename(tmp, cur)
    shutil.rmtree(old, ignore_errors=True)


def main():
    now = utcnow()
    snap, gen = now.strftime("%Y%m%dT%H%M%SZ"), iso(now)
    valid = iso(now + dt.timedelta(hours=CFG["valid_hours"]))
    mref = macro_ref(now)
    coins = {}
    for asset in CFG["assets"]:
        prev = None
        pf = os.path.join(OUT, "current", "coins", asset["asset_id"] + ".json")
        if os.path.exists(pf):
            try:
                prev = json.load(open(pf, encoding="utf-8"))["decision_switch"]["state"]
            except Exception:  # noqa
                prev = None
        x = build_asset(asset, now, mref, prev)
        event = EV.load_card(os.path.join(OUT, "events", asset["symbol"] + ".json"), now)
        coins[asset["asset_id"]] = project(x, snap, gen, valid, event)
    summary = {"schema_version": CFG["schema_version"], "snapshot_id": snap, "generated_at_utc": gen, "valid_until_utc": valid,
               "macro_ref": {k: mref[k] for k in ("btc_regime", "label", "multiplier", "observed_at_utc", "stale")} | {"budget_multiplier": mref["multiplier"]},
               "items": [summary_item(c) for c in coins.values()], "errors": ERR}
    verify(summary, coins)
    publish(summary, coins)
    print(json.dumps({"snapshot": snap, "items": [(i["symbol"], i["decision_state"], i["current_price"]) for i in summary["items"]], "errors": ERR}, ensure_ascii=False))


if __name__ == "__main__":
    main()
