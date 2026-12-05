"""核心标的决策台的数据源（全部公开、免 key）。每个函数 = 取数 + 解析；解析单独成函数，测试用固定样本。
取不到返回 None（调用方标「待接入 / 过期」，不编数）。
  资金费率 / 清算额 / 现价合约信息：OKX 公开接口（币安 fapi 在美国机房 451，Bybit 403）；资金费率备用 Hyperliquid
  永续未平仓 7 日：data.binance.vision 日度 metrics
  稳定币：DefiLlama stablecoincharts；非 Meme REV：DefiLlama overview/fees（dailyRevenue）
  SOL 现货 ETF 净流入：haturatu/crypto-etf-flow 镜像（Farside 口径，单位百万美元）
  客户端占比 / 出块停滞：Solana 主网公共 RPC（getVoteAccounts + getClusterNodes / getBlockTime）"""
import csv, datetime as dt, io, json, time, urllib.error, urllib.request, zipfile

UA = {"User-Agent": "uncleonchain-leaders/1.1"}


def http(url, data=None, raw=False, timeout=30, tries=2):
    err = None
    for i in range(tries):
        try:
            h = dict(UA, **({"content-type": "application/json"} if data is not None else {}))
            req = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                b = r.read()
                return b if raw else json.loads(b)
        except urllib.error.HTTPError as e:
            err = e
            if e.code in (400, 404):
                return None
        except Exception as e:  # noqa
            err = e
        time.sleep(1 + i)
    raise RuntimeError(f"{url[:90]}: {err}")


# ---------- 杠杆：资金费率 / 清算额 / 未平仓（OKX） ----------
OKX = "https://www.okx.com/api/v5"


def parse_okx_leverage(funding, oi, liq, ct_val, now_ms, px_hint=None):
    """funding/oi/liq 为 OKX 返回的 JSON。返回 {funding_ann_pct, funding_8h_pct, oi_usd, liq_window_h, liq_long_usd, liq_short_usd, liq_pct_oi}。"""
    out = {}
    f = ((funding or {}).get("data") or [None])[0]
    if f and f.get("fundingRate") not in (None, ""):
        r = float(f["fundingRate"])
        out["funding_8h_pct"] = r * 100
        out["funding_ann_pct"] = r * 3 * 365 * 100          # 8 小时一期
    o = ((oi or {}).get("data") or [None])[0]
    if o and o.get("oiUsd") not in (None, ""):
        out["oi_usd"] = float(o["oiUsd"])
    rows = []
    for blk in (liq or {}).get("data") or []:
        for d in blk.get("details") or []:
            try:
                rows.append((int(d["ts"]), d["posSide"], float(d["sz"]) * float(d["bkPx"]) * ct_val))
            except (KeyError, ValueError):
                continue
    if rows:
        cut = now_ms - 24 * 3600e3
        win = [r for r in rows if r[0] >= cut]
        oldest = min(r[0] for r in rows)
        out["liq_window_h"] = round(min(24.0, (now_ms - oldest) / 3600e3), 1)     # 接口只返回最近一批；不足 24h 如实标窗口
        out["liq_long_usd"] = sum(r[2] for r in win if r[1] == "long")             # 多头被强平（卖出）
        out["liq_short_usd"] = sum(r[2] for r in win if r[1] == "short")
        if out.get("oi_usd"):
            out["liq_pct_oi"] = (out["liq_long_usd"] + out["liq_short_usd"]) / out["oi_usd"] * 100
    return out


def okx_leverage(inst="SOL-USDT-SWAP", uly="SOL-USDT"):
    ins = http(f"{OKX}/public/instruments?instType=SWAP&uly={uly}")
    ct = float(((ins or {}).get("data") or [{}])[0].get("ctVal") or 1)
    f = http(f"{OKX}/public/funding-rate?instId={inst}")
    oi = http(f"{OKX}/public/open-interest?instType=SWAP&instId={inst}")
    now_ms = int(time.time() * 1000)
    allrows, after = [], None
    for _ in range(60):                  # 每页 100 条、往回翻到 24 小时前；限速 20 次 / 2 秒，页间隔 0.15s
        r = http(f"{OKX}/public/liquidation-orders?instType=SWAP&uly={uly}&state=filled" + (f"&after={after}" if after else ""), tries=1)
        det = (((r or {}).get("data") or [{}])[0] or {}).get("details") or []
        if not det:
            break
        allrows += det
        after = det[-1]["ts"]
        if int(after) < now_ms - 24 * 3600e3:
            break
        time.sleep(0.15)
    return parse_okx_leverage(f, oi, {"data": [{"details": allrows}]}, ct, now_ms)


def hl_funding(coin="SOL"):
    """备用：Hyperliquid 每小时资金费率 → 年化。"""
    d = http("https://api.hyperliquid.xyz/info", {"type": "metaAndAssetCtxs"})
    names = [u["name"] for u in d[0]["universe"]]
    c = d[1][names.index(coin)]
    r = float(c["funding"])
    return {"funding_8h_pct": r * 8 * 100, "funding_ann_pct": r * 24 * 365 * 100, "oi_usd": float(c["openInterest"]) * float(c["markPx"])}


def oi_series(sym, days=9, today=None):
    out, d = [], today or dt.datetime.now(dt.timezone.utc).date()
    for i in range(1, days + 3):
        day = (d - dt.timedelta(days=i)).strftime("%Y-%m-%d")
        try:
            b = http(f"https://data.binance.vision/data/futures/um/daily/metrics/{sym}/{sym}-metrics-{day}.zip", raw=True, tries=1)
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


# ---------- 资金流：SOL 现货 ETF ----------
def parse_etf_csv(text):
    rows = list(csv.reader(io.StringIO(text)))
    head, out = rows[0], {}
    ti = head.index("Total")
    for r in rows[1:]:
        if len(r) <= ti or r[0].strip().lower() == "seed":
            continue
        if not any(c.strip() for c in r[1:ti]):
            continue
        try:
            out[dt.datetime.strptime(r[0].strip(), "%d %b %Y").date().isoformat()] = float(r[ti].replace(",", ""))
        except ValueError:
            continue
    return out                       # {日期: 当日合计净流入（百万美元）}


def etf_sol():
    t = http("https://raw.githubusercontent.com/haturatu/crypto-etf-flow/main/etf_sol.csv", raw=True).decode("utf-8")
    return parse_etf_csv(t)


# ---------- 基本面：稳定币、非 Meme REV ----------
def stable_series(chain):
    r = http(f"https://stablecoins.llama.fi/stablecoincharts/{chain}", timeout=60)
    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    rows = [(dt.datetime.fromtimestamp(int(x["date"]), dt.timezone.utc).strftime("%Y-%m-%d"), (x.get("totalCirculatingUSD") or {}).get("peggedUSD")) for x in (r or [])]
    return [x for x in rows if x[0] < today and x[1]]          # 当天未收完，不用


def parse_rev(d, meme_cats, meme_names):
    """chain 协议收入（DefiLlama dailyRevenue）拆成「Meme 相关」与「非 Meme」。meme_cats 按类别、meme_names 按名称子串。"""
    tot = non = pt = pn = 0.0
    for p in d.get("protocols") or []:
        a, b = p.get("total30d") or 0, p.get("total60dto30d") or 0
        tot += a; pt += b
        if p.get("category") in meme_cats or any(n in p.get("name", "").lower() for n in meme_names):
            continue
        non += a; pn += b
    return {"total30d": tot, "nonmeme30d": non, "nonmeme_share": non / tot * 100 if tot else None,
            "nonmeme_chg30d": (non / pn - 1) * 100 if pn else None, "total_chg30d": (tot / pt - 1) * 100 if pt else None}


def rev(chain, meme_cats, meme_names):
    d = http(f"https://api.llama.fi/overview/fees/{chain}?dataType=dailyRevenue&excludeTotalDataChart=true&excludeTotalDataChartBreakdown=true", timeout=90)
    return parse_rev(d, set(meme_cats), [n.lower() for n in meme_names])


# ---------- Solana：客户端占比、出块 ----------
RPC = "https://api.mainnet-beta.solana.com"


def rpc(method, params=None):
    return http(RPC, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or []}, timeout=90)["result"]


def parse_clients(cluster_nodes, vote_accounts):
    """按质押加权看客户端。版本号：主版本 1–19 = Agave 系（含 Jito 等分叉）；0.x 与 YY.MM 日期版本（≥20）= Firedancer / Frankendancer。
    这是按版本号推断，不是客户端自报；和 validators.app 口径差约 ±0.3pp。"""
    ver = {n["pubkey"]: n.get("version") for n in cluster_nodes}
    tot = ag = fd = unk = 0
    for v in vote_accounts["current"]:
        s = v["activatedStake"]; tot += s
        x = ver.get(v["nodePubkey"])
        if not x:
            unk += s; continue
        try:
            m = int(x.split(".")[0])
        except ValueError:
            unk += s; continue
        if 1 <= m < 20:
            ag += s
        else:
            fd += s
    return {"agave_pct": ag / tot * 100, "firedancer_pct": fd / tot * 100, "unknown_pct": unk / tot * 100, "stake_sol": tot / 1e9}


def clients():
    return parse_clients(rpc("getClusterNodes"), rpc("getVoteAccounts"))


def block_age_s():
    slot = rpc("getSlot", [{"commitment": "finalized"}])
    bt = rpc("getBlockTime", [slot])
    return time.time() - bt if bt else None
