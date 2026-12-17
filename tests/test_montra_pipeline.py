import os, sys, copy
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline"))
import pytest
import montra_audit as M

R = M.load_rules()


def test_buyback_is_70pct_of_protocol_revenue_and_028pct_of_volume():
    assert M.effective_ratio(R) == pytest.approx(0.70)
    assert R["protocol_fee_bps"] * R["buyback_ratio"] == pytest.approx(28)   # 0.4% × 70% = 0.28% 交易额
    assert M.theory_daily(10000, R) == pytest.approx(7000)


def test_inconsistent_config_rejected():
    bad = copy.deepcopy(R); bad["treasury_ratio"] = 0.5
    with pytest.raises(ValueError):
        M.effective_ratio(bad)


def test_missing_burner_address_is_gray_unknown():
    r0 = copy.deepcopy(R); r0["contracts"]["token_burner"]["address"] = "0x2b32...7c45"
    f = M.fulfilment(5000, 10000, r0, burner_events_ok=True)
    assert (f["status"], f["data_quality"], f["E"], f["label"]) == ("gray", "unknown", None, "待接入")


def test_short_prefix_address_not_valid():
    assert not M.valid_addr("0x2b32...7c45")
    assert M.valid_addr("0x" + "ab" * 20)


def test_full_address_and_events_gives_E():
    r = R
    assert M.valid_addr(r["contracts"]["token_burner"]["address"]) and M.valid_addr(r["contracts"]["whale_40pct_watch"]["address"])
    f = M.fulfilment(7000, 10000, r, burner_events_ok=True)
    assert f["E"] == pytest.approx(0.7) and f["status"] == "ok"
    assert M.fulfilment(7000, 10000, r, burner_events_ok=False)["status"] == "gray"


KW = dict(e30=0.9, whale_max_out=0, zero_days=0, rev_yellow_days=0, rev_red_days=0, airdrop_announced_unlocked=False, rules=R)


def test_whale_single_out_5m_yellow_20m_red_r1():
    assert M.alert_state(**{**KW, "whale_max_out": 5_000_000})["state"] == "yellow"
    assert M.alert_state(**{**KW, "whale_max_out": 4_999_999})["state"] == "green"
    s = M.alert_state(**{**KW, "whale_max_out": 20_000_000})
    assert s["state"] == "red" and "R1" in s["reasons"][0]


def test_seven_zero_buyback_days_triggers_r2_red():
    z = M.zero_buyback_streak([5, 0, 0, 0, 0, 0, 0, 0])
    assert z == 7
    assert M.alert_state(**{**KW, "zero_days": z})["state"] == "red"


def test_rev7_streaks_and_thresholds():
    low = [4000] * 13                         # 13 天 → 滚动 7 日窗口 7 个
    assert M.rev7_streak(low, 5000) == 7
    assert M.rev7_streak([6000] * 13, 5000) == 0
    assert M.rev7_streak([2000] * 20, 2860) == 14
    assert M.rev7_streak([2000] * 6 + [None] + [2000] * 3, 2860) == 0   # 缺数不当 0
    assert M.alert_state(**{**KW, "rev_yellow_days": 7})["state"] == "yellow"
    assert M.alert_state(**{**KW, "rev_yellow_days": 6})["state"] == "green"
    assert M.alert_state(**{**KW, "rev_red_days": 14})["state"] == "red"


def test_e30_yellow_and_gray():
    assert M.alert_state(**{**KW, "e30": 0.6})["state"] == "yellow"
    assert M.alert_state(**{**KW, "e30": None})["state"] == "gray"


def test_whale_labels_and_burner_gap():
    w = R["contracts"]["whale_40pct_watch"]
    assert w["verification"] == "unverified_safe" and w["attribution"] == "contested"
    assert M.burner_max_gap_hours([0, 3600, 3600 * 31]) == 30
    assert M.burner_max_gap_hours([0]) is None
