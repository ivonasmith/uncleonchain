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
  python3 跑日更.py --core / --rest             # Actions 里分两段：先 拉日度～拉Arc，再链上新台之后的慢步骤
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
        r = subprocess.run([PY, os.path.join(BASE, name), *args], cwd=BASE, timeout=timeout)
        ok = r.returncode == 0
    except subprocess.TimeoutExpired:
        ok = False
        print(f"── {name} 超过 {timeout // 60} 分钟，强制结束（只影响这一块）")
    print(f"── {name} {'完成' if ok else '失败'}（{time.time() - t:.0f} 秒）\n")
    return ok


def main():
    core_only, rest_only = "--core" in sys.argv, "--rest" in sys.argv   # Actions 里分两段跑：--core 跑完先上传，--rest 再跑慢的链上步骤（12-08 起链上扫描把整台机器拖死，手续费数据跟着丢）
    print("── 网络预检")
    blocked = preflight()
    if "api.llama.fi" in blocked:
        print("\n⛔ DefiLlama 被网络策略拦截，今天出不了稿。需要在网络白名单放行：", "、".join(blocked))
        sys.exit(2)
    if blocked:
        print("⚠️ 部分数据源被拦截，相关板块会缺数：", "、".join(blocked))
    print()
    if not rest_only:
        if not step("拉日度.py"):
            sys.exit(3)
        extra = []
        if "--rebuild-from" in sys.argv:
            extra = ["--rebuild-from", sys.argv[sys.argv.index("--rebuild-from") + 1]]
        step("读销毁.py", extra)
        step("拉估值.py")
        step("拉Arc.py")
        if core_only:
            return
    step("拉链上新台.py", timeout=45 * 60)   # 链上自动发现新发射台（Robinhood / BSC / Base / Arc）；挂了只缺这一块
    step("拉新台线索.py", timeout=30 * 60)   # Solana 前端拆分 + GeckoTerminal 目录 + DEX Screener 自称 + 候选补身份
    step("发射台名录.py", timeout=15 * 60)   # 名录：DefiLlama 介绍 + 抓官网简介 / X / logo（data/onchain/档案.json、logo/）
    step("拉平台深度.py", timeout=15 * 60)   # 平台二级页：协议收入 / 给持币人逐日 + 平台币行情与逐日价格 → data/平台深度.json
    step("拉回购.py", timeout=12 * 60)        # 平台币日线 + 链上回购销毁逐日（MONTRA）→ data/onchain/回购日度.json
    step("拉回购维度.py", timeout=6 * 60)    # 回购对比补充维度：持币人数（GeckoTerminal）+ Hyperliquid OI → data/onchain/回购维度.json
    step("拉Solana发币.py", timeout=10 * 60)  # Solana 平台逐日发币数（Alchemy）→ data/onchain/Solana发币.json
    step("发射台预警.py")                     # 起量预警（首次 / 二次起量、币价异动）→ data/发射台预警.json，冻结事件只追加
    step("平台质量.py", timeout=15 * 60)     # 量的质量：发币 / 发币人 / 7 天存活（GeckoTerminal）→ data/onchain/平台质量.json，Alpha 雷达也读
    step("写平台介绍.py", timeout=20 * 60)   # 平台二级页面的 AI 研究摘要（Grok；没配 XAI_API_KEY 就跳过）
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
