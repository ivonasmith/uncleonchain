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
    """理论回购占总手续费比例 = 协议留存 × 回购比例（50% × 70% = 35%）；与配置里登记的 effective 不一致就报错。"""
    r = rules["protocol_share_of_total_fee"] * rules["buyback_ratio"]
    if abs(r - rules["effective_buyback_of_total_fee"]) > 1e-9:
        raise ValueError(f"effective_buyback_of_total_fee={rules['effective_buyback_of_total_fee']} != {r}")
    return r


def theory_daily(fee_usd, rules):
    return None if fee_usd is None else fee_usd * effective_ratio(rules)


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


def low_fee_streak(daily_fee, floor):
    n = 0
    for v in reversed(daily_fee):
        if v is not None and v < floor:
            n += 1
        else:
            break
    return n


def alert_state(*, e30, whale_delta, zero_days, low_fee_days, airdrop_announced_unlocked, rules, whale_to_sink=False):
    """红 > 黄 > 绿；e30 为 None（未接入）时不判绿，最多给黄「数据待接入」以外的灰。"""
    t = rules["thresholds"]
    reasons = []
    if whale_to_sink or (whale_delta is not None and whale_delta < 0):
        reasons.append("R1 巨鲸 0x85ef…d235 转出")
    if zero_days >= t["zero_buyback_red_days"]:
        reasons.append(f"R2 TokenBurner 连续 {zero_days} 日零回购")
    if reasons:
        return {"state": "red", "reasons": reasons}
    if low_fee_days >= t["low_fee_yellow_days"]:
        reasons.append(f"日协议费连续 {low_fee_days} 日 < ${t['daily_fee_floor_usd']:,}")
    if e30 is not None and e30 < t["e30_green"]:
        reasons.append(f"E30={e30:.0%} 低于 {t['e30_green']:.0%}")
    if airdrop_announced_unlocked:
        reasons.append("S2 空投公布 Claim 但无锁仓")
    if reasons:
        return {"state": "yellow", "reasons": reasons}
    if e30 is None or whale_delta is None:
        return {"state": "gray", "reasons": ["实付 / 巨鲸数据待接入"]}
    return {"state": "green", "reasons": []}


def main():
    rules = load_rules()
    fee, bb = {}, {}
    try:
        m = json.load(open(os.path.join(ROOT, "data", "发射台矩阵.json"), encoding="utf-8"))
        fee = {d: v["montra"] for d, v in (m.get("历史") or {}).items() if v.get("montra") is not None}
    except Exception as e:
        print("读手续费失败:", e, file=sys.stderr)
    days = sorted(fee)[-30:]
    theory30 = sum(theory_daily(fee[d], rules) for d in days) if days else None
    burn = fulfilment(None, theory30, rules, burner_events_ok=False)
    out = {
        "rule_version": rules["rule_version"], "rule_verified": rules["rule_verified"],
        "effective_ratio": effective_ratio(rules),
        "theory_30d_usd": theory30,
        "paid_30d_usd": None, "E_30": burn["E"], "paid_status": burn["status"], "data_quality": burn["data_quality"], "label": burn["label"],
        "whale_40pct_7d_delta": None, "burner_max_gap_hours": None, "s2_airdrop_claimed_pct": None, "pool_kntq_depth_usd": None,
    }
    out["alert"] = alert_state(e30=burn["E"], whale_delta=None, zero_days=0,
                               low_fee_days=low_fee_streak([fee.get(d) for d in days], rules["thresholds"]["daily_fee_floor_usd"]),
                               airdrop_announced_unlocked=False, rules=rules)
    p = os.path.join(ROOT, "data", "onchain", "montra_audit.json")
    json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("montra_audit:", out["label"], out["alert"]["state"])


if __name__ == "__main__":
    main()
