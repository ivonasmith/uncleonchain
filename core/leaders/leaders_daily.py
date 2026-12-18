"""龙头选币·核心标的决策台日更：取数 → 引擎 → 单币详情 JSON → 投影总表 → 校验 → 原子切换。
单一权威计算：同一 snapshot_id 先产出全部 coins/<id>.json，再由它们投影 radar_summary.json；总表字段只来自详情，不另算。
产出 data/leaders/current/{radar_summary.json, coins/<asset_id>.json}（目录整体换指针）。取不到的源标「待接入 / 过期」，不编数。"""
import datetime as dt, glob, json, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import leaders_engine as E          # noqa: E402
import leaders_events as EV         # noqa: E402
import leaders_sources as S         # noqa: E402
import leaders_research as RS       # noqa: E402
sys.path.insert(0, os.path.join(HERE, "unified"))
import core_unified_calc as U       # noqa: E402
UP = json.load(open(os.path.join(HERE, "unified", "core_unified_params.json"), encoding="utf-8"))

DATA = os.environ.get("LP_DATA") or os.path.join(ROOT, "data")
OUT = os.environ.get("LEADERS_OUT") or os.path.join(DATA, "leaders")
SPOT = ["https://data-api.binance.vision", "https://api.binance.com"]
CFG = json.load(open(os.path.join(HERE, "leaders_config.json"), encoding="utf-8"))
ERR = []


def utcnow():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def spot(path):
    err = None
    for h in SPOT:
        try:
            return S.http(h + path, tries=2)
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
    """日线收盘（UTC 日），去掉未收盘的当天。"""
    k = spot(f"/api/v3/klines?symbol={sym}&interval=1d&limit={limit}")
    today = utcnow().strftime("%Y-%m-%d")
    rows = [(dt.datetime.fromtimestamp(x[0] / 1000, dt.timezone.utc).strftime("%Y-%m-%d"), float(x[4])) for x in k]
    rows = [r for r in rows if r[0] < today]
    return [r[0] for r in rows], [r[1] for r in rows]


def safe(name, fn, *a):
    try:
        return fn(*a)
    except Exception as e:  # noqa
        ERR.append(f"{name}：{e}")
        return None


def combine(sts):
    """子信号合并：有红即红；全绿才绿；其余中性；全部缺失 = NA（待接入，不计票）。"""
    sts = [s for s in sts if s and s != "NA"]
    if not sts:
        return "NA"
    return "RED" if "RED" in sts else "GREEN" if all(s == "GREEN" for s in sts) else "YELLOW"


def tri(v, green, red, lower_is_green=False):
    if v is None:
        return None
    if lower_is_green:
        return "GREEN" if v <= green else "RED" if v >= red else "YELLOW"
    return "GREEN" if v >= green else "RED" if v <= red else "YELLOW"


def macro_ref(now):
    """上游 BTC 宏观档位：从最新一份日志往回找第一份 L1 有读数的（和宏观页同一口径）。当天读不到就沿用旧的并提醒；超过 macro_stale_hours 才算不可用（P0）。"""
    fs = sorted(glob.glob(os.path.join(DATA, "解读日志", "日", "*.json")), reverse=True)
    miss = {"available": False, "btc_regime": None, "label": "宏观读数不可用", "multiplier": None, "observed_at_utc": None, "age_h": None, "stale": True, "using_old": False, "l1_raw": "", "l1_latest": ""}
    latest_raw = None
    for i, f in enumerate(fs[:30]):
        lg = json.load(open(f, encoding="utf-8"))
        l1 = next((x for x in lg.get("层", []) if x.get("层") == 1), {}).get("结论") or ""
        if latest_raw is None:
            latest_raw = l1
        if CFG["macro_alert_keyword"] in l1:
            key = "HEADWIND_ALERT"
        else:
            key = next((CFG["macro_map"][k] for k in sorted(CFG["macro_map"], key=len, reverse=True) if l1.startswith(k)), None)
        if not key:
            continue
        obs = (lg.get("生成时间UTC") or "").replace(" ", "T") + ":00Z"
        try:
            age = (now - dt.datetime.strptime(obs, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)).total_seconds() / 3600
        except ValueError:
            continue
        b = CFG["macro_budget"][key]
        old = i > 0
        label = b["label"] + (f"（沿用 {lg['日期']} 的 L1「{l1}」）" if old else "")
        return {"available": age <= CFG["macro_stale_hours"], "btc_regime": key, "label": label, "multiplier": b["multiplier"], "observed_at_utc": obs, "age_h": age,
                "stale": age > CFG["macro_stale_hours"], "using_old": old, "l1_raw": l1, "l1_latest": latest_raw, "l1_date": lg["日期"]}
    return dict(miss, l1_latest=latest_raw or "")


def build_r_layer(asset, now, rev, cl, block_age):
    """R1–R5：能自动读的自动读，读不到沿用人工基线并标「自动读取失败」。返回 (灯列表, 估值锚天数, 致命候选, 提醒)。"""
    out, rem, fatal = [], [], []
    anchor_age = (now - dt.datetime.strptime(asset["last_reviewed_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)).days
    for r in asset["r_layer"]:
        r = dict(r)
        auto = r.pop("auto", None)
        r.setdefault("is_known_structural", False)
        r["is_veto"] = False
        r["auto"] = bool(auto)
        if auto == "rev_share":
            cf = asset["rev"]
            if rev:
                sh = rev["nonmeme_share"]
                r["status"] = "GREEN" if sh >= cf["share_green_pct"] else "RED" if sh < cf["share_red_pct"] else "YELLOW"
                r["reading"] = f"非 Meme 收入占 {sh:.1f}%（30 日，DefiLlama）；非 Meme 30 日环比 {rev['nonmeme_chg30d']:+.1f}%"
            else:
                r.update(status="PENDING", reading="自动读取失败（DefiLlama 收入）")
        elif auto == "block_age":
            if block_age is None:
                r.update(status="PENDING", reading="自动读取失败（Solana RPC）")
            else:
                r["status"] = "GREEN" if block_age < 120 else "YELLOW" if block_age < 900 else "RED"
                r["reading"] = f"最新确认块 {block_age:.0f} 秒前"
                if block_age > 3600:
                    fatal.append({"id": "BLOCK_STALL", "label": "L1 出块停滞 > 60 分钟（自动）", "active": True})
        elif auto == "clients":
            c4 = asset["r4"]
            if cl:
                a = cl["agave_pct"]
                r["status"] = "RED" if a >= c4["red_above_pct"] else "YELLOW" if a >= c4["yellow_above_pct"] else "GREEN"
                r["reading"] = f"Agave 系 {a:.2f}%（质押加权，按版本号推断；Firedancer 系 {cl['firedancer_pct']:.2f}%）；基线 {c4['baseline_pct']}%（{c4['baseline_date']}）"
                if r["is_known_structural"] and r["status"] != "RED":
                    rem.append({"id": "R4_CLEARED", "level": "high", "text": f"R4 客户端多样性已降到 {a:.2f}%（红线 {c4['red_above_pct']}%）：结构红灯自动解除、仓位上限折减随之取消，请复核是否改成动态灯"})
                elif not r["is_known_structural"] and r["status"] == "RED":
                    rem.append({"id": "R4_RED", "level": "high", "text": f"R4 客户端多样性升到 {a:.2f}%，超红线 {c4['red_above_pct']}%"})
                elif abs(a - c4["baseline_pct"]) >= 3:
                    rem.append({"id": "R4_DRIFT", "level": "mid", "text": f"R4 Agave 占比 {a:.2f}%，较 {c4['baseline_date']} 基线 {c4['baseline_pct']}% 变了 {a - c4['baseline_pct']:+.1f}pp，下次季度复核时更新基线"})
            else:
                r.update(status="RED", reading=f"自动读取失败，沿用 {c4['baseline_date']} 人工值 Agave {c4['baseline_pct']}%")
                rem.append({"id": "R4_STALE", "level": "mid", "text": "R4 客户端占比自动读取失败，当前沿用人工基线"})
        elif auto == "anchor_age":
            r["status"] = "GREEN" if anchor_age <= asset["review_days"] else "YELLOW" if anchor_age <= CFG["anchor_stale_days"] else "RED"
            r["reading"] = f"估值锚距上次复核 {anchor_age} 天（超 {CFG['anchor_stale_days']} 天转数据过期）"
        out.append(r)
    due = asset["review_days"] - anchor_age
    if due <= 14:
        rem.append({"id": "ANCHOR_REVIEW", "level": "high" if due <= 0 else "mid", "text": f"估值锚季度复核{'已超期 %d 天' % -due if due < 0 else '还有 %d 天到期' % due}（上次 {asset['last_reviewed_utc'][:10]}，超 {CFG['anchor_stale_days']} 天整表转 ⚪）"})
    return out, anchor_age, fatal, rem


def build_asset(asset, now, mref, prev_state):
    sym = asset["symbol"]
    stale = []
    px, px_obs = None, None
    t = safe(f"{sym} 现价", spot, f"/api/v3/ticker/price?symbol={asset['binance_spot']}")
    if t:
        px, px_obs = float(t["price"]), utcnow()
    else:
        stale.append("price")
    dates, cl_, rcl = [], [], []
    k = safe(f"{sym} 日线", lambda: (closes(asset["binance_spot"]), closes(asset["binance_ratio"])))
    if k:
        (dates, cl_), (_, rcl) = k
    else:
        stale.append("klines")
    ma50, rma30 = sma(cl_, 50), sma(rcl, 30)
    close = cl_[-1] if cl_ else None
    r7 = (cl_[-1] / cl_[-8] - 1) * 100 if len(cl_) >= 8 else None
    ratio7 = (rcl[-1] / rcl[-8] - 1) * 100 if len(rcl) >= 8 else None
    ratio30 = (rcl[-1] / rcl[-31] - 1) * 100 if len(rcl) >= 31 else None
    rsi14 = rsi(cl_)

    # ---- 数据源
    lev = safe(f"{sym} OKX 杠杆", S.okx_leverage)
    if not lev or "funding_ann_pct" not in lev:
        hl = safe(f"{sym} Hyperliquid 资金费率", S.hl_funding, sym)
        if hl:
            lev = dict(lev or {}, **hl, funding_src="Hyperliquid")
    lev = lev or {}
    lev.setdefault("funding_src", "OKX")
    oi = safe(f"{sym} OI", S.oi_series, asset["binance_perp"]) or []
    oi7 = (oi[-1][1] / oi[-8][1] - 1) * 100 if len(oi) >= 8 else None
    stab = safe(f"{sym} 稳定币", S.stable_series, asset["llama_stable_chain"]) or []
    st7 = (stab[-1][1] / stab[-8][1] - 1) * 100 if len(stab) >= 8 else None
    etf = safe(f"{sym} ETF", S.etf_sol) or {}
    rev = safe(f"{sym} 收入", S.rev, asset["rev"]["chain"], asset["rev"]["meme_categories"], asset["rev"]["meme_names"])
    cli = safe(f"{sym} 客户端", S.clients)
    bage = safe(f"{sym} 出块", S.block_age_s)
    for name, v in (("oi", oi7), ("stablecoin", st7), ("etf", etf or None), ("funding", lev.get("funding_ann_pct")), ("rev", rev), ("clients", cli)):
        if v is None:
            stale.append(name)

    # ---- 3 桶
    lv, fl, fu, ft = asset["leverage"], asset["flow"], asset["fundamental"], asset["fundamental"]
    fann = lev.get("funding_ann_pct")
    s_f = tri(fann, lv["funding_green_ann_pct"], lv["funding_red_ann_pct"], True)
    s_o = tri(oi7, lv["oi7_green_pct"], lv["oi7_red_pct"], True)
    if s_o == "RED" and fann is not None and fann <= 0:
        s_o = "YELLOW"                                        # 费率为负时 OI 上升是空头在堆，不算多头拥挤
    s_l = "GREEN" if lev.get("liq_pct_oi") is not None and lev["liq_pct_oi"] >= lv["liq_release_pct_of_oi"] else None
    lev_st = "NA" if s_f is None and s_o is None and s_l is None else ("RED" if "RED" in (s_f, s_o) else "GREEN" if (s_f == "GREEN" or s_l == "GREEN") else "YELLOW")
    parts = []
    if fann is not None:
        parts.append(f"资金费率 {lev['funding_8h_pct']:+.4f}%/8h（年化 {fann:+.1f}%，{lev['funding_src']}）")
    else:
        parts.append("资金费率待接入")
    if lev.get("liq_pct_oi") is not None:
        parts.append(f"近 {lev['liq_window_h']:.0f}h 清算 ${(lev['liq_long_usd'] + lev['liq_short_usd']) / 1e6:.1f}M（多 ${lev['liq_long_usd'] / 1e6:.1f}M / 空 ${lev['liq_short_usd'] / 1e6:.1f}M，占 OI {lev['liq_pct_oi']:.1f}%）")
    else:
        parts.append("清算额待接入")
    if oi7 is not None:
        parts.append(f"OI 7 日 {oi7:+.1f}%")
    # 资金流：SOL 现货 ETF + DAT mNAV（手录）
    days = sorted(etf)[-5:]
    etf5 = sum(etf[d] for d in days) if len(days) == 5 else None
    s_e = tri(etf5, fl["etf5_green_musd"], fl["etf5_red_musd"])
    mn = [e for e in asset["mnav"]["entries"] if e.get("asof") and (now.date() - dt.date.fromisoformat(e["asof"])).days <= fl["mnav_stale_days"]]
    mnv = min((e["mnav"] for e in mn), default=None)
    flow_st = s_e or "NA"
    if flow_st == "GREEN" and mnv is not None and mnv < 1:
        flow_st = "YELLOW"
    fparts = [f"SOL 现货 ETF 近 5 个交易日净流入 {etf5:+.1f}M$（截至 {days[-1]}）" if etf5 is not None else "SOL ETF 净流待接入"]
    fparts.append(f"DAT mNAV 最低 {mnv:.2f}" + ("（< 1.0）" if mnv < 1 else "") if mnv is not None else "DAT mNAV 待手录")
    # 基本面：稳定币 + 非 Meme REV
    s_s = tri(st7, fu["stable7_green_pct"], fu["stable7_red_pct"])
    s_r = tri(rev["nonmeme_chg30d"] if rev else None, fu["rev_chg_green_pct"], fu["rev_chg_red_pct"])
    uparts = [f"链上稳定币 7 日 {st7:+.2f}%（截至 {stab[-1][0]}）" if st7 is not None else "链上稳定币待接入",
              f"非 Meme 收入 30 日环比 {rev['nonmeme_chg30d']:+.1f}%（占 {rev['nonmeme_share']:.0f}%）" if rev else "非 Meme 收入待接入"]
    buckets = [{"bucket": "FLOW", "name": "资金流桶", "status": flow_st, "summary": "；".join(fparts)},
               {"bucket": "LEVERAGE", "name": "杠杆桶", "status": lev_st, "summary": "；".join(parts)},
               {"bucket": "FUNDAMENTAL", "name": "基本面桶", "status": combine([s_s, s_r]), "summary": "；".join(uparts)}]
    sig = {"rsi": None if rsi14 is None else rsi14 >= 75,
           "ma50": None if not (ma50 and close) else close / ma50 - 1 >= 0.40,
           "r7": None if r7 is None else r7 >= 40,
           "ratio30": None if ratio30 is None else ratio30 >= 40,
           "oi7": None if oi7 is None else oi7 >= 50,
           "stable7": None if (st7 is None or r7 is None) else (st7 >= 5 and r7 >= 25)}
    rl, anchor_age, fatal_auto, rem = build_r_layer(asset, now, rev, cli, bage)
    if mref.get("using_old"):
        rem.append({"id": "MACRO_OLD", "level": "high", "text": f"宏观 L1 当天读数「{mref['l1_latest'] or '无'}」，决策台沿用 {mref['l1_date']} 的「{mref['l1_raw']}」（{mref['multiplier']}x）；原因和排查入口见 /status/"})
    if not mn:
        last = max((e["asof"] for e in asset["mnav"]["entries"] if e.get("asof")), default=None)
        why = f"最近一条是 {last}，超过 {fl['mnav_stale_days']} 天" if last else "从未录入"
        rem.append({"id": "MNAV", "level": "low", "who": "claude", "text": f"DAT mNAV {why}（config 的 mnav.entries，每周一 Claude 会话补录），资金流桶暂只看 ETF"})
    if ERR:
        rem.append({"id": "SOURCES", "level": "mid", "text": "数据源读取失败：" + "；".join(e.split("：")[0] for e in ERR)})
    known = sum(1 for r in rl if r["status"] == "RED" and r["is_known_structural"])
    dyn = sum(1 for r in rl if r["status"] == "RED" and not r["is_known_structural"])
    cfg = dict(CFG, **{k_: asset[k_] for k_ in ("anchors", "tier_trigger_prices", "base_cap_pct", "r_discount_per_red", "ev_cap_multiple", "ratio_7d_max_drop_pct", "overheat")})
    inp = {"price": px, "close": close, "price_age_h": 0 if px_obs else None,
           "macro": {"available": mref["available"], "multiplier": mref["multiplier"] or 0, "age_h": mref["age_h"]},
           "anchor_age_d": anchor_age, "new_dynamic_reds": dyn, "known_structural_reds": known,
           "fatal": [f for f in asset["fatal_candidates"] + fatal_auto if f.get("active")],
           "ratio7_pct": ratio7, "above_ma50": None if not (ma50 and close) else close > ma50,
           "ratio_above_ma30": None if not (rma30 and rcl) else rcl[-1] > rma30,
           "buckets": {b["bucket"]: b["status"] for b in buckets}, "overheat": sig}
    res = E.evaluate(inp, cfg, prev_state)
    return dict(asset=asset, cfg=cfg, res=res, px=px, px_obs=px_obs, close=close, close_date=dates[-1] if dates else None, buckets=buckets,
                rl=rl, known=known, dyn=dyn, stale=stale, ratio7=ratio7, ma50=ma50, ratio_ma30=rma30, ratio_last=rcl[-1] if rcl else None,
                r7=r7, rsi=rsi14, anchor_age=anchor_age, sig=sig, mref=mref, reminders=rem, fatal=inp["fatal"], lev=lev,
                raw={"etf5_musd": etf5, "funding_ann_pct": fann, "liq_pct_oi": lev.get("liq_pct_oi"), "oi7_pct": oi7, "stable7_pct": st7,
                     "nonmeme_chg30d": rev and rev["nonmeme_chg30d"], "nonmeme_share": rev and rev["nonmeme_share"], "agave_pct": cli and cli["agave_pct"], "block_age_s": bage})


def one_liner(x, nxt_label, pct, mult):
    st, a = x["res"]["state"], x["cfg"]["anchors"]
    rc = x["res"]["reason_codes"]
    m = x["mref"]
    mtxt = f"宏观{m['label']}" if m["available"] else "宏观读数不可用"
    if st == "INSUFFICIENT_DATA":
        why = {"PRICE_MISSING": "现价缺失", "PRICE_STALE": "现价超 2 小时未更新", "MACRO_STALE": "宏观读数过期或不可用（BTC 宏观档位需 48 小时内有效）", "ANCHOR_STALE": "估值锚超 120 天未复核"}
        return "、".join(why.get(c, c) for c in rc) + "，暂不出信号"
    if st == "VETO_OR_BREACH":
        if "STRESS_BREACHED" in rc:
            return "现价跌破压力底 ($%.2f)：冻结加仓，重审论点和仓位" % a["stress_floor"]
        if "FATAL_CANDIDATE" in rc:
            return "命中致命候选事件：仓位压到上限 1/3 以内，48 小时内人工确认或解除（" + "、".join(f.get("label", f.get("id", "")) for f in x["fatal"]) + "）"
        return "新变红的动态红灯 ≥ 2：冻结加仓，重审论点"
    if st == "TAKE_PROFIT_ZONE":
        return "现价进入过热 / 兑现区：按档分批止盈（${:.2f} / ${:.2f} / ${:.2f} / ${:.2f} 各兑现 25%）".format(*a["take_profit_tiers"]) + ("；Z5 内过热 ≥ 4/6，下一档提前执行" if x["res"].get("early_exec") else "")
    if st == "LEFT_VALUE_ZONE":
        hit = [t for t in x["tiers"] if t["trigger_price"] >= x["res"]["price_for_state"]]
        w = (f"，已触及第 1–{hit[-1]['tier']} 档，累计可加到 {sum(t['base_weight_pct'] for t in hit) * mult:g}%（基准 {sum(t['base_weight_pct'] for t in hit)}% × {mult}）" if hit and hit[-1]["tier"] > 1 else (f"，第 1 档可加 {hit[0]['base_weight_pct'] * mult:g}%" if hit and mult is not None else "")) if mult is not None else ""
        return f"左侧深值区，修正盈亏比 {E.rr_display(x['rr']) or '—'}{w}；{mtxt}，分批按 {mult}x 打折"
    if st == "RIGHT_TREND_ZONE":
        return f"趋势共振（宏观 / 均线 / 多桶）；{mtxt}，可补足到仓位上限"
    tail = f"；{mtxt}，触发后按 {mult}x 预算折算" if m["available"] and mult is not None else ""
    if pct is not None and nxt_label:
        return f"距{nxt_label}还差 {pct:+.2f}%{tail}"
    if x["fs"] == "FLOOR_BREACHED":
        return f"现价已破熊底 (${a['bear_floor']})：暂停按熊底点亮左侧，改按压力底 ($%.0f) 看参考赔率" % a["stress_floor"]
    return "条件未齐：" + "、".join({"RR_BELOW_3_0": "修正盈亏比 < 3:1", "DYNAMIC_REDS": "动态红灯过多", "SOLBTC_7D_DROP": "7 日相对 BTC 跌幅过大", "EV_CAP_EXCEEDED": "超出估值帽（EV/P < 1.5x）", "CONDITIONS_NOT_MET": "趋势共振条件未齐"}.get(c, c) for c in x["res"]["reason_codes"]) + tail


def project(x, snap, gen, valid, event):
    a, asset = x["cfg"]["anchors"], x["asset"]
    p = x["px"]
    fs = E.floor_status(p, a)
    rr = E.rr_adj(p, a)
    x["rr"], x["fs"] = rr, fs
    tiers = [{"tier": t["tier"], "name": t["name"], "trigger_price": asset["tier_trigger_prices"][i], "rr_adj": t["rr_adj"], "base_weight_pct": t["base_weight_pct"]} for i, t in enumerate(asset["left_tiers"])]
    uc_t = U.scenario_card(asset["symbol"], UP["assets"][asset["symbol"]], UP, UP["global"])["tiers"]       # 档位价 = 统一价格尺 (W + k·D)/(k + 1)；第 3 档不套 0.2P 保护（engine.tier_price 在这里会给 43.75）
    for t, calc in zip(tiers, uc_t):
        assert abs(t["trigger_price"] - calc["price"]) < 0.011 and t["rr_adj"] == calc["odds"], f"台阶触发价与统一价格尺不符 {t} {calc}"
    E.validate_weights(tiers)
    mult = x["mref"]["multiplier"]
    for t in tiers:
        t["effective_weight_pct"] = None if mult is None else round(t["base_weight_pct"] * mult, 2)
    x["tiers"] = tiers
    st = x["res"]["state"]
    nl, nt = E.next_trigger(p, st, a, tiers) if p else (None, None)
    pct = E.pct_to(p, nt)
    ic, label, guide = E.PUBLIC[st]
    ev_mult = a["ev_target"] / p if p else None
    pg = E.position_guidance(x["cfg"], x["known"], mult if mult is not None else 0)
    pg["effective_cap_pct"] = None if mult is None else pg["effective_cap_pct"]
    pg["macro_multiplier"] = mult
    hot = E.overheat_count(x["sig"])
    uc0 = U.scenario_card(asset["symbol"], UP["assets"][asset["symbol"]], UP, UP["global"])             # 冻结快照读数：配置锚点必须与统一价格尺一致
    for k, want in (("bear_floor", uc0["D"]["used"]), ("stress_floor", uc0["D_deep"]["used"]), ("weak_bull", uc0["weak"]), ("ev_target", uc0["ev"]),
                    ("take_profit_tiers", None)):
        got = a[k]
        if k == "take_profit_tiers":
            assert [round(t, 2) for t in got] == [round(t["price"], 2) for t in uc0["take_profit"]], f"止盈档与统一价格尺不符 {got}"
            E.validate_take_profit(a, {s["id"]: round(s["price"], 2) for s in uc0["scenarios"]})
        else:
            assert abs(got - want) < 0.011, f"锚点 {k}={got} 与统一价格尺 {want:.4f} 不符"
    uc = U.scenario_card(asset["symbol"], UP["assets"][asset["symbol"]], UP, UP["global"], live=p) if p else None
    reds = [r for r in x["rl"] if r["status"] == "RED"]
    perm = U.permission(x["mref"]["btc_regime"] == "HEADWIND_ALERT", [f"{r['rule_id']} 结构红" for r in reds if r["is_known_structural"]], len(x["fatal"]), len(reds))
    unified = uc and {**U.chips(uc), "permission": perm, "ev": uc["ev"], "ev_multiple": uc["ev_multiple"], "odds_w_d": uc["odds_w_d"], "tail_cover": uc["tail_cover"],
                      "ann_arith": uc["ann_arith"], "ann_geo": uc["ann_geo"], "D": uc["D"], "D_deep": uc["D_deep"], "sensitivity": uc["sensitivity"],
                      "implied_shares": uc["implied_shares"], "scenarios": uc["scenarios"], "take_profit": uc["take_profit"], "client": uc["client"], "lines": uc["lines"], "model_version": UP["schema_version"]}
    return {
        "schema_version": CFG["schema_version"], "snapshot_id": snap, "asset_id": asset["asset_id"], "symbol": asset["symbol"], "name": asset["name"],
        "protocol_id": asset["protocol_id"], "quote_currency": "USD", "sector_label": asset["sector_label"], "generated_at_utc": gen, "valid_until_utc": valid,
        "evaluation_status": "VALID" if st != "INSUFFICIENT_DATA" else "STALE",
        "macro_ref": {k: x["mref"][k] for k in ("btc_regime", "label", "multiplier", "observed_at_utc", "stale")} | {"budget_multiplier": mult},
        "decision_switch": {"state": st, "state_icon": ic, "public_label": label, "one_liner": one_liner(x, nl, pct, mult), "guidance": guide,
                            "position_guidance": pg, "reason_codes": x["res"]["reason_codes"], "state_basis": "UTC 日收盘 %s + 5%% 迟滞（P0/P1 用即时价）" % x["close_date"]},
        "valuation": {"anchor_mode": asset["anchor_mode"], "last_reviewed_utc": asset["last_reviewed_utc"], "post_hoc_revised": asset["post_hoc_revised"],
                      "current_price": p, "close_price": x["close"], "close_date": x["close_date"], "price_observed_at_utc": iso(x["px_obs"]) if x["px_obs"] else None,
                      "anchors": a,
                      "computed": {"rr_adj": E.r2(rr), "rr_display": E.rr_display(rr), "rr_stress_ref": E.r2(E.rr_stress_ref(p, a)) if p else None,
                                   "ev_multiple": E.r2(ev_mult), "floor_status": fs, "pct_to_next_trigger": E.r2(pct), "next_trigger_label": nl, "next_trigger_price": nt},
                      "left_tiers": tiers},
        "unified": unified,
        "r_layer_thesis": x["rl"],
        "s_layer_buckets": x["buckets"],
        "overheat": {"hit": hot[0], "known": hot[1], "total": x["cfg"]["overheat"]["total"], "need": x["cfg"]["overheat"]["need"],
                     "signals": [dict(s, state=x["sig"].get(s["id"])) for s in x["cfg"]["overheat"]["signals"]]},
        "trend_gate": {"above_ma50": None if not x["ma50"] or not x["close"] else x["close"] > x["ma50"], "ma50": E.r2(x["ma50"]),
                       "ratio_above_ma30": None if not x["ratio_ma30"] else x["ratio_last"] > x["ratio_ma30"], "ratio_7d_pct": E.r2(x["ratio7"]), "r7_pct": E.r2(x["r7"]), "rsi14": E.r2(x["rsi"], 1)},
        "readings": {k: E.r2(v, 2) for k, v in x["raw"].items()},
        "reminders": x["reminders"],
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
            "one_liner": d["one_liner"], "macro_label": c["macro_ref"]["label"],
            "cap_pct": d["position_guidance"]["effective_cap_pct"],
            "tp_tiers": v["anchors"]["take_profit_tiers"],
            "ladder": [[v["anchors"]["stress_floor"], "压力底"], [v["anchors"]["bear_floor"], "熊底"]] + [[t["trigger_price"], "左%d" % t["tier"]] for t in reversed(v["left_tiers"])] + [[v["anchors"]["take_profit_tiers"][0], "止盈"]],
            "unified": c.get("unified"), "has_active_event": bool(c["ai_event_card"].get("active")), "reminders": len(c["reminders"]), "valid_until_utc": c["valid_until_utc"],
            "in_window": d["state"] in ("LEFT_VALUE_ZONE", "RIGHT_TREND_ZONE", "TAKE_PROFIT_ZONE") and c["evaluation_status"] == "VALID"}


def verify(summary, coins):
    for it in summary["items"]:
        c = coins[it["asset_id"]]
        for a, b in ((it["current_price"], c["valuation"]["current_price"]), (it["rr_adj"], c["valuation"]["computed"]["rr_adj"]), (it["decision_state"], c["decision_switch"]["state"]),
                     (it["valid_until_utc"], c["valid_until_utc"]), (summary["snapshot_id"], c["snapshot_id"])):
            if a != b:
                raise RuntimeError(f"总表与详情不一致 {it['asset_id']}: {a} != {b}")


def evidence_pack(asset):
    """总指挥（Gemini）论证稿 + Claude 算术复核。稿件原样保留，复核另列；没有稿件返回 None。"""
    f = os.path.join(ROOT, "core", "leaders", "research", asset["symbol"].lower() + "_evidence.json")
    if not os.path.exists(f):
        return None
    ev = json.load(open(f, encoding="utf-8"))
    a = {x["key"]: x["value"] for x in ev.get("anchors", [])}
    chk = []

    def add(name, got, want, tol=0.01):
        ok = got is not None and abs(got - want) <= tol * max(1, abs(want))
        chk.append({"name": name, "got": None if got is None else round(got, 2), "want": want, "ok": bool(ok)})
    bf = a.get("bear_floor")
    add("熊底 = 293 × (1−0.85)", 293 * 0.15, bf if bf else 43.95)
    sc = {s["name"]: s for s in ev.get("ev_scenarios", [])}
    exp = sum(s["price"] * s["probability"] for s in ev.get("ev_scenarios", []))
    add("情景加权 EV（价格 × 概率）", exp, a.get("ev_target", 233))
    add("概率合计 = 1", sum(s["probability"] for s in ev.get("ev_scenarios", [])), 1.0, 0.001)
    add("网格 B 弱牛 $4.5T×1.85%÷639.43M", 4.5e12 * 0.0185 / 639.43e6, 130.19)
    add("网格 B 基准 $6.5T×2.95%÷639.43M", 6.5e12 * 0.0295 / 639.43e6, 299.88)
    for t, rr in zip((65.46, 58.29, 50.0), (3, 5, 8)):         # 稿件（Gemini 11-20）原始档位；现行档位已按 core-unified-1.0 重算，不在这里复核
        fl = bf or 43.95
        add(f"第 {rr}:1 档触发价反推 RR", (130 - t) / max(t - fl, 0.2 * t), rr, 0.02)
    add("下行 Beta：稿件 1.68 对照稿件自身均值 −12.37 ÷ −8.42", 12.37 / 8.42, 1.68)
    out = {"asset_id": asset["asset_id"], "source_label": "总指挥稿（Gemini）" + ev.get("prepared_utc", "") + "，Claude 做了算术复核与实时数据对照", "claude_checks": chk, "doc": ev}
    df = os.path.join(ROOT, "core", "leaders", "research", asset["symbol"].lower() + "_dims.json")
    if os.path.exists(df):
        out["dims"] = json.load(open(df, encoding="utf-8"))
    if asset["symbol"] == "SOL":
        try:
            out["live"] = RS.build(os.path.join(OUT, "research_cache", asset["asset_id"] + ".json"))
        except Exception as e:  # noqa
            out["live"] = {"errors": [str(e)[:160]]}
        for x in out["live"].get("errors", []):
            ERR.append("research " + x)
    return out


def publish(summary, coins, evid=None):
    """先写临时目录，校验通过再把旧 current 挪开、新目录改名为 current（目录级指针切换）。"""
    tmp, cur, old = OUT + "/_tmp", OUT + "/current", OUT + "/_old"
    for d in (tmp, old):
        shutil.rmtree(d, ignore_errors=True)
    os.makedirs(tmp + "/coins")
    dump = lambda p, o: json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    for k, c in coins.items():
        dump(f"{tmp}/coins/{k}.json", c)
    dump(tmp + "/radar_summary.json", summary)
    if evid:
        os.makedirs(tmp + "/evidence")
        for k, e in evid.items():
            dump(f"{tmp}/evidence/{k}.json", e)
    if os.path.isdir(cur):
        os.rename(cur, old)
    os.rename(tmp, cur)
    shutil.rmtree(old, ignore_errors=True)


def btc_unified(mref):
    """BTC 卡（统一价格尺的 mvrv_bands 型）：全网成本每天读 data/l2，现价读币安现货（取不到用 l2 收盘）；许可只看宏观（PoW 无客户端灯）。"""
    try:
        l2 = json.load(open(os.path.join(DATA, "l2", "l2_latest.json"), encoding="utf-8"))
        rp = next(x["value"] for k in ("levels_above", "levels_below", "levels") for x in l2.get(k, []) if x.get("key") == "rp")
    except Exception as e:  # noqa
        ERR.append("BTC 全网成本：" + str(e)[:80])
        return None
    t = safe("BTC 现价", spot, "/api/v3/ticker/price?symbol=BTCUSDT")
    px = float(t["price"]) if t else l2["price"]
    card = dict(U.btc_card(UP["assets"]["BTC"], UP, UP["global"], px, rp), asof=l2.get("data_date"))
    perm = U.permission(mref["btc_regime"] == "HEADWIND_ALERT", [], 0, 0)
    return dict(card, **U.chips(card), permission=perm, l2_date=l2.get("data_date"), l2_state=(l2.get("state") or {}).get("name_zh"),
                price_src="币安现货" if t else "data/l2 收盘", model_version=UP["schema_version"])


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
    evid = {}
    for asset in CFG["assets"]:
        e = evidence_pack(asset)
        if e:
            evid[asset["asset_id"]] = e
    summary = {"schema_version": CFG["schema_version"], "snapshot_id": snap, "generated_at_utc": gen, "valid_until_utc": valid,
               "macro_ref": {k: mref[k] for k in ("btc_regime", "label", "multiplier", "observed_at_utc", "stale")} | {"budget_multiplier": mref["multiplier"]},
               "items": [summary_item(c) for c in coins.values()], "btc_card": btc_unified(mref), "errors": ERR}
    verify(summary, coins)
    publish(summary, coins, evid)
    print(json.dumps({"snapshot": snap, "items": [(i["symbol"], i["decision_state"], i["current_price"]) for i in summary["items"]], "errors": ERR}, ensure_ascii=False))


if __name__ == "__main__":
    main()
