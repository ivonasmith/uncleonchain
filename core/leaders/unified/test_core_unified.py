"""core-unified-1.0 验收：参考快照 2026-12-17 UTC 收盘下，计算结果必须和下面逐项对上（容差见各行）。
用法：python3 test_core_unified.py core_unified_params.json
接入网站后，把同样的断言放进 core/leaders/test_leaders.py 或 test_near.py。"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core_unified_calc import run

P = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "core_unified_params.json"), encoding="utf-8"))
R = run(P)
fails = []


def eq(name, got, want, tol):
    ok = got is not None and abs(got - want) <= tol
    print(("OK  " if ok else "FAIL"), name, round(got, 6) if got is not None else None, "≈", want)
    if not ok:
        fails.append(name)


s, n, b = R["SOL"], R["NEAR"], R["BTC"]
# SOL
eq("SOL EV", s["ev"], 203.875, 1e-6)
eq("SOL EV 倍数", s["ev_multiple"], 3.6335, 5e-4)
eq("SOL 压力底", s["D"]["used"], 43.0705, 5e-3)
eq("SOL 深水上沿", s["lines"]["z1_top"], 60.7404, 5e-3)
eq("SOL 尾部覆盖线", s["lines"]["pT"], 82.5417, 5e-3)
eq("SOL 第 2 档", s["tiers"][1]["price"], 54.8504, 5e-3)
eq("SOL 第 3 档", s["tiers"][2]["price"], 50.9238, 5e-3)
eq("SOL 赔率", s["odds_w_d"], 4.420, 5e-3)
eq("SOL 算术年化", s["ann_arith"], 0.7236, 5e-4)
eq("SOL 几何年化", s["ann_geo"], 0.5004, 5e-4)
assert s["zone"] == "Z1" and s["client"]["color"] == "red", "SOL 区位 / R4"
# NEAR
eq("NEAR EV", n["ev"], 5.0335, 1e-6)
eq("NEAR 压力底", n["D"]["used"], 0.9518, 5e-4)
eq("NEAR 深水上沿", n["lines"]["z1_top"], 1.6214, 5e-4)
eq("NEAR 尾部覆盖线", n["lines"]["pT"], 2.1778, 5e-4)
eq("NEAR EV/2", n["lines"]["ev_half"], 2.5168, 5e-4)
eq("NEAR 赔率", n["odds_w_d"], 1.089, 5e-3)
eq("NEAR 算术年化", n["ann_arith"], 0.4088, 5e-4)
eq("NEAR 几何年化", n["ann_geo"], 0.2225, 5e-4)
assert n["zone"] == "Z2" and n["client"]["color"] == "red", "NEAR 区位 / R4"
assert [round(x["price"], 2) for x in n["scenarios"]] == [0.75, 3.63, 7.0, 15.0], "NEAR V2.1 锁定情景价被改动"
# BTC
eq("BTC MVRV", b["mvrv"], 0.8913, 5e-4)
assert b["zone"] == "Z1", "BTC 区位"
eq("BTC MVRV 2.0 线", b["lines"]["mvrv_2.0"], 100622, 1)
# 验收 §5：区位芯片 / 距深水上沿 / 敏感性（改 btc_stress.level 三张卡同时重算）/ 压力底冻结 / 许可
eq("SOL 距深水上沿 %", s["pct_to_z1_top"], 0.0825, 5e-4)
eq("NEAR 距深水上沿 %", n["pct_to_z1_top"], -0.2742, 5e-4)
eq("BTC 距深水上沿 %（MVRV 1.0）", b["pct_to_z1_top"], 0.1219, 5e-4)
import copy
P2 = copy.deepcopy(P)
P2["global"]["btc_stress"]["level"] = 35700
R2 = run(P2)
eq("改 btc_stress.level = 35,700：SOL 深水上沿 58.63", R2["SOL"]["lines"]["z1_top"], 58.6263, 5e-3)
eq("改 btc_stress.level = 35,700：NEAR 深水上沿 1.575", R2["NEAR"]["lines"]["z1_top"], 1.5747, 5e-4)
Rl = run(P, live={"SOL": 70.0, "NEAR": 3.0})
eq("现价变动不改压力底（冻结）：SOL D", Rl["SOL"]["D"]["used"], s["D"]["used"], 1e-9)
assert Rl["SOL"]["zone"] == "Z2" and Rl["NEAR"]["zone"] == "Z3", "现价驱动区位（SOL 70 → Z2，NEAR 3.0 → Z3）"
from core_unified_calc import permission
assert permission(True, ["R4 结构红"], 0, 1)["text"] == "受限（宏观逆风 · R4 结构红）" and permission(True, [], 0, 0)["text"] == "受限（宏观逆风）"
assert permission(False, [], 1, 1)["level"] == "PAUSE" and permission(False, ["R4 结构红"], 0, 2)["level"] == "PAUSE" and permission(False, [], 0, 0)["level"] == "OPEN"
assert b["current_band"]["band"] == "0.8–0.9"
# 1.1：兑现四档 + 兑现档不含低于 EV 的情景锚
from core_unified_calc import validate_take_profit
for sym, want in (("SOL", [163.1, 203.875, 262.5, 459.375]), ("NEAR", [4.0268, 5.0335, 7.0, 15.0])):
    got = [t["price"] for t in R[sym]["take_profit"]]
    assert all(abs(x - y) < 5e-4 for x, y in zip(got, want)) and len(got) == 4, f"{sym} 兑现四档 {got}"
    assert all(t["share"] == 25 for t in R[sym]["take_profit"]), "各 25%"
    scen = {x["id"]: x["price"] for x in R[sym]["scenarios"]}
    assert not any(abs(scen[k] - g) < 1e-9 for k in ("tail", "weak") for g in got), f"{sym} 兑现档出现弱牛 / 尾部"
    assert all(scen[k] > R[sym]["ev"] for k in ("base", "bull")), "基准 / 乐观必须高于 EV 才能进档"
    assert abs(sum(x["weight"] * x["price"] for x in R[sym]["scenarios"]) - R[sym]["ev"]) < 1e-9
try:
    validate_take_profit([163.1, 113.75], 203.875, {"weak": 113.75}); raise SystemExit("弱牛价进兑现档应当报错")
except ValueError:
    pass
print("\n全部通过" if not fails else f"\n未通过 {len(fails)} 项：{fails}")
sys.exit(1 if fails else 0)
