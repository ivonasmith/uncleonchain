"""HYPE V2.2 验收：① 引擎实跑与部署包校验 JSON 零尾差；② 基线与引擎常量一致；③ 门禁 / 下沿硬约束；④ 公开站合规 grep（部署包清单第 2 节，扩到本页新增文件）；⑤ 产物关键字段。
用法：python3 core/leaders/hype/test_hype.py（任何一项不过 → 非零退出）"""
import json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import hype_model as M  # noqa: E402

DATA = os.environ.get("LP_DATA") or os.path.join(ROOT, "data")
OUT = os.environ.get("HYPE_OUT") or os.path.join(DATA, "leaders", "hype")
FAILS, N = [], 0


def ok(cond, msg):
    global N
    N += 1
    if not cond:
        FAILS.append(msg)


def diff(a, b, path=""):
    if isinstance(a, dict):
        for k in a:
            if k == "evaluated_at_utc":
                continue
            if k not in b:
                ok(False, f"缺 {path}{k}")
                continue
            diff(a[k], b[k], path + k + ".")
    else:
        ok(a == b, f"{path} 引擎 {a} != 部署包 {b}")


# ① 引擎实跑 = 部署包校验 JSON（零尾差）
ref = json.load(open(os.path.join(HERE, "hype_v2.2_validation_reference.json"), encoding="utf-8"))
r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "hype_v2.2_valuation_calc.py")], capture_output=True, text=True, check=True)
got = json.loads(r.stdout)
diff(got, ref)
diff(ref, got)
sc = ref["sotp_scenarios"]
ok(sc["base"]["price_circ"] == 28.29 and sc["base"]["price_weighted_end"] == 26.09 and sc["base"]["price_fdv"] == 8.95, "基档三口径 28.29 / 26.09 / 8.95")
ok(ref["supply_summary"]["weighted_year_end_static_m"] == 325.83, "加权年末供给 325.83M")
ok(ref["holder_yield_h_30d_ann_pct"] == 5.11, "H = 5.11%")
ok(sc["bear"]["price_weighted_end"] == 12.97 and sc["bull"]["price_weighted_end"] == 45.7 and sc["bull"]["price_circ"] == 49.54, "熊 / 牛档")
ok(M.evaluate(M.BASE["market_snapshot"]["price_usd"])["holder_yield_h_30d_ann_pct"] == 5.11, "model.evaluate 复现 H")

# ② 基线与引擎常量一致
bad = M.check_params()
ok(not bad, "基线参数：" + "; ".join(bad))

# ③ 门禁 / 下沿
g = M.gate_view()
ok(g["gate_status"] == "LIMITED" and (g["covered"], g["total"]) == (3, 7), "gate LIMITED 3/7")
ok(g["floor_render"] is False, "floor_render 必须为 false（per_asset_liability_coverage 为 null）")
ok(M.BASE["survival_layer_m3"]["per_asset_liability_coverage"] is None, "per_asset_liability_coverage 应为 null")
ruler = {x["id"]: x["usd"] for x in M.ruler()}
ok(ruler["ath"] == 97.96 and ruler["cf_bull"] == 49.54 and ruler["dd_band"] == [36.0, 45.0] and ruler["cf_base"] == [26.09, 28.29], "标尺价位")
ok(ruler["track_a"] == [82.61, 93.74], "轨道 A 打平带取引擎 p_star_annual（部署包文字写 82.59 / 93.78，引擎与校验 JSON 是 82.61 / 93.74）")
ok(all(13.09 not in (v if isinstance(v, list) else [v]) for v in ruler.values()), "标尺不含 $13.09")

# ④ 公开站合规 grep（部署包清单第 2 节 + 本页新增指令词）
PAT = re.compile(r"(position_pct|allocation_pct|target_weight|建议买入|严禁买入|严禁追买|建议卖出|抄底价|止盈价|无条件清仓|投委会|IC Executive|\[cite:|【持有|填写来源|supercexy\.gitbook\.io)")
EXTRA = re.compile(r"(买入|卖出|建仓|加仓|减仓|止损|止盈|仓位|抄底|逃顶|追高|\bbuy\b|\bsell\b|stop.?loss|take.?profit)", re.I)
scan = [os.path.join(HERE, "hype_baseline_v2.2.json"), os.path.join(HERE, "hype_v2.2_validation_reference.json"), os.path.join(HERE, "docs", "hype_v2.2_report_publish_edition.md"),
        os.path.join(ROOT, "core", "web", "hype.js"), os.path.join(ROOT, "core", "web", "hype.css"), os.path.join(HERE, "hype_model.py")]
scan += [os.path.join(OUT, f) for f in ("baseline.json", "live_price.json", "af_and_hlp.json", "page.json") if os.path.exists(os.path.join(OUT, f))]
for f in scan:
    t = open(f, encoding="utf-8").read()
    ok(not PAT.search(t), f"合规 grep 命中 {os.path.basename(f)}: {PAT.search(t) and PAT.search(t).group(0)}")
    if f.endswith((".js", ".json", ".css")) and "baseline" not in f:
        # 页面前端和公开 API：扩展指令词也要 0 命中（不含 hype_model.py 里的合规说明注释）
        ok(not EXTRA.search(t), f"指令词命中 {os.path.basename(f)}: {EXTRA.search(t) and EXTRA.search(t).group(0)}")

# ⑤ 产物
pj = os.path.join(OUT, "page.json")
if os.path.exists(pj):
    P = json.load(open(pj, encoding="utf-8"))
    ok(P["gate"]["floor_render"] is False and P["conditional_floor"]["render"] is False, "page.json floor_render=false")
    ok(P["gate"]["gate_status"] == "LIMITED", "page gate")
    ok(P["live"]["price_usd"] > 0 and P["live"]["model_a_state"] in ("ABOVE_BULL_SCENARIO", "BETWEEN_BASE_AND_BULL", "BETWEEN_BEAR_AND_BASE", "AT_OR_BELOW_BEAR_SCENARIO"), "live 字段")
    ok(len(P["series"]["hype"]) > 400, "HYPE 日线 > 400 根")
    ok("position_pct" not in json.dumps(P), "page.json 无 position_pct")
    for k in ("baseline", "live_price", "af_and_hlp", "history_ohlc"):
        e = json.load(open(os.path.join(OUT, k + ".json"), encoding="utf-8"))
        ok(all(x in e for x in ("schema_version", "as_of_utc", "stale", "source", "raw_hash")), f"{k}.json 信封字段")
else:
    ok(False, "没有 page.json（先跑 hype_daily.py）")

print(f"HYPE 验收：{N} 项，失败 {len(FAILS)}")
for f in FAILS:
    print("  ✗", f)
sys.exit(1 if FAILS else 0)
