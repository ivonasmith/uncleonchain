#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发射台日更 · 一键跑
顺序：网络预检 → 拉日度 → 读销毁 → 拉估值 → 拉Arc → 拉链上新台 → 出看板 → 打包（Claude 侧）
      仓库里加 --site：出看板 → 拉宏观 → 写日志 → 出网站
  拉日度失败 = 整期作废（没有手续费就没有看板）；其余步骤失败不拦截，看板上会标出缺哪块。
  ⚠️ 读销毁必须排在拉估值之前，否则 PONS 估值滞后一天（旧流程实测踩过）。

用法：
  python3 跑日更.py                             # 日常
  python3 跑日更.py --rebuild-from 2026-08-23   # 同时重算这一天以来的 PONS 逐日销毁
  python3 跑日更.py --core / --mid / --slow / --wrap
      # Actions 里分四段（12-11 起）：core 拉日度～拉Arc；mid 只依赖日度的快步骤（平台深度 / 回购 / 预警）；
      # slow 链上扫描 + 线索 + 名录（会拖死，单独限时）；wrap 收尾（预警 + 出看板，永远要跑到）。--rest = mid + slow + wrap（兼容旧用法）
  python3 跑日更.py --site                      # GitHub 仓库里用：再拉宏观、写解读日志、生成 site/ 静态网站
  目录里没有的步骤脚本会自动跳过（仓库里没有 打包.py，Claude 工具目录里没有 出网站.py）。
退出码：0 正常；2 网络被拦截；3 拉日度失败；4 出看板失败；5 出网站失败
"""
import sys, subprocess, time, os
from common import BASE, preflight

PY = sys.executable


def step(name, args=(), timeout=None):
    if not os.path.exists(os.path.join(BASE, name)):
        print(f"── {name} 不在本目录，跳过\n")
        return True
    t = time.time()
    try:
        r = subprocess.run([PY, "-u", os.path.join(BASE, name), *args], cwd=BASE, timeout=timeout)   # -u：被杀时日志也留得下来（12-10 第二段 18 分钟零输出，没法定位）
        ok = r.returncode == 0
    except subprocess.TimeoutExpired:
        ok = False
        print(f"── {name} 超过 {timeout // 60} 分钟，强制结束（只影响这一块）")
    print(f"── {name} {'完成' if ok else '失败'}（{time.time() - t:.0f} 秒）\n")
    return ok


def main():
    flags = set(sys.argv)
    legacy_rest = "--rest" in flags
    do_core = not (flags & {"--mid", "--slow", "--wrap"}) and not legacy_rest or "--core" in flags
    do_mid = not (flags & {"--core", "--slow", "--wrap"}) or "--mid" in flags or legacy_rest
    do_slow = not (flags & {"--core", "--mid", "--wrap"}) or "--slow" in flags or legacy_rest
    do_wrap = not (flags & {"--core", "--mid", "--slow"}) or "--wrap" in flags or legacy_rest
    print("── 网络预检")
    blocked = preflight()
    if "api.llama.fi" in blocked:
        print("\n⛔ DefiLlama 被网络策略拦截，今天出不了稿。需要在网络白名单放行：", "、".join(blocked))
        sys.exit(2)
    if blocked:
        print("⚠️ 部分数据源被拦截，相关板块会缺数：", "、".join(blocked))
    print()
    if do_core:
        if not step("拉日度.py"):
            sys.exit(3)
        extra = []
        if "--rebuild-from" in sys.argv:
            extra = ["--rebuild-from", sys.argv[sys.argv.index("--rebuild-from") + 1]]
        step("读销毁.py", extra)
        step("拉估值.py")
        step("拉Arc.py")
    if do_mid:   # 快步骤只依赖日度数据，先跑，不被慢的链上扫描拖死（12-08 起链上扫描挂满整段，预警 / 平台深度跟着停更）
        step("拉平台深度.py", timeout=15 * 60)   # 平台二级页：协议收入 / 给持币人逐日 + 平台币行情与逐日价格 → data/平台深度.json
        step("拉回购.py", timeout=12 * 60)        # 平台币日线 + 链上回购销毁逐日（MONTRA）→ data/onchain/回购日度.json
        step("montra_audit.py", timeout=6 * 60)    # MONTRA 链上闭环审计：理论 / 实付 / E + 红黄绿灯 → data/onchain/montra_audit.json（失败自动降级 gray）
        step("拉回购维度.py", timeout=6 * 60)    # 回购对比补充维度：持币人数（GeckoTerminal）+ Hyperliquid OI → data/onchain/回购维度.json
        step("拉Solana发币.py", timeout=10 * 60)  # Solana 平台逐日发币数（Alchemy）→ data/onchain/Solana发币.json
        step("发射台预警.py")                     # 起量预警（首次 / 二次起量、币价异动）→ data/发射台预警.json，冻结事件只追加
    if do_slow and os.environ.get("LP_SKIP_SLOW"):
        print("── 慢步骤（链上扫描 / 线索 / 名录）按 LP_SKIP_SLOW 跳过，沿用仓库里上次的结果\n")
    elif do_slow:   # 慢步骤：每步自带限时，整段在 workflow 里还有总限时；挂了只缺链上这一块
        step("拉链上新台.py", timeout=25 * 60)   # 链上自动发现新发射台（Robinhood / BSC / Base / Arc）
        step("拉新台线索.py", timeout=12 * 60)   # Solana 前端拆分 + GeckoTerminal 目录 + DEX Screener 自称 + 候选补身份
        step("发射台名录.py", timeout=10 * 60)   # 名录：DefiLlama 介绍 + 抓官网简介 / X / logo（data/onchain/档案.json、logo/）
        step("平台质量.py", timeout=15 * 60)     # 量的质量：发币 / 发币人 / 7 天存活（GeckoTerminal）→ data/onchain/平台质量.json，Alpha 雷达也读
        step("写平台介绍.py", timeout=10 * 60)   # 平台二级页面的 AI 研究摘要（Grok；没配 XAI_API_KEY 就跳过）
    if do_wrap:   # 收尾：带上链上新数据重算预警（冻结事件只追加，重跑安全）+ 出看板。workflow 里 if: always()，慢步骤被杀也会跑到
        step("发射台预警.py")
    if not do_wrap:
        return
    if not step("出看板.py"):
        sys.exit(4)
    if "--site" in sys.argv:
        step("拉宏观.py")      # 宏观四层 + 板块快照；单个数据源挂了只影响对应指标，不拦截
        step("写日志.py")      # 每日解读日志（冻结）+ 周 / 月复盘
        if not step("出网站.py"):
            sys.exit(5)
    else:
        step("打包.py")      # 刷新 输出/发布/（台账 + 工具包），随看板一起发布到 Artifact


if __name__ == "__main__":
    main()
