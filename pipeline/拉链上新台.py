#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发射台日更 · 链上自动发现新发射台 → data/onchain/<链>.json

不靠 DefiLlama、不靠 KOL 名单：每天扫前一个 UTC 完整日（UTC+0）链上全部「从 0 地址铸币」事件，
挑出「一次铸出整数供应量」的新币（发射台发的币几乎都是 10 亿 / 1 亿这种整数；LP 份额、稳定币增发不是），
再看发这个币的交易调用的是哪个合约 —— 那就是「发币工厂」（发射台的路由 / 工厂合约）。
按工厂统计每天：新币数、发币人数（查过交易的那部分）、样本币。和历史比，网站上标新出现、正在起量的工厂。

  · 交易 to 为空 = 个人直接部署合约发币，不算发射台，单独计数。
  · 通用基础设施（账户抽象入口、多重调用等）和已知发射台的名字在 config/launchpad_factories.json；漏掉的、认错的大叔在这里补。
  · 节点：Robinhood Chain、Arc 用公共节点，失败自动改用 Alchemy；BSC、Base 的公共节点不接受「不指定合约地址」的日志查询，
    只能用 Alchemy（GitHub Secret ALCHEMY_KEY，key 放在网址里）。
  · 省额度：新币先按「铸给谁」分组（日志里自带，不花调用），每组只抽几笔交易认工厂，每天每条链最多查 TX_CAP 笔交易。
    发币人数因此是「查过的交易里有几个不同发币人」，是下限。
  · 只要昨天的数；之前的每次往回补 1 天，最多补到 BACKFILL_TARGET 天前（太久的平台多半没活下来，没意义）。

用法：python3 拉链上新台.py [robinhood|bsc|base|arc ...]
"""
import json, os, sys, time, datetime as dt, urllib.request, urllib.error
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
from common import DATA, today_utc, shift

TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
ZERO = "0x" + "0" * 64
ROUND = 10 ** 21          # 整数供应量：18 位小数下是 1,000 枚的整数倍
BACKFILL_TARGET = 14      # 往回最多补到几天前
BACKFILL_PER_RUN = 1      # 每次日更顺带补几天旧的
BASELINE_DAYS = 3         # 数据最早几天里就出现的工厂记「基线」（早就存在，不算新）
KEEP_DAYS = 120
SAMPLES = 3               # 每个工厂每天留几个样本币
SURV_N = 30               # 存活样本：当天发币 ≥ SURV_MIN 的工厂多留 30 个币地址，7 天后查还在不在交易（平台质量.py）
SURV_MIN = 20
SURV_KEEP = 10            # 存活样本只留最近 10 天
PER_GROUP = 3             # 每个「铸给谁」分组抽几笔交易认工厂
TX_CAP = 4000             # 每条链每天最多查几笔交易
UA = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0 (launchpad-daily)"}
KEY = os.environ.get("ALCHEMY_KEY", "").strip()

# 链配置：公共 = 免费节点（优先）；alchemy = 你的 key 开通了的网络名（公共失败时兜底，没开通就填 None）；
# 跨度 = 单次日志查询的块数；抽样 = k 表示每小时只扫前 1/k（量太大的链），计数 ×k 估算。
# 2026-11-06 用 .github/workflows/probe-rpc.yml 在 Actions 里实测：BSC 只有 Alchemy 能做无地址日志查询；
# Base 免费节点只能一次查 50 块（一天 8,640 次）太慢，继续用 Alchemy；其余各链官方 / drpc 免费节点都行。
CHAINS = {
    "robinhood": {"名称": "Robinhood Chain", "公共": "https://rpc.mainnet.chain.robinhood.com", "alchemy": "robinhood-mainnet",
                  "浏览器": "https://explorer.chain.robinhood.com", "跨度": 30000},
    "bsc": {"名称": "BSC", "公共": None, "alchemy": "bnb-mainnet", "浏览器": "https://bscscan.com", "跨度": 2000},
    "base": {"名称": "Base", "公共": None, "alchemy": "base-mainnet", "浏览器": "https://basescan.org", "跨度": 2000},
    "arc": {"名称": "Arc", "公共": "https://rpc.mainnet.arc.io", "alchemy": "arc-mainnet", "浏览器": "https://explorer.arc.io", "跨度": 5000},
    "ethereum": {"名称": "Ethereum", "公共": "https://eth.drpc.org", "alchemy": "eth-mainnet", "浏览器": "https://etherscan.io", "跨度": 50},
    "arbitrum": {"名称": "Arbitrum", "公共": "https://arb1.arbitrum.io/rpc", "alchemy": "arb-mainnet", "浏览器": "https://arbiscan.io", "跨度": 1000},
    "optimism": {"名称": "Optimism", "公共": "https://mainnet.optimism.io", "alchemy": None, "浏览器": "https://optimistic.etherscan.io", "跨度": 200},
    "polygon": {"名称": "Polygon", "公共": "https://polygon.drpc.org", "alchemy": "polygon-mainnet", "浏览器": "https://polygonscan.com", "跨度": 50},
    "xlayer": {"名称": "X Layer", "公共": "https://rpc.xlayer.tech", "alchemy": None, "浏览器": "https://www.oklink.com/xlayer", "跨度": 50, "抽样": 3},
    "monad": {"名称": "Monad", "公共": "https://rpc.monad.xyz", "alchemy": None, "浏览器": "https://monadscan.com", "跨度": 50, "抽样": 6},
    "hyperevm": {"名称": "HyperEVM", "公共": "https://hyperliquid.drpc.org", "alchemy": None, "浏览器": "https://hyperevmscan.io", "跨度": 200, "间隔": 0.3, "抽样": 2,
                 "备用": ["https://rpc.hyperliquid.xyz/evm"]},
    "ink": {"名称": "Ink", "公共": "https://rpc-gel.inkonchain.com", "alchemy": None, "浏览器": "https://explorer.inkonchain.com", "跨度": 1000},
    "abstract": {"名称": "Abstract", "公共": "https://api.mainnet.abs.xyz", "alchemy": None, "浏览器": "https://abscan.org", "跨度": 1000},
    "berachain": {"名称": "Berachain", "公共": "https://rpc.berachain.com", "alchemy": None, "浏览器": "https://berascan.com", "跨度": 1000},
    # avalanche 2026-11-13 撤掉：近 30 天发射台手续费份额不到 0.01%，两个免费节点 20 分钟都扫不完一天
    "sonic": {"名称": "Sonic", "公共": "https://rpc.soniclabs.com", "alchemy": None, "浏览器": "https://sonicscan.org", "跨度": 1000},
    "mantle": {"名称": "Mantle", "公共": "https://rpc.mantle.xyz", "alchemy": None, "浏览器": "https://mantlescan.xyz", "跨度": 1000},
    "plasma": {"名称": "Plasma", "公共": "https://rpc.plasma.to", "alchemy": None, "浏览器": "https://plasmascan.to", "跨度": 1000},
    "zksync": {"名称": "zkSync Era", "公共": "https://mainnet.era.zksync.io", "alchemy": None, "浏览器": "https://explorer.zksync.io", "跨度": 1000},
    "unichain": {"名称": "Unichain", "公共": "https://mainnet.unichain.org", "alchemy": None, "浏览器": "https://uniscan.xyz", "跨度": 1000},
    "stable": {"名称": "Stable", "公共": "https://rpc.stable.xyz", "alchemy": None, "浏览器": "https://stablescan.xyz", "跨度": 1000},
    "megaeth": {"名称": "MegaETH", "公共": "https://mainnet.megaeth.com/rpc", "alchemy": None, "浏览器": "https://megaexplorer.xyz", "跨度": 1000},
    # Hyperliquid 系新链 Elysium（Kinetiq，chainId 99901）：2026-11-11 用 probe-rpc 从 chainid.network 找到官方免费节点，
    # 无地址日志查询可用，约 0.14 秒一块（一天约 60 万块）、一天约 13 万条铸币事件
    "elysium": {"名称": "Elysium（Hyperliquid 系）", "公共": "https://rpc.elysium.kinetiq.xyz", "alchemy": None, "浏览器": "https://elysium.kinetiq.xyz", "跨度": 1000, "抽样": 2},   # 11-10 首扫 41.9 万条铸币事件，回补那天 20 分钟没跑完
}
OUT_DIR = os.path.join(DATA, "onchain")
CALLS = Counter()         # (链, 节点) → 今天调用了多少次（看 Alchemy 额度用）；多条链并行跑
CHAIN_BUDGET = 20 * 60    # 每条链每次最多跑 20 分钟，超时就停，不拖垮日更


class Timeout(RuntimeError):
    pass


class RpcError(RuntimeError):
    pass


def _post(url, payload, timeout=120, tries=4):
    body = json.dumps(payload).encode()
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=UA), timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code in (400, 401, 403, 413):       # 400 / 413 多半是范围太大，交给上层二分；401 / 403 是没权限
                break
            if e.code == 429:                        # 免费节点限流：多等一会儿
                time.sleep(10 * (i + 1))
                continue
        except Exception as e:
            last = str(e)[:120]
            if "rate limit" in last.lower():
                time.sleep(10 * (i + 1))
                continue
        time.sleep(2 * (i + 1))
    raise RuntimeError(last)


class Node:
    def __init__(self, url, label, chain, deadline, gap=0.0):
        self.url, self.label, self.chain, self.deadline, self.gap = url, label, chain, deadline, gap

    def call(self, method, params):
        if time.time() > self.deadline:
            raise Timeout("超过本链时间上限")
        if self.gap:
            time.sleep(self.gap)
        CALLS[(self.chain, self.label)] += 1
        for i in range(4):
            j = _post(self.url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
            if "error" in j and "rate limit" in str(j["error"]).lower():
                time.sleep(10 * (i + 1))
                continue
            break
        if "error" in j:
            raise RpcError(str(j["error"].get("message") or j["error"]))
        return j["result"]

    def batch(self, calls, size=50):
        out = []
        for i in range(0, len(calls), size):
            part = calls[i:i + size]
            CALLS[(self.chain, self.label)] += len(part)
            try:
                j = _post(self.url, [{"jsonrpc": "2.0", "id": k, "method": m, "params": p} for k, (m, p) in enumerate(part)])
                res = {x.get("id"): x.get("result") for x in j} if isinstance(j, list) else {}
            except Exception:
                res = {}
            out += [res.get(k) for k in range(len(part))]
        return out


def nodes_for(key, ch):
    dl = time.time() + CHAIN_BUDGET
    ns = []
    if ch["公共"]:
        ns.append(Node(ch["公共"], "公共", key, dl, ch.get("间隔", 0.0)))
    for i, u in enumerate(ch.get("备用", []), 2):  # 第二个免费节点：官方节点限流 / 太慢时换它，仍不花钱
        ns.append(Node(u, f"公共{i}", key, dl, ch.get("间隔", 0.0)))
    if KEY and ch["alchemy"]:
        ns.append(Node(f"https://{ch['alchemy']}.g.alchemy.com/v2/{KEY}", "Alchemy", key, dl))
    return ns


def _bts(n, b):
    blk = n.call("eth_getBlockByNumber", [hex(b), False])
    return int(blk["timestamp"], 16) if blk else None


def first_block_at(n, ts, hi):
    """时间戳 ≥ ts 的第一个块（二分）。下界按出块速度估到「目标时刻再往前 3 天」，避开节点已裁剪的远古块。"""
    t_hi = _bts(n, hi)
    t_ref = _bts(n, max(1, hi - 10000))
    spb = max((t_hi - t_ref) / 10000, 0.01) if (t_hi and t_ref) else 1.0
    lo = max(1, int(hi - (t_hi - ts + 3 * 86400) / spb)) if t_hi else 1
    while lo < hi:
        mid = (lo + hi) // 2
        t = _bts(n, mid)
        if t is None or t < ts:                 # 拿不到（裁剪）当作太早
            lo = mid + 1
        else:
            hi = mid
    return lo


def _logs(n, a, b):
    try:
        return n.call("eth_getLogs", [{"fromBlock": hex(a), "toBlock": hex(b), "topics": [TRANSFER, ZERO]}])
    except (RpcError, RuntimeError) as e:
        if isinstance(e, Timeout):
            raise
        m = str(e).lower()
        if b > a and any(k in m for k in ("exceed", "limit", "too many", "spans", "range", "10000", "response size", "too big", "http 400", "http 413")):
            mid = (a + b) // 2
            return _logs(n, a, mid) + _logs(n, mid + 1, b)
        raise


def scan_day(n, ch, d):
    t0 = int(dt.datetime.fromisoformat(d).replace(tzinfo=dt.timezone.utc).timestamp())
    head = int(n.call("eth_blockNumber", []), 16)
    b0 = first_block_at(n, t0, head)
    b1 = first_block_at(n, t0 + 86400, head) - 1
    k = ch.get("抽样") or 1
    if k > 1:                                    # 每小时只扫开头 1/k 的块
        per_h = (b1 - b0 + 1) / 24
        spans = [(int(b0 + h * per_h), int(b0 + h * per_h + per_h / k) - 1) for h in range(24)]
    else:
        spans = [(b0, b1)]
    # 每个币取它这一天的第一笔铸币交易；那笔交易里铸出的合计是整数供应量才算「新发的币」；记下铸得最多的接收方
    # 12-11：边拉边聚合，不再把一整天的日志全攒在内存里（Base / BSC 一天上百万条，8 条链并行，疑似把 Actions 机器撑爆 → 「runner received a shutdown signal」）
    first_tx, amt, to_amt = {}, defaultdict(int), defaultdict(Counter)
    nlogs = 0
    for a0, a1 in spans:
        x = a0
        while x <= a1:
            y = min(a1, x + (ch["跨度"] if n.label == "公共" else min(ch["跨度"], 2000)) - 1)
            part = _logs(n, x, y)
            nlogs += len(part)
            for l in part:
                tok, h = l["address"].lower(), l["transactionHash"]
                first_tx.setdefault(tok, h)
                if first_tx[tok] != h or l.get("data") in (None, "0x", ""):
                    continue
                try:
                    v = int(l["data"], 16)
                except ValueError:
                    continue
                amt[tok] += v
                if len(l.get("topics") or []) > 2:
                    to_amt[tok]["0x" + l["topics"][2][-40:]] += v
            del part
            x = y + 1
    new = {t: h for t, h in first_tx.items() if amt[t] > 0 and amt[t] % ROUND == 0}
    # 按「铸给谁」分组；每组抽 PER_GROUP 笔交易认工厂；单币一组（每个币一个曲线合约那种）按剩余额度逐个查
    groups = defaultdict(list)
    for t in new:
        groups[(to_amt[t].most_common(1) or [("?", 0)])[0][0]].append(t)
    order = sorted(groups.items(), key=lambda kv: -len(kv[1]))
    want, budget = [], TX_CAP
    for g, toks in order:
        k = min(len(toks), PER_GROUP)
        if budget < k:
            break
        want += toks[:k]
        budget -= k
    hs = sorted({new[t] for t in want})
    txs = dict(zip(hs, n.batch([("eth_getTransactionByHash", [h]) for h in hs])))
    fac = {}
    direct = unknown = selfmint = 0
    for g, toks in order:
        seen = [txs.get(new[t]) for t in toks[:PER_GROUP] if new[t] in txs]
        seen = [s for s in seen if s]
        if not seen:
            unknown += len(toks)
            continue
        tos = Counter((s.get("to") or "").lower() for s in seen)
        to = tos.most_common(1)[0][0]
        if not to:
            direct += len(toks)
            continue
        if to in toks:                   # 交易调用的就是这个币自己（公开铸币 / 刷量类代币），不是发币工厂
            selfmint += len(toks)
            continue
        f = fac.setdefault(to, {"币": 0, "人": set(), "样本": [], "存活": []})
        f["币"] += len(toks)
        f["人"].update((s.get("from") or "").lower() for s in seen if (s.get("to") or "").lower() == to)
        for t in toks:
            if len(f["样本"]) < SAMPLES:
                f["样本"].append(t)
        f["存活"] += toks[:max(0, SURV_N - len(f["存活"]))]
    # 只发了 1 个币的合约（多是个人用的路由 / 一次性合约）只记个数，不落明细，控制文件大小；候选门槛是 7 天 ≥ 30 个币，不影响发现
    keep = {a: v for a, v in fac.items() if v["币"] >= 2}
    surv = {a: v["存活"] for a, v in keep.items() if v["币"] >= SURV_MIN}
    if k > 1:                                    # 抽样：数量按比例放大成全天估算；只发了 1 个币的不放大
        for v in keep.values():
            v["币"] *= k
        return {"块": [b0, b1], "抽样": k, "铸币事件": nlogs * k, "新币": len(new) * k, "直接部署": direct * k, "未识别": unknown * k,
                "查交易": len(hs), "单币合约": len(fac) - len(keep), "代币自铸": selfmint, "_存活": surv,
                "工厂": {a: [v["币"], len(v["人"]), v["样本"]] for a, v in sorted(keep.items(), key=lambda kv: -kv[1]["币"])}}
    return {"块": [b0, b1], "铸币事件": nlogs, "新币": len(new), "直接部署": direct, "未识别": unknown,
            "查交易": len(hs), "单币合约": len(fac) - len(keep), "代币自铸": selfmint, "_存活": surv,
            "工厂": {a: [v["币"], len(v["人"]), v["样本"]] for a, v in sorted(keep.items(), key=lambda kv: -kv[1]["币"])}}


def _save(path, db, days, end, ch, key, err=None):
    for d in [d for d in days if d < shift(end, -KEEP_DAYS)]:
        del days[d]
    db["逐日"] = dict(sorted(days.items()))
    sv = db.get("存活样本") or {}
    db["存活样本"] = {d: sv[d] for d in sorted(sv) if d >= shift(end, -(SURV_KEEP - 1))}
    # 首次出现：所有已扫日子里最早出现的那天；落在数据最早 BASELINE_DAYS 天内的记「基线」
    ds = sorted(days)
    first = {}
    if ds:
        cut = shift(ds[0], BASELINE_DAYS - 1)
        for d in ds:
            for a in days[d]["工厂"]:
                first.setdefault(a, "基线" if d <= cut else d)
    db["首次出现"] = first
    db["状态"] = "ok" if not err else f"失败：{err}"
    db["更新UTC"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
    db["调用"] = {lb: n for (c, lb), n in CALLS.items() if c == key}
    json.dump(db, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))



def run_chain(key, ch):
    path = os.path.join(OUT_DIR, f"{key}.json")
    db = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    db.update({"链": ch["名称"], "浏览器": ch["浏览器"]})
    days = db.setdefault("逐日", {})
    ns = nodes_for(key, ch)
    if not ns:
        db["状态"] = "待接入：缺 Alchemy key（GitHub Secret ALCHEMY_KEY）"
        json.dump(db, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print(f"  {ch['名称']}：{db['状态']}")
        return
    end = shift(today_utc(), -1)
    todo = [end] if end not in days else []
    old, d = [], shift(end, -1)                    # 往回补：从最近的缺口开始，每次 BACKFILL_PER_RUN 天
    while d >= shift(end, -(BACKFILL_TARGET - 1)) and len(old) < BACKFILL_PER_RUN:
        if d not in days:
            old.append(d)
        d = shift(d, -1)
    err, used = None, None
    for d in todo + old:
        t = time.time()
        r = None
        for n in ns:                               # 公共节点优先，失败换 Alchemy
            try:
                r = scan_day(n, ch, d)
                used = n.label
                break
            except Exception as e:
                err = f"{d} {n.label}：{str(e)[:160]}"
                print(f"  {ch['名称']} {d} {n.label} 失败：{e}")
        if r is None:
            break
        r["节点"] = used
        db.setdefault("存活样本", {})[d] = r.pop("_存活", {})
        days[d] = r
        err = None
        _save(path, db, days, end, ch, key)      # 每扫完一天就落盘：被限时 / 看门狗杀掉也不丢已扫的天，下游照常用上次结果
        print(f"  {ch['名称']} {d}（{used}）：铸币事件 {r['铸币事件']:,}，新币 {r['新币']:,}，工厂 {len(r['工厂'])}，"
              f"直接部署 {r['直接部署']}，未识别 {r['未识别']}，查交易 {r['查交易']}（{time.time() - t:.0f} 秒）")
    _save(path, db, days, end, ch, key, err)


def _watchdog(sec):
    """整个脚本的墙钟上限：慢吐数据的节点能让 urllib 的单次读一直挂住，Node.call 的时间上限查不到；到点直接退出（各链每天已落盘，沿用上次）。"""
    import threading

    def boom():
        print(f"⏱ 超过 {sec // 60} 分钟，看门狗强制退出（已扫完的天已落盘，其余沿用上次）", flush=True)
        os._exit(0)
    t = threading.Timer(sec, boom)
    t.daemon = True
    t.start()


def main():
    _watchdog(int(os.environ.get("CHAIN_WALL", 22 * 60)))
    os.makedirs(OUT_DIR, exist_ok=True)
    only = [a for a in sys.argv[1:] if a in CHAINS]
    todo = [(k, ch) for k, ch in CHAINS.items() if not only or k in only]

    def one(kc):
        k, ch = kc
        try:
            run_chain(k, ch)
        except Exception as e:           # 一条链挂了不影响别的链，也不拦日更
            print(f"  {ch['名称']} 失败：{e}", flush=True)
    # 各链用的是不同节点，并行跑；每条链自带 20 分钟上限
    with ThreadPoolExecutor(max_workers=6) as ex:
        list(ex.map(one, todo))
    tot = Counter()
    for (c, lb), n in CALLS.items():
        tot[lb] += n
    print(f"  调用合计：{dict(tot)}", flush=True)


if __name__ == "__main__":
    main()
