#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MONTRA 链上闭环审计：理论应回购 → 链上实付 → 兑现率 E，加红线监控字段 → data/onchain/montra_audit.json

降级规范：TokenBurner 没有完整 42 位地址、或没有逐笔 Swap+Burn 事件时，实付与 E 一律 gray / unknown，
不拿估算值冒充实付。纯函数在前（tests/test_montra_pipeline.py 直接测），main() 只做读写。
"""
import os, re, json, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ADDR_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")


def load_rules(path=None):
    path = path or os.path.join(ROOT, "config", "protocol_rules.montra.json")
    return json.load(open(path, encoding="utf-8"))


def valid_addr(a):
    return bool(a) and bool(ADDR_RE.match(a))


def effective_ratio(rules):
    """理论回购占「协议收入」比例 = 回购比例 70%（协议收入 = 交易额 × 0.4%，进 ProtocolFeeVault；占交易额 0.28%）。
    金库 25% + 质押 5% + 回购 70% 必须 = 100%，对不上就报错。"""
    tot = rules["buyback_ratio"] + rules["treasury_ratio"] + rules["stakers_ratio"]
    if abs(tot - 1) > 1e-9:
        raise ValueError(f"协议收入分账之和 {tot} != 1")
    if abs(rules["protocol_fee_bps"] * rules["buyback_ratio"] - rules["effective_buyback_bps_of_volume"]) > 1e-9:
        raise ValueError("effective_buyback_bps_of_volume 与 40bps × 70% 不一致")
    return rules["buyback_ratio"]


def theory_daily(revenue_usd, rules):
    return None if revenue_usd is None else revenue_usd * effective_ratio(rules)


def fulfilment(paid_usd_30d, theory_usd_30d, rules, burner_events_ok=False):
    """E = 实付 / 理论。缺 42 位 burner 地址、或逐笔事件未接入 → gray/unknown。"""
    addr = (rules.get("contracts", {}).get("token_burner") or {}).get("address")
    if not valid_addr(addr) or not burner_events_ok or paid_usd_30d is None or not theory_usd_30d:
        return {"E": None, "status": "gray", "data_quality": "unknown", "label": "待接入"}
    e = paid_usd_30d / theory_usd_30d
    return {"E": e, "status": "ok", "data_quality": "onchain", "label": f"{e:.0%}"}


def whale_delta_7d(balances):
    """balances: 按日升序的巨鲸地址余额（枚）；返回近 7 日净变化（负 = 转出）。不足 8 个点 → None。"""
    if not balances or len(balances) < 8:
        return None
    return balances[-1] - balances[-8]


def burner_max_gap_hours(burn_ts):
    """burn_ts: 升序的回购 / 销毁时间戳（秒）；返回相邻事件最大间隔 + 距今间隔不在此算（调用方并入 now）。"""
    if not burn_ts or len(burn_ts) < 2:
        return None
    return max(b - a for a, b in zip(burn_ts, burn_ts[1:])) / 3600


def zero_buyback_streak(daily_paid):
    """daily_paid: 按日升序的实付美元（None = 未知，中断连续）；返回末尾连续 0 的天数。"""
    n = 0
    for v in reversed(daily_paid):
        if v == 0:
            n += 1
        else:
            break
    return n


def rev7_streak(daily_rev, threshold):
    """daily_rev: 按日升序的协议收入（None = 缺数，中断）。末尾连续多少天「滚动 7 日日均 < threshold」。"""
    n, i = 0, len(daily_rev)
    while i >= 7:
        w = daily_rev[i - 7:i]
        if any(v is None for v in w) or sum(w) / 7 >= threshold:
            break
        n += 1
        i -= 1
    return n


def alert_state(*, e30, whale_max_out, zero_days, rev_yellow_days, rev_red_days, airdrop_announced_unlocked, rules, whale_known=True):
    """红 > 黄 > 绿。whale_max_out = 巨鲸近 7 日单笔最大转出枚数（None = 未读到）。"""
    t = rules["thresholds"]
    red, yellow = [], []
    if whale_max_out is not None and whale_max_out >= t["whale_out_red_tokens"]:
        red.append(f"R1 巨鲸 0x85ef…d235 单笔转出 {whale_max_out:,.0f} 枚")
    if zero_days >= t["zero_buyback_red_days"]:
        red.append(f"R2 TokenBurner 连续 {zero_days} 日零回购")
    if rev_red_days >= t["rev7_red_days"]:
        red.append(f"7 日均协议收入 < ${t['rev7_red_usd']:,} 连 {rev_red_days} 日")
    if red:
        return {"state": "red", "reasons": red}
    if whale_max_out is not None and whale_max_out >= t["whale_out_yellow_tokens"]:
        yellow.append(f"巨鲸单笔转出 {whale_max_out:,.0f} 枚")
    if rev_yellow_days >= t["rev7_yellow_days"]:
        yellow.append(f"7 日均协议收入 < ${t['rev7_yellow_usd']:,} 连 {rev_yellow_days} 日")
    if e30 is not None and e30 < t["e30_green"]:
        yellow.append(f"E30={e30:.0%} 低于 {t['e30_green']:.0%}")
    if airdrop_announced_unlocked:
        yellow.append("S2 空投公布 Claim 但无锁仓")
    if yellow:
        return {"state": "yellow", "reasons": yellow}
    if e30 is None or whale_max_out is None:
        return {"state": "gray", "reasons": ["实付 / 巨鲸数据待接入"]}
    return {"state": "green", "reasons": []}


# ---------------- 链上读取（只在 main 里用） ----------------
RPC = "https://rpc.elysium.kinetiq.xyz"
T_TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
ZERO_T = "0x" + "0" * 64


def _rpc(method, params):
    from common import post_json
    d = post_json(RPC, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, tries=3)
    if "error" in d:
        raise RuntimeError(d["error"])
    return d["result"]


def _pad(a):
    return "0x" + "0" * 24 + a[2:].lower()


def scan_burns(rules, from_block, head):
    """TokenBurner → 0x0 的 MONTRA Transfer（= 回购后销毁）。返回 [(block, tokens)]。"""
    burner = rules["contracts"]["token_burner"]["address"]
    out, a, step = [], from_block, 2_000_000
    while a <= head:
        b = min(a + step - 1, head)
        try:
            logs = _rpc("eth_getLogs", [{"address": rules["token_address"], "topics": [T_TRANSFER, _pad(burner), ZERO_T],
                                         "fromBlock": hex(a), "toBlock": hex(b)}])
        except RuntimeError:
            step //= 2
            if step < 5000:
                raise
            continue
        out += [(int(l["blockNumber"], 16), int(l["data"], 16) / 1e18) for l in logs]
        a = b + 1
    return out


def whale_max_out_7d(rules, from_block, head):
    """巨鲸地址作为 from 的 MONTRA Transfer，近 7 日单笔最大枚数（无转出 = 0）。"""
    wa = rules["contracts"]["whale_40pct_watch"]["address"]
    logs = _rpc("eth_getLogs", [{"address": rules["token_address"], "topics": [T_TRANSFER, _pad(wa)],
                                 "fromBlock": hex(from_block), "toBlock": hex(head)}])
    return max([int(l["data"], 16) / 1e18 for l in logs] + [0])


def block_at(ts, head):
    lo, hi = 1, head
    while lo < hi:
        mid = (lo + hi) // 2
        if int(_rpc("eth_getBlockByNumber", [hex(mid), False])["timestamp"], 16) < ts:
            lo = mid + 1
        else:
            hi = mid
    return lo


def balance_at(rules, addr, block):
    r = _rpc("eth_call", [{"to": rules["token_address"], "data": "0x70a08231" + _pad(addr)[2:]}, hex(block)])
    return int(r, 16) / 1e18


def main():
    import datetime as dt
    rules = load_rules()
    ratio = effective_ratio(rules)
    rev, closes = {}, {}
    try:
        rev = json.load(open(os.path.join(ROOT, "data", "平台深度.json"), encoding="utf-8"))["平台"]["montra"]["收入"]
        bb = json.load(open(os.path.join(ROOT, "data", "onchain", "回购日度.json"), encoding="utf-8"))["平台"]["montra"]
        closes = {d: v[3] for d, v in bb["日线"].items()}
    except Exception as e:
        print("读本地数据失败:", e, file=sys.stderr)
    all_days = sorted(rev)
    days = all_days[-30:]
    theory30 = sum(theory_daily(rev[d], rules) for d in days) if days else None
    out = {"rule_version": rules["rule_version"], "rule_verified": rules["rule_verified"], "buyback_ratio": ratio,
           "theory_30d_usd": theory30, "paid_30d_usd": None, "E_30": None, "burn_tokens_by_day": {},
           "whale_40pct_7d_delta": None, "whale_max_out_7d": None, "burner_max_gap_hours": None, "s2_airdrop_claimed_pct": None,
           "s2_airdrop_status": rules["contracts"]["s2_airdrop_vault"]["status"], "pool_kntq_depth_usd": None}
    events_ok = False
    try:
        head = int(_rpc("eth_blockNumber", []), 16)
        t0 = int((dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=35)).timestamp())
        start = block_at(t0, head)
        burns = scan_burns(rules, start, head)
        by_day, tss = {}, []
        from concurrent.futures import ThreadPoolExecutor
        import bisect
        # 每 25000 块取一个时间戳，其余线性插值（几千笔逐块查太慢；误差 < 数分钟，只用于归日和间隔）
        pts = list(range(start, head, 25000)) + [head]
        with ThreadPoolExecutor(12) as ex:
            pts_ts = list(ex.map(lambda n: int(_rpc("eth_getBlockByNumber", [hex(n), False])["timestamp"], 16), pts))

        def ts_of(n):
            i = max(1, min(len(pts) - 1, bisect.bisect_left(pts, n)))
            x0, x1, t0_, t1_ = pts[i - 1], pts[i], pts_ts[i - 1], pts_ts[i]
            return int(t0_ + (t1_ - t0_) * (n - x0) / max(1, x1 - x0))
        tsmap = {blk: ts_of(blk) for blk, _ in burns}
        for blk, amt in burns:
            ts = tsmap[blk]
            tss.append(ts)
            d = dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d")
            by_day[d] = by_day.get(d, 0) + amt
        out["burn_tokens_by_day"] = by_day
        events_ok = True
        paid = {d: by_day.get(d, 0) * closes[d] for d in days if d in closes}
        if len(paid) == len(days) and days:
            out["paid_30d_usd"] = sum(paid.values())
        else:
            events_ok = False   # 缺收盘价的日子 → 实付不完整，不当 0
        if tss:
            out["burner_max_gap_hours"] = burner_max_gap_hours(sorted(tss) + [int(dt.datetime.now(dt.timezone.utc).timestamp())])
        wa = rules["contracts"]["whale_40pct_watch"]["address"]
        b7 = block_at(int(dt.datetime.now(dt.timezone.utc).timestamp()) - 7 * 86400, head)
        out["whale_40pct_7d_delta"] = balance_at(rules, wa, head) - balance_at(rules, wa, b7)
        out["whale_max_out_7d"] = whale_max_out_7d(rules, b7, head)
    except Exception as e:
        print("链上读取失败，降级 gray:", e, file=sys.stderr)
        events_ok = False
    f = fulfilment(out["paid_30d_usd"], theory30, rules, burner_events_ok=events_ok)
    out.update({"E_30": f["E"], "paid_status": f["status"], "data_quality": f["data_quality"], "label": f["label"]})
    paid_days = [out["burn_tokens_by_day"].get(d, 0) if events_ok else None for d in days]
    th = rules["thresholds"]
    revs = [rev.get(d) for d in all_days]
    out["alert"] = alert_state(e30=f["E_30"] if "E_30" in f else f["E"], whale_max_out=out["whale_max_out_7d"],
                               zero_days=zero_buyback_streak(paid_days),
                               rev_yellow_days=rev7_streak(revs, th["rev7_yellow_usd"]),
                               rev_red_days=rev7_streak(revs, th["rev7_red_usd"]),
                               airdrop_announced_unlocked=False, rules=rules)
    p = os.path.join(ROOT, "data", "onchain", "montra_audit.json")
    json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("montra_audit:", out["label"], out["alert"]["state"], "gap_h", out["burner_max_gap_hours"], "whale7d", out["whale_40pct_7d_delta"])


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    main()
