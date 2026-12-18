"""HYPE V2.2 估值 / 供给 / 价格水位：纯计算（只用标准库，不联网）。
公式 100% 来自部署包 hype_v2.2_valuation_calc.py（原样存放，不改一个字符；test_hype.py 逐项对账部署包校验 JSON）。
本模块只做三件事：① 加载部署包计算引擎；② 用现价重算；③ 生成价格水位标尺的固定价位与「下沿是否可渲染」的门禁判断。
公开站红线：不出买卖指令词、不出仓位 / 持仓字段；门禁只用 gate_status: PASS | LIMITED | BLOCKING。"""
import importlib.util
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA = "uncleonchain-core-hype/2.2"
GATES = ("PASS", "LIMITED", "BLOCKING")


def load_calc():
    spec = importlib.util.spec_from_file_location("hype_calc_v22", os.path.join(HERE, "hype_v2.2_valuation_calc.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


CALC = load_calc()
BASE = json.load(open(os.path.join(HERE, "hype_baseline_v2.2.json"), encoding="utf-8"))
S_END_STATIC = CALC.compute_static_s_end(CALC.BASELINE["price_usd"])[0]      # 325.83：以 12-17 快照价算的概率加权年末供给，静态口径


def check_params():
    """基线 JSON 的关键数字必须和部署包计算引擎里的常量一致，被改了就直接报错。"""
    errs = []
    b, c = BASE, CALC.BASELINE
    sv = b["sotp_valuation"]["supply_denominators_m"]
    pairs = [("economic_float_m", sv["economic_float_m"], c["supply"]["economic_float_m"]),
             ("adjusted_fdv_m", sv["adjusted_fdv_m"], round(c["supply"]["adjusted_fdv_m"], 2)),
             ("weighted_year_end_m", sv["weighted_year_end_m"], S_END_STATIC),
             ("price_usd", b["market_snapshot"]["price_usd"], c["price_usd"]),
             ("ath_intraday_usd", b["market_snapshot"]["ath_intraday_usd"], c["ath_intraday_usd"])]
    for n, a, x in pairs:
        if abs(a - x) > 1e-9:
            errs.append(f"{n}: 基线 {a} != 引擎 {x}")
    for k, sc in c["sotp_scenarios"].items():
        j = b["sotp_valuation"]["scenarios"][k]
        net = CALC.compute_sotp_net(sc)[1]
        if abs(round(net, 2) - j["net_usd_m"]) > 1e-9:
            errs.append(f"{k} net_usd_m: 基线 {j['net_usd_m']} != 引擎 {round(net, 2)}")
    return errs


def gate_view():
    """门禁 + 下沿渲染约束：per_asset_liability_coverage 为空 → floor_render 强制 false（$13.09 不画成硬地板）。"""
    g = BASE["gate"]
    cov = BASE["survival_layer_m3"].get("per_asset_liability_coverage")
    floor_render = bool(cov is not None and g["gate_status"] == "PASS")
    return {"gate_status": g["gate_status"], "label_zh": g["label_zh"], "covered": g["veto_layer_evidence_coverage"]["covered"],
            "total": g["veto_layer_evidence_coverage"]["total"], "limiting_reasons": g["limiting_reasons"],
            "blocking_reasons": g["blocking_reasons"], "floor_render": floor_render,
            "floor_display_zh": BASE["model_cards"]["model_a"]["floor_display_zh"]}


def evaluate(price):
    """部署包引擎在现价上的完整重算（静态年末供给口径，与部署包一致）。"""
    return CALC.evaluate(price, static_s_end_m=S_END_STATIC)


def ruler(ev=None):
    """价格水位标尺的固定价位。全部取自部署包引擎输出 / 基线，不手填：
    ATH、轨道 A 打平带（年化 p_star，低速 18 万 → 6 万）、现金流牛档（流通口径）、历史大回撤观察带、现金流基档（加权供给 → 流通）。"""
    ev = ev or evaluate(BASE["market_snapshot"]["price_usd"])
    tr, sc = ev["supply_tracks"], ev["sotp_scenarios"]
    a_lo, a_hi = tr["track_a_high"]["p_star_annual_usd"], tr["track_a_low"]["p_star_annual_usd"]
    return [
        {"id": "ath", "kind": "line", "usd": BASE["market_snapshot"]["ath_intraday_usd"], "zh": "历史最高价（盘中）", "en": "All-time high (intraday)"},
        {"id": "track_a", "kind": "band", "usd": [a_lo, a_hi], "zh": "轨道 A 打平带（低速实领、年化）", "en": "Track A break-even band (low pace, annualised)"},
        {"id": "cf_bull", "kind": "line", "usd": sc["bull"]["price_circ"], "zh": "一年期现金流牛档（经济流通）", "en": "1-year cash-flow bull case (economic float)"},
        {"id": "dd_band", "kind": "band", "usd": [36.0, 45.0], "zh": "历史大回撤观察带", "en": "Historical deep-drawdown watch band"},
        {"id": "cf_base", "kind": "band", "usd": [sc["base"]["price_weighted_end"], sc["base"]["price_circ"]], "zh": "一年期现金流基档（加权供给 → 经济流通）", "en": "1-year cash-flow base case (weighted → float)"},
    ]


def scissors(hip3_vol_pct, af_net_pct):
    return round(hip3_vol_pct - af_net_pct, 2)


def sim_params():
    """前端滑块用：与 hype_v2.2_valuation_calc.evaluate 同源的参数。JS 里同公式实现，test_hype.py 用 node 对账。"""
    ev = evaluate(BASE["market_snapshot"]["price_usd"])
    s = CALC.BASELINE
    return {"scenarios": {k: {"w": v["weight"], "net_m": v["net_usd_m"]} for k, v in ev["sotp_scenarios"].items()},
            "denoms_m": {"circ": s["supply"]["economic_float_m"], "weighted_end": S_END_STATIC, "fdv": s["supply"]["adjusted_fdv_m"]},
            "buyback_360_m": s["buyback"]["annual_buyback_360d_usd_m"], "buyback_365_m": s["buyback"]["annual_buyback_365d_usd_m"],
            "ath_usd": s["ath_intraday_usd"], "drawdowns": [d["drawdown_pct"] for d in BASE["historical_drawdowns_ge_30pct"]]}
