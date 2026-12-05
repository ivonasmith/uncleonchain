"""AI 突发事件卡（只读、零判灯权）+ Grok 调用门控。
本模块只负责：① 把 Grok 任务写下的 data/leaders/events/<SYM>.json 读成事件卡，任何异常（缺文件 / 非法 JSON / 超时 / 429 / 过期）一律「事件扫描暂不可用」，
绝不误报「近期无重大事件」；② 调用前的门控（合并扫面、6h 冷却、单币日上限 3 次、月预算硬顶）。Grok 调用本身（grok-4.7 + Live Search + Structured Outputs）
等 XAI key 配好再接，门控已就绪、可测。"""
import datetime as dt, json, os

COOLDOWN_H, DAILY_CAP = 6, 3
FIELDS = ("event_title", "impact_type", "triggered_at_utc", "trigger_value", "source_urls")
IMPACT = {"MACRO_BETA": "大盘 Beta 拖累", "MACRO_BETA_AND_FUD": "大盘 Beta 拖累", "SPECIFIC_FUNDAMENTAL": "专属基本面破位"}
EMPTY = {"scan_status": "UNAVAILABLE", "active": False, "message": "事件扫描暂不可用"}


def load_card(path, now, max_age_h=36):
    try:
        d = json.load(open(path, encoding="utf-8"))
        scanned = dt.datetime.strptime(d["scanned_at_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
        if (now - scanned).total_seconds() > max_age_h * 3600:
            return dict(EMPTY, message="事件扫描已过期，暂不可用")
        if d.get("scan_status") != "OK":
            return dict(EMPTY)
        ev = d.get("events")
        if not isinstance(ev, list):
            return dict(EMPTY)
        if not ev:
            return {"scan_status": "OK", "active": False, "message": "近期无重大事件", "scanned_at_utc": d["scanned_at_utc"]}
        e = ev[0]
        if any(k not in e for k in FIELDS):
            return dict(EMPTY)
        return {"scan_status": "OK", "active": True, "scanned_at_utc": d["scanned_at_utc"], "triggered_at_utc": e["triggered_at_utc"], "trigger_value": e["trigger_value"],
                "event_title": e["event_title"], "impact_type": e["impact_type"], "impact_label": IMPACT.get(e["impact_type"], "待定性"), "source_urls": e["source_urls"][:3]}
    except Exception:  # noqa
        return dict(EMPTY)


def gate(ledger, sym, now, trigger, monthly_budget_usd, spent_usd):
    """是否允许调用 Grok。ledger[sym] = {'last': iso, 'day': 'YYYY-MM-DD', 'n': 次数}。trigger = 'daily' | 'anomaly'。返回 (允许, 原因)。"""
    if spent_usd >= monthly_budget_usd:
        return False, "MONTHLY_BUDGET"
    if trigger == "daily":
        return True, "DAILY_MERGED_SCAN"          # 每日 UTC 00:30 一次合并扫整个白名单，不按币拆
    s = ledger.get(sym) or {}
    if s.get("last") and (now - dt.datetime.strptime(s["last"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)).total_seconds() < COOLDOWN_H * 3600:
        return False, "COOLDOWN_6H"
    if s.get("day") == now.strftime("%Y-%m-%d") and s.get("n", 0) >= DAILY_CAP:
        return False, "DAILY_CAP_3"
    return True, "ANOMALY"


def anomaly(ret24h_pct, ret_std90_pct, rel_btc_pct, oi_jump=False, r_switch=False, macro_switch=False):
    """异动触发：24h 波动 ≥ max(10%, 2.5×90 日收益标准差)、相对 BTC > 7%、清算 / OI 突增、R 灯或宏观切换。"""
    th = max(10.0, 2.5 * (ret_std90_pct or 0))
    return abs(ret24h_pct or 0) >= th or abs(rel_btc_pct or 0) > 7 or oi_jump or r_switch or macro_switch
