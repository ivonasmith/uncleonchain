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


def test_whale_outflow_triggers_r1_red():
    d = M.whale_delta_7d([1000] * 7 + [900])
    assert d == -100
    s = M.alert_state(e30=0.9, whale_delta=d, zero_days=0, low_fee_days=0, airdrop_announced_unlocked=False, rules=R)
    assert s["state"] == "red"


def test_seven_zero_buyback_days_triggers_r2_red():
    z = M.zero_buyback_streak([5, 0, 0, 0, 0, 0, 0, 0])
    assert z == 7
    s = M.alert_state(e30=0.9, whale_delta=0, zero_days=z, low_fee_days=0, airdrop_announced_unlocked=False, rules=R)
    assert s["state"] == "red"


def test_yellow_and_green_and_gray():
    kw = dict(whale_delta=0, zero_days=0, airdrop_announced_unlocked=False, rules=R)
    assert M.alert_state(e30=0.6, low_fee_days=0, **kw)["state"] == "yellow"
    assert M.alert_state(e30=0.9, low_fee_days=7, **kw)["state"] == "yellow"
    assert M.alert_state(e30=0.9, low_fee_days=0, **kw)["state"] == "green"
    assert M.alert_state(e30=None, low_fee_days=0, **kw)["state"] == "gray"


def test_burner_gap_hours():
    assert M.burner_max_gap_hours([0, 3600, 3600 * 31]) == 30
    assert M.burner_max_gap_hours([0]) is None
