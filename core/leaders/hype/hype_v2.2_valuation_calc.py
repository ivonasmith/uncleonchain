#!/usr/bin/env python3
"""
HYPE V2.2 Zero-Dependency Valuation & Supply Verification Engine
Snapshot: 2026-12-17 UTC | For uncleonchain.com /core/hype/
"""
import argparse
import json
import math
from datetime import datetime, timezone

BASELINE = {
    "as_of_utc": "2026-12-17T15:35:19Z",
    "price_usd": 65.653,
    "ath_intraday_usd": 97.96,
    "ath_close_usd": 97.20,
    "ma200_deviation_pct": -8.01,
    "supply": {
        "genesis_m": 1000.00,
        "af_burned_m": 50.361809,
        "adjusted_fdv_m": 949.638191,
        "economic_float_m": 300.53,
        "third_party_contested_m": {
            "coingecko": 237.50,
            "coincodex": 250.20,
            "tokenomist": 454.25
        }
    },
    "buyback": {
        "af_30d_daily_hype": 44179.05,
        "af_30d_daily_usd": 2762858.97,
        "annual_buyback_360d_usd_m": 994.629229,
        "annual_buyback_365d_usd_m": 1008.443524,
        "af_90d_daily_usd": 2291905.87,
        "aqav2_3period_mean_usd": 15137455.28,
        "aqav2_30d_annualized_usd_m": 184.172373
    },
    "sotp_scenarios": {
        "bear": {
            "weight": 0.25,
            "a1_native_m": 4948.20,
            "a2_hip3_m": 253.98,
            "b_aqav2_m": 920.86,
            "c_evm_m": 104.46,
            "d_central": 0.20,
            "d_reg": 0.15,
            "l_tail_m": 9.325637
        },
        "base": {
            "weight": 0.50,
            "a1_native_m": 9236.64,
            "a2_hip3_m": 507.96,
            "b_aqav2_m": 1197.12,
            "c_evm_m": 182.80,
            "d_central": 0.15,
            "d_reg": 0.10,
            "l_tail_m": 9.325637
        },
        "bull": {
            "weight": 0.25,
            "a1_native_m": 14844.60,
            "a2_hip3_m": 846.60,
            "b_aqav2_m": 1473.38,
            "c_evm_m": 261.14,
            "d_central": 0.10,
            "d_reg": 0.05,
            "l_tail_m": 9.325637
        }
    },
    "supply_tracks": {
        "track_a_low": {"label": "A 低速 6万/月", "monthly_m": 0.88, "annual_m": 10.61, "group": "A"},
        "track_a_high": {"label": "A 低速 18万/月", "monthly_m": 1.00, "annual_m": 12.04, "group": "A"},
        "track_b_3m_low": {"label": "B 非日历转移摊销 3月/6万", "monthly_m": 2.13, "annual_m": 14.36, "group": "B"},
        "track_b_3m_high": {"label": "B 非日历转移摊销 3月/18万", "monthly_m": 2.25, "annual_m": 15.79, "group": "B"},
        "track_b_6m_low": {"label": "B 非日历转移摊销 6月/6万", "monthly_m": 1.51, "annual_m": 14.36, "group": "B"},
        "track_b_6m_high": {"label": "B 非日历转移摊销 6月/18万", "monthly_m": 1.63, "annual_m": 15.79, "group": "B"},
        "track_c": {"label": "C 50%名义回归 4.96M/月", "monthly_m": 5.78, "annual_m": 69.41, "group": "C"},
        "track_d_core": {"label": "D 满额核心 9.92M/月", "monthly_m": 10.74, "annual_m": 128.93, "group": "D"},
        "track_d_total": {"label": "D 满额含社区 14.18M/月（已含质押排放）", "monthly_m": 14.18, "annual_m": 170.16, "group": "D"}
    },
    "track_weights": {"A": 0.40, "B": 0.30, "C": 0.20, "D": 0.10}
}


def compute_sotp_net(sc):
    gross = sc["a1_native_m"] + sc["a2_hip3_m"] + sc["b_aqav2_m"] + sc["c_evm_m"]
    net = gross * (1.0 - sc["d_central"]) * (1.0 - sc["d_reg"]) - sc["l_tail_m"]
    return gross, net


def compute_static_s_end(snapshot_price: float):
    s_circ = BASELINE["supply"]["economic_float_m"]
    b_360 = BASELINE["buyback"]["annual_buyback_360d_usd_m"]
    buyback_hype_m = b_360 / snapshot_price
    group_upper = {"A": 12.04, "B": 15.79, "C": 69.41, "D": 170.16}
    w = BASELINE["track_weights"]
    weighted_add_m = sum(w[k] * group_upper[k] for k in ["A", "B", "C", "D"])
    return round(s_circ + weighted_add_m - buyback_hype_m, 2), round(weighted_add_m, 3), round(buyback_hype_m, 2)


def evaluate(price: float, static_s_end_m: float = None):
    s_circ = BASELINE["supply"]["economic_float_m"]
    s_fdv = BASELINE["supply"]["adjusted_fdv_m"]
    b_360 = BASELINE["buyback"]["annual_buyback_360d_usd_m"]
    b_365 = BASELINE["buyback"]["annual_buyback_365d_usd_m"]

    s_end_calc, weighted_add_m, buyback_at_snap_m = compute_static_s_end(BASELINE["price_usd"])
    s_end = static_s_end_m if static_s_end_m is not None else s_end_calc
    buyback_at_price_m = b_360 / price

    sotp_out = {}
    for name, sc in BASELINE["sotp_scenarios"].items():
        gross, net = compute_sotp_net(sc)
        sotp_out[name] = {
            "weight": sc["weight"],
            "gross_usd_m": round(gross, 2),
            "net_usd_m": round(net, 2),
            "c_share_of_gross_pct": round(sc["c_evm_m"] / gross * 100.0, 2),
            "price_circ": round(net / s_circ, 2),
            "price_weighted_end": round(net / s_end, 2),
            "price_fdv": round(net / s_fdv, 2)
        }

    deviations = {}
    for denom_key, denom_val in [("circ", s_circ), ("weighted_end", s_end), ("fdv", s_fdv)]:
        ev = sum(sotp_out[n]["weight"] * (sotp_out[n]["net_usd_m"] / denom_val) for n in ["bear", "base", "bull"])
        arith_dev = (ev / price - 1.0) * 100.0
        log_ev = sum(
            sotp_out[n]["weight"] * math.log((sotp_out[n]["net_usd_m"] / denom_val) / price)
            for n in ["bear", "base", "bull"]
        )
        geom_dev = (math.exp(log_ev) - 1.0) * 100.0
        deviations[denom_key] = {
            "ev_usd": round(ev, 2),
            "arithmetic_deviation_pct": round(arith_dev, 2),
            "geometric_deviation_pct": round(geom_dev, 2)
        }

    base_net = sotp_out["base"]["net_usd_m"]
    standalone_track_base = {}
    for k, ann_add in [("A", 12.04), ("B", 15.79), ("C", 69.41), ("D", 170.16)]:
        sk = s_circ + ann_add - buyback_at_snap_m
        standalone_track_base[k] = {
            "year_end_supply_m": round(sk, 2),
            "base_price_usd": round(base_net / sk, 2)
        }

    tracks_eval = {}
    for tid, t in BASELINE["supply_tracks"].items():
        p_star_m = (b_360 / 12.0) / t["monthly_m"]
        p_star_y = b_360 / t["annual_m"]
        rsr_m = p_star_m / price
        rsr_y = p_star_y / price
        nby_m = ((buyback_at_price_m / 12.0 - t["monthly_m"]) / s_circ) * 100.0
        nby_y = ((buyback_at_price_m - t["annual_m"]) / s_circ) * 100.0
        tracks_eval[tid] = {
            "label": t["label"],
            "monthly_add_m": t["monthly_m"],
            "annual_add_m": t["annual_m"],
            "p_star_monthly_usd": round(p_star_m, 2),
            "p_star_annual_usd": round(p_star_y, 2),
            "rsr_monthly": round(rsr_m, 3),
            "rsr_annual": round(rsr_y, 3),
            "nby_monthly_pct": round(nby_m, 2),
            "nby_annual_pct": round(nby_y, 2)
        }

    mcap_circ_m = price * s_circ
    mcap_fdv_m = price * s_fdv
    holder_yield_h_pct = (b_365 / mcap_circ_m) * 100.0

    base_sc = BASELINE["sotp_scenarios"]["base"]
    c_disc_m = base_sc["c_evm_m"] * (1.0 - base_sc["d_central"]) * (1.0 - base_sc["d_reg"])
    exch_only_base_m = base_net - c_disc_m

    if price > sotp_out["bull"]["price_circ"]:
        model_a_state = "ABOVE_BULL_SCENARIO"
    elif price > sotp_out["base"]["price_circ"]:
        model_a_state = "BETWEEN_BASE_AND_BULL"
    elif price > sotp_out["bear"]["price_circ"]:
        model_a_state = "BETWEEN_BEAR_AND_BASE"
    else:
        model_a_state = "AT_OR_BELOW_BEAR_SCENARIO"

    return {
        "evaluated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "input_price_usd": round(price, 3),
        "drawdown_from_ath_pct": round((price / BASELINE["ath_intraday_usd"] - 1.0) * 100.0, 2),
        "holder_yield_h_30d_ann_pct": round(holder_yield_h_pct, 2),
        "model_a_state": model_a_state,
        "supply_summary": {
            "economic_float_m": s_circ,
            "weighted_year_end_static_m": s_end,
            "adjusted_fdv_m": round(s_fdv, 2),
            "dilution_multiple_g": round(s_fdv / s_circ, 3),
            "weighted_annual_add_m": weighted_add_m,
            "annual_buyback_hype_at_snapshot_m": buyback_at_snap_m
        },
        "sotp_scenarios": sotp_out,
        "expected_deviations_static_supply": deviations,
        "standalone_track_base_prices": standalone_track_base,
        "supply_tracks": tracks_eval,
        "implied_option_premium_usd_b": {
            "circ": round((mcap_circ_m - exch_only_base_m) / 1000.0, 2),
            "fdv": round((mcap_fdv_m - exch_only_base_m) / 1000.0, 2)
        }
    }


def main():
    parser = argparse.ArgumentParser(description="HYPE V2.2 Valuation Verification Engine")
    parser.add_argument("--price", type=float, default=BASELINE["price_usd"], help="HYPE price in USD")
    parser.add_argument("--out", type=str, default="", help="Optional JSON output path")
    args = parser.parse_args()
    s_end_static, _, _ = compute_static_s_end(BASELINE["price_usd"])
    result = evaluate(args.price, static_s_end_m=s_end_static)
    result["reference_price_ladder_static_supply"] = {
        str(p): evaluate(p, static_s_end_m=s_end_static)["expected_deviations_static_supply"]
        for p in [65.653, 45.0, 36.0, 28.29]
    }
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
