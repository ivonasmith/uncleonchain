# -*- coding: utf-8 -*-
"""链上大叔研究台 · 网站视觉系统与前端脚本（出网站.py 引用）

  SITE_CSS    全站样式。所有颜色走 CSS 变量：深色（默认，终端风）/ 浅色两套，<html data-theme> 切换。
  HEAD_JS     放在 <head> 里最先执行：读本地保存的主题，避免页面先白后黑闪一下。
  UI_JS       太阳 / 月亮单按钮切换主题（记在 localStorage）。
  CHART_JS    交互式走势图（纯 SVG，无第三方库）：时间范围按钮、阈值线、历史分位带、十字线 + 悬停读数、同页多图联动、
              堆叠面积（金额 / 份额切换）、对数坐标。数据从 /data/... 的 JSON 读。
  SHARE_JS    一键生成分享长图（html2canvas，长图固定深色水印版）。

视觉：变量定稿见 docs/UI规范.md（tokens v2.1）：深色底 #05070c · 卡片 #0b0e17 · 涨 #12e5b8 · 跌 #ff456e · 越界 #cf6bff；
      浅色底 #f5f7fa · 卡片 #fff · 涨 #007864 · 跌 #c2183f · 越界 #a21caf。品牌青柠只用在导航和按钮上，不用在数字上。
      多序列图用经过色盲校验的 8 色分类色板（固定顺序，颜色跟着实体走，不跟排名走），第 9 个起并入「其他」。
"""

SITE_CSS = r"""
/* tokens v2.1（docs/UI规范.md）：新语义变量 + 旧名别名；新代码只用新名 */
:root,:root[data-theme="dark"]{--bg-canvas:#05070c;--bg-surface:#0b0e17;--bg-surface-elevated:#111624;--bg-surface-hover:#161c2e;--bg-surface-sunken:#070a10;
--border-subtle:rgba(255,255,255,.06);--border-default:rgba(255,255,255,.11);--border-strong:rgba(255,255,255,.22);
--text-primary:#edf1f7;--text-secondary:#a6b0c3;--text-muted:#848fa6;--text-inverse:#05070c;
--brand-accent:#a3e635;--brand-hover:#bef264;--brand-text:#a3e635;--brand-on-accent:#05070c;--brand-bg:rgba(163,230,53,.12);--brand-border:rgba(163,230,53,.32);--brand-focus:#a3e635;
--signal-up:#12e5b8;--signal-up-bg:rgba(18,229,184,.12);--signal-up-border:rgba(18,229,184,.30);--signal-down:#ff456e;--signal-down-bg:rgba(255,69,110,.13);--signal-down-border:rgba(255,69,110,.32);
--status-warn:#f5a623;--status-warn-bg:rgba(245,166,35,.13);--status-warn-border:rgba(245,166,35,.32);--status-alert:#cf6bff;--status-alert-bg:rgba(207,107,255,.14);--status-alert-border:rgba(207,107,255,.38);
--status-info:#5c9cff;--status-info-bg:rgba(92,156,255,.13);--status-info-border:rgba(92,156,255,.32);--status-neutral:#94a3b8;--status-neutral-bg:rgba(148,163,184,.12);--status-neutral-border:rgba(148,163,184,.26);
--temp-1:#5282ff;--temp-2:#66c2ff;--temp-3:#9aa6ba;--temp-4:#f0b443;--temp-5:#ff7a33;
--chart-1:#5c93ff;--chart-2:#f274b8;--chart-3:#a78bfa;--chart-4:#f9844a;--chart-5:#e07be0;--chart-6:#94a3b8;--chart-grid:rgba(255,255,255,.06);--chart-axis:rgba(255,255,255,.16);
--shadow-xs:0 1px 2px rgba(0,0,0,.40);--shadow-sm:0 4px 12px rgba(0,0,0,.48);--shadow-md:0 10px 28px rgba(0,0,0,.60);--shadow-lg:0 20px 48px rgba(0,0,0,.72);--shadow-inset-top:inset 0 1px 0 rgba(255,255,255,.04);
--focus-ring:0 0 0 2px var(--bg-canvas),0 0 0 4px var(--brand-focus);
--glow1:rgba(18,229,184,.07);--glow2:rgba(163,230,53,.05);
--wash:rgba(255,255,255,.015);--glass1:rgba(255,255,255,.035);--glass2:rgba(255,255,255,.01);--side:rgba(7,9,15,.92);--topbar:rgba(5,7,12,.9);--scrim:rgba(0,0,0,.55);--toast:#11161f;--s7:#9085e9;--s8:#e66767;--s9:#5b6274;--s10:#2dd4bf;--s11:#e8c547;--s12:#f0a8f5;--s13:#7dd3fc;--cyc-winter:#6b9fdc;--cyc-spring:#4bbca7;--cyc-summer:#f4b44f;--cyc-autumn:#e78b64;--cyc-steady:#8b94a5;--cyc-drift-dn:#b9876b;--cyc-drift-up:#7fae8f;--l2-bull:#22c55e;--l2-risk:#f97316;--l2-pb:#fdba74;--l2-bear:#ef4444;--l2-zone:#a855f7;--l2-rec:#3b82f6;--c-solana:#c084fc;--c-robinhood:#4ade80;--c-bsc:#fbbf24;--c-base:#60a5fa;--c-arc:#22d3ee;--c-monad:#a78bfa;--c-ethereum:#94a3b8;--c-other:#4b5364;
--bg:var(--bg-canvas);--card:var(--bg-surface);--card2:var(--bg-surface-elevated);--thead:var(--bg-surface-elevated);--hover:var(--bg-surface-hover);--line:var(--border-subtle);--line2:var(--border-default);--grid:var(--chart-grid);--ink:var(--text-primary);--ink2:var(--text-secondary);--muted:var(--text-muted);
--up:var(--signal-up);--up-bg:var(--signal-up-bg);--up-bd:var(--signal-up-border);--dn:var(--signal-down);--dn-bg:var(--signal-down-bg);--dn-bd:var(--signal-down-border);--warn:var(--status-warn);--warn-bg:var(--status-warn-bg);--warn-bd:var(--status-warn-border);--cool:var(--status-info);--cool-bg:var(--status-info-bg);--cool-bd:var(--status-info-border);
--lime:var(--brand-accent);--lime-ink:var(--brand-text);--on-lime:var(--brand-on-accent);--lime-bg:var(--brand-bg);--lime-bd:var(--brand-border);--s1:var(--chart-1);--s2:var(--chart-2);--s3:var(--chart-3);--s4:var(--chart-4);--s5:var(--chart-5);--s6:var(--chart-6);--cyc-t1:var(--temp-1);--cyc-t2:var(--temp-2);--cyc-t3:var(--temp-3);--cyc-t4:var(--temp-4);--cyc-t5:var(--temp-5);
--mono:ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,"Liberation Mono",monospace;
--sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Inter,"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans SC",sans-serif;
color-scheme:dark}
:root[data-theme="light"]{--bg-canvas:#f5f7fa;--bg-surface:#ffffff;--bg-surface-elevated:#eef2f6;--bg-surface-hover:#e6ecf2;--bg-surface-sunken:#e9eef4;
--border-subtle:rgba(15,23,42,.08);--border-default:rgba(15,23,42,.15);--border-strong:rgba(15,23,42,.28);
--text-primary:#0f172a;--text-secondary:#334155;--text-muted:#556378;--text-inverse:#ffffff;
--brand-accent:#a3e635;--brand-hover:#84cc16;--brand-text:#3f6212;--brand-on-accent:#0f172a;--brand-bg:rgba(132,204,22,.16);--brand-border:rgba(63,98,18,.34);--brand-focus:#3f6212;
--signal-up:#007864;--signal-up-bg:rgba(0,120,100,.10);--signal-up-border:rgba(0,120,100,.28);--signal-down:#c2183f;--signal-down-bg:rgba(194,24,63,.09);--signal-down-border:rgba(194,24,63,.26);
--status-warn:#9a4d00;--status-warn-bg:rgba(217,119,6,.12);--status-warn-border:rgba(154,77,0,.28);--status-alert:#a21caf;--status-alert-bg:rgba(162,28,175,.10);--status-alert-border:rgba(162,28,175,.30);
--status-info:#1d4ed8;--status-info-bg:rgba(29,78,216,.09);--status-info-border:rgba(29,78,216,.26);--status-neutral:#475569;--status-neutral-bg:rgba(71,85,105,.10);--status-neutral-border:rgba(71,85,105,.24);
--temp-1:#244ed8;--temp-2:#0369a1;--temp-3:#525f73;--temp-4:#965700;--temp-5:#b53f00;
--chart-1:#2454d6;--chart-2:#ad1a6d;--chart-3:#6d28d9;--chart-4:#b5450b;--chart-5:#9b239b;--chart-6:#4c5b73;--chart-grid:rgba(15,23,42,.07);--chart-axis:rgba(15,23,42,.22);
--shadow-xs:0 1px 2px rgba(15,23,42,.05);--shadow-sm:0 3px 10px rgba(15,23,42,.07);--shadow-md:0 8px 24px rgba(15,23,42,.10);--shadow-lg:0 18px 42px rgba(15,23,42,.14);--shadow-inset-top:none;
--focus-ring:0 0 0 2px var(--brand-accent),0 0 0 4px var(--brand-focus);
--glow1:rgba(0,120,100,.06);--glow2:rgba(132,204,22,.07);
--wash:rgba(15,23,42,.02);--glass1:rgba(255,255,255,.92);--glass2:rgba(255,255,255,.80);--side:rgba(255,255,255,.94);--topbar:rgba(255,255,255,.92);--scrim:rgba(15,23,42,.35);--toast:#ffffff;--s7:#4a3aa7;--s8:#e34948;--s9:#94a3b8;--s10:#0f766e;--s11:#a16207;--s12:#a21caf;--s13:#0369a1;--cyc-winter:#2f6fbf;--cyc-spring:#16806d;--cyc-summer:#a86b00;--cyc-autumn:#c2552a;--cyc-steady:#5f6b7d;--cyc-drift-dn:#8e5a3c;--cyc-drift-up:#3d7a52;--l2-bull:#16a34a;--l2-risk:#ea580c;--l2-pb:#f59e0b;--l2-bear:#dc2626;--l2-zone:#9333ea;--l2-rec:#2563eb;--c-solana:#9333ea;--c-robinhood:#16a34a;--c-bsc:#b45309;--c-base:#2563eb;--c-arc:#0891b2;--c-monad:#7c3aed;--c-ethereum:#64748b;--c-other:#94a3b8;
--bg:var(--bg-canvas);--card:var(--bg-surface);--card2:var(--bg-surface-elevated);--thead:var(--bg-surface-elevated);--hover:var(--bg-surface-hover);--line:var(--border-subtle);--line2:var(--border-default);--grid:var(--chart-grid);--ink:var(--text-primary);--ink2:var(--text-secondary);--muted:var(--text-muted);
--up:var(--signal-up);--up-bg:var(--signal-up-bg);--up-bd:var(--signal-up-border);--dn:var(--signal-down);--dn-bg:var(--signal-down-bg);--dn-bd:var(--signal-down-border);--warn:var(--status-warn);--warn-bg:var(--status-warn-bg);--warn-bd:var(--status-warn-border);--cool:var(--status-info);--cool-bg:var(--status-info-bg);--cool-bd:var(--status-info-border);
--lime:var(--brand-accent);--lime-ink:var(--brand-text);--on-lime:var(--brand-on-accent);--lime-bg:var(--brand-bg);--lime-bd:var(--brand-border);--s1:var(--chart-1);--s2:var(--chart-2);--s3:var(--chart-3);--s4:var(--chart-4);--s5:var(--chart-5);--s6:var(--chart-6);--cyc-t1:var(--temp-1);--cyc-t2:var(--temp-2);--cyc-t3:var(--temp-3);--cyc-t4:var(--temp-4);--cyc-t5:var(--temp-5);
color-scheme:light}
*{box-sizing:border-box}
html,body{background:var(--bg);margin:0}
body{color:var(--ink);font:14.5px/1.65 var(--sans);-webkit-font-smoothing:antialiased;min-height:100vh}
body:before{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;
background:radial-gradient(700px 420px at 12% -8%,var(--glow1),transparent 70%),radial-gradient(640px 420px at 100% 108%,var(--glow2),transparent 70%)}
a{color:inherit}
a:hover{color:var(--lime-ink)}
.num,.mono{font-family:var(--mono);font-variant-numeric:tabular-nums}
svg.ic{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:1.4;stroke-linecap:round;stroke-linejoin:round;flex:none}

/* ---- 外壳：左侧常驻导航 ---- */
.side{position:fixed;top:0;left:0;bottom:0;width:236px;z-index:30;background:var(--side);
border-right:1px solid var(--line);display:flex;flex-direction:column;padding:18px 14px;backdrop-filter:blur(12px)}
.brand{display:flex;align-items:center;gap:11px;text-decoration:none;padding:4px 6px 14px}
.brand .av{width:38px;height:38px;border-radius:50%;box-shadow:0 0 0 1.5px var(--lime),0 0 18px rgba(163,230,53,.25)}
.brand b{display:block;font-size:15px;font-weight:700;letter-spacing:.2px;color:var(--ink)}
.brand i{display:block;font-style:normal;font-family:var(--mono);font-size:9.5px;letter-spacing:1.4px;color:var(--muted);margin-top:2px}
.tools{display:flex;align-items:center;gap:8px;padding:0 6px 14px;border-bottom:1px solid var(--line);margin-bottom:10px}
.lang{display:inline-flex;border:1px solid var(--line2);border-radius:8px;overflow:hidden;font:600 11.5px/1 var(--sans)}
.lang a{padding:6px 10px;text-decoration:none;color:var(--ink2)}
.lang a.on{background:var(--lime);color:var(--on-lime)}
.lang a:not(.on):hover{background:var(--hover);color:var(--ink)}
.thm{display:inline-flex;align-items:center;justify-content:center;width:30px;height:28px;border:1px solid var(--line2);border-radius:8px;
background:transparent;color:var(--ink2);cursor:pointer;padding:0}
.thm:hover{color:var(--ink);background:var(--hover)}
.thm .sun{display:none}.thm .moon{display:block}
:root[data-theme="light"] .thm .sun{display:block}:root[data-theme="light"] .thm .moon{display:none}
.snav{display:flex;flex-direction:column;gap:2px;flex:1;overflow-y:auto}
.sgrp{font-family:var(--mono);font-size:10px;letter-spacing:1.6px;color:var(--muted);padding:12px 10px 6px;text-transform:uppercase}
.snav a{display:flex;align-items:center;gap:10px;padding:8px 10px;border-radius:8px;text-decoration:none;color:var(--ink2);
font-size:13.5px;position:relative;transition:background .15s,color .15s}
.snav a:hover{background:var(--hover);color:var(--ink)}
.snav a.on{background:var(--lime-bg);color:var(--ink)}
.snav a.on:before{content:"";position:absolute;left:-14px;top:7px;bottom:7px;width:3px;border-radius:0 3px 3px 0;background:var(--lime)}
.snav a.on svg.ic{color:var(--lime-ink)}
.sfoot{border-top:1px solid var(--line);padding:14px 6px 0;font-size:11.5px;color:var(--muted);line-height:1.6}
.live{display:flex;align-items:center;gap:7px;font-family:var(--mono);font-size:10.5px;color:var(--ink2)}
.live i{width:7px;height:7px;border-radius:50%;background:var(--up);box-shadow:0 0 8px var(--up);animation:pulse 2.4s infinite}
@keyframes pulse{50%{opacity:.35}}
.sfoot a{display:inline-block;margin-top:8px;color:var(--ink2);text-decoration:none;font-family:var(--mono);font-size:11.5px}
.sfoot p{margin:8px 0 0;font-size:10.5px}
.main{margin-left:236px;position:relative;z-index:1;min-height:100vh;display:flex;flex-direction:column}
.mi{width:100%;max-width:1280px;margin:0 auto;padding:26px 36px 56px;flex:1}
.mi.narrow{max-width:900px}
.foot{border-top:1px solid var(--line);color:var(--muted);font-size:11.5px;padding:18px 36px;display:flex;gap:10px 22px;flex-wrap:wrap}
.foot a{color:var(--muted)}
.topbar{display:none}
.navtg{display:none}
@media (max-width:960px){
 .side{transform:translateX(-100%);transition:transform .2s;width:264px}
 .navtg:checked~.side{transform:none}
 .navtg:checked~.scrim{display:block}
 .scrim{display:none;position:fixed;inset:0;background:var(--scrim);z-index:25}
 .main{margin-left:0}
 .topbar{display:flex;align-items:center;gap:10px;position:sticky;top:0;z-index:20;padding:10px 16px;
  background:var(--topbar);border-bottom:1px solid var(--line);backdrop-filter:blur(10px)}
 .topbar label{cursor:pointer;display:flex;padding:6px;border:1px solid var(--line2);border-radius:8px}
 .topbar .home{display:flex;align-items:center;gap:8px;text-decoration:none;font-weight:700;font-size:14px;min-width:0}
 .topbar .home span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
 .topbar img{width:26px;height:26px;border-radius:50%;box-shadow:0 0 0 1.5px var(--lime)}
 .topbar .sp{flex:1}
 .mi{padding:18px 16px 40px}
 .ph .stamp{text-align:left}
 .foot{padding:16px}
}

/* ---- 面包屑 ---- */
.crumbs{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;font-size:13px;color:var(--muted);margin:0 0 14px}
.crumbs a{padding:6px 0}
.crumbs a{color:var(--ink2);text-decoration:none;border-bottom:1px dashed var(--line2)}
.crumbs a:hover{color:var(--lime-ink);border-color:var(--lime-ink)}
.crumbs .sep{opacity:.6}
.crumbs .cur{color:var(--ink)}

/* ---- 页头 ---- */
.ph{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:10px 24px;margin-bottom:22px}
.eyebrow{font-family:var(--mono);font-size:10.5px;letter-spacing:1.8px;color:var(--lime-ink);text-transform:uppercase}
h1{font:700 26px/1.25 var(--sans);letter-spacing:-.2px;margin:6px 0 0}
h2{font:600 17px/1.35 var(--sans);margin:34px 0 12px;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
h2 .sub{font-weight:400;font-size:12.5px;color:var(--muted)}
h3{font:600 14.5px/1.4 var(--sans);margin:22px 0 8px}
.lede{color:var(--ink2);max-width:78ch;margin:10px 0 0;font-size:14px}
.stamp{font-family:var(--mono);font-size:11px;color:var(--muted);text-align:right;line-height:1.7}
.stamp b{color:var(--ink2);font-weight:500}
.note{border:1px dashed var(--line2);border-radius:10px;padding:10px 14px;font-size:12.5px;color:var(--ink2);margin:0 0 16px;background:var(--wash)}

/* ---- 卡片 ---- */
.glass{background:linear-gradient(180deg,var(--glass1),var(--glass2));border:1px solid var(--line);
border-radius:14px;backdrop-filter:blur(14px) saturate(140%);-webkit-backdrop-filter:blur(14px) saturate(140%)}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px}
.grid{display:grid;gap:12px}
.g4{grid-template-columns:repeat(4,minmax(0,1fr))}.g3{grid-template-columns:repeat(3,minmax(0,1fr))}
.g2{grid-template-columns:repeat(2,minmax(0,1fr))}.g5{grid-template-columns:repeat(5,minmax(0,1fr))}
@media(max-width:1100px){.g4,.g5{grid-template-columns:repeat(2,minmax(0,1fr))}.g3{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:640px){.g4,.g3,.g2,.g5{grid-template-columns:1fr}}

.verdict{padding:20px 22px;display:flex;gap:18px;align-items:center;flex-wrap:wrap;margin-bottom:14px;position:relative;overflow:hidden}
.verdict:after{content:"";position:absolute;right:-60px;top:-60px;width:220px;height:220px;border-radius:50%;
background:radial-gradient(circle,var(--glow1),transparent 70%)}
.verdict .lbl{font-family:var(--mono);font-size:10px;letter-spacing:1.6px;color:var(--muted);text-transform:uppercase}
.verdict .txt{font-size:17px;font-weight:600;line-height:1.5;margin:6px 0 10px;max-width:70ch}
.verdict .body{flex:1;min-width:260px}
.l1line{font-family:var(--mono);font-size:11.5px;color:var(--ink2);line-height:1.7;margin-top:10px;padding-top:10px;border-top:1px dashed var(--line2);word-break:break-word}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip{display:inline-flex;align-items:center;gap:6px;font-size:11.5px;padding:3px 9px;border-radius:999px;
border:1px solid var(--line2);color:var(--ink2);white-space:nowrap}
.chip i{width:6px;height:6px;border-radius:50%;background:currentColor}
.t-up{color:var(--up)}.t-dn{color:var(--dn)}.t-warn{color:var(--warn)}.t-cool{color:var(--cool)}.t-neutral{color:var(--ink2)}
.chip.t-up{border-color:var(--up-bd);background:var(--up-bg)}.chip.t-dn{border-color:var(--dn-bd);background:var(--dn-bg)}
.chip.t-warn{border-color:var(--warn-bd);background:var(--warn-bg)}.dcard{display:block;padding:18px 20px;margin:0 0 22px;text-decoration:none;color:inherit;transition:border-color .15s}
.dcard:hover{border-color:var(--lime)}.dcard:hover .dc-go{filter:brightness(1.1)}
.lpa{padding:16px 18px;margin:0 0 22px}
.lpa-h{display:flex;justify-content:space-between;align-items:flex-start;gap:10px;flex-wrap:wrap;margin-bottom:10px}.lpa-h h3{margin:4px 0 0;font-size:17px}
.lpa-list{display:grid;gap:8px}
.lpa-i[hidden]{display:none}.lpa-i{padding:10px 12px;border:1px solid var(--border-subtle);border-radius:10px;background:var(--bg-surface)}

.lpa-n{display:flex;align-items:center;gap:8px;flex-wrap:wrap;font-size:15px}.lpa-n .pname a{font-weight:700;color:var(--text-primary)}
.lpa-lv{margin-left:auto;font-size:11.5px;padding:2px 9px}.lv-warn .lpa-lv{color:var(--status-warn);border-color:var(--status-warn-border);background:var(--status-warn-bg)}
.lv-info .lpa-lv{color:var(--status-info);border-color:var(--status-info-border);background:var(--status-info-bg)}.lv-neutral .lpa-lv{color:var(--text-muted)}
.lpa-m,.lpa-t{font-size:13px;color:var(--text-secondary);margin-top:5px;line-height:1.55}.lpa-t b{color:var(--text-primary)}.lpa-t b.t-up{color:var(--up)}.lpa-t b.t-dn{color:var(--dn)}
h3 .sub{font-weight:400;font-size:12.5px;color:var(--muted);margin-left:6px}
.lp-tcs{margin:18px 0 20px}.lp-tc{text-decoration:none;border:1px solid var(--border-subtle)}.lp-tc.on{border-color:var(--lime-ink)}.lp-tc:hover{border-color:var(--border-strong)}.lp-tc.on:hover{border-color:var(--lime-ink)}
.lp-tc .v{font-size:26px}.lp-tc .v small{font-size:14px;font-weight:500;color:var(--text-secondary)}.lp-tc .s{font-size:12.5px;color:var(--text-secondary)}.lp-tc .s .t-up{color:var(--up)}.lp-tc .s .t-dn{color:var(--dn)}
.lp-tc .v .t-warn{color:var(--status-warn)}.cd-tidy{display:flex;align-items:center;gap:8px}.lfc{padding:14px 18px}
/* 12-04：页签看得出能点 / 起量筛选 / 核心读数 / AI 摘要 */
.lp-tc{cursor:pointer}.lp-tc .k{display:flex;justify-content:space-between;align-items:center;gap:8px}.lp-go{font-size:12px;color:var(--text-secondary);border:1px solid var(--border-default);border-radius:999px;padding:2px 10px;white-space:nowrap}
.lp-tc:not(.on):hover .lp-go{color:var(--text-primary);border-color:var(--text-secondary)}.lp-tc.on{box-shadow:inset 0 -3px 0 var(--lime-ink)}.lp-tc.on .lp-go{border-color:transparent;color:var(--lime-ink);font-weight:600;padding-right:0}
.tabs-bar{display:flex;gap:6px;flex-wrap:wrap}.lpa-f{margin:0 0 10px}.lpa-f .pill b{font-family:var(--mono);margin-left:3px}
.lpc-h .lpa-lv{margin-left:0}
.core-main{background:var(--bg-surface-elevated);border:1px solid var(--border-strong)}.core-strip .t-up{color:var(--up)}.core-strip .t-dn{color:var(--dn)}
.ai-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:8px 0}.ai-c{padding:14px 16px;border:1px solid var(--border-subtle);border-radius:10px;background:var(--bg-surface)}
.ai-t{font-size:12px;font-weight:600;letter-spacing:.04em;color:var(--text-muted);margin-bottom:6px}.ai-b{font-size:14px;line-height:1.7;color:var(--text-primary)}.ai-b ul{margin:0;padding-left:18px}.ai-b li{margin:2px 0}
.ai-sp,.ai-rk,.ai-uk{grid-column:1/-1}.ai-rk{border-color:var(--border-strong)}.ai-uk .ai-b{color:var(--text-secondary)}
.ai-src{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;margin:8px 0 4px;font-size:13px}.ai-src a{color:var(--text-secondary);text-decoration:none}.ai-src a:hover{color:var(--text-primary);text-decoration:underline}.ai-src .ai-t{margin:0}
@media(max-width:760px){.ai-grid{grid-template-columns:1fr}.lp-go{padding:2px 8px}}
.lpc{padding:12px 14px 10px}.lpc-h{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.lpc-h .pname{font-size:16px}.lpc-h .pname a{font-weight:700;color:var(--text-primary)}.lpc-h .pname img{width:20px;height:20px;border-radius:5px}
.lpc-tier{font-size:11.5px;color:var(--text-muted);border:1px solid var(--border-subtle);border-radius:999px;padding:1px 8px}
.lpc-g{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:10px;margin-top:10px}.lpc-b{padding:10px 12px;border-radius:10px;background:var(--bg-surface-sunken,var(--bg-surface));border:1px solid var(--border-subtle);min-width:0;display:flex;flex-direction:column}
.lpc-k{font-size:11.5px;color:var(--text-muted)}.lpc-k b{color:var(--text-primary)}.lpc-k a{margin-left:4px}.lpc-v{font-family:var(--mono);font-size:24px;font-weight:700;color:var(--text-primary);line-height:1.25;margin-top:2px}.lpc-v small{font-family:var(--sans,inherit);font-size:12px;font-weight:400;color:var(--text-muted)}
.lpc-s{font-size:12.5px;color:var(--text-secondary);min-height:18px}.lpc-s b{color:var(--text-primary)}.lpc-s b.t-up{color:var(--up)}.lpc-s b.t-dn{color:var(--dn)}.lpm{display:block;width:100%;height:56px;margin-top:6px}
.lpc-none{border-style:dashed;background:transparent}.lpc-nv{font-size:18px;color:var(--status-info)}.lpc-q{font-size:12px;margin-top:auto;padding-top:6px}
.lpc-f{font-size:12px;color:var(--text-muted);margin-top:8px;line-height:1.6}
@media(max-width:640px){.lpc-g{grid-template-columns:1fr}}

.lpa-chip-info{color:var(--status-info);border-color:var(--status-info-border);background:var(--status-info-bg)}
.lpa-cnt{display:inline-block;min-width:18px;padding:0 6px;border-radius:9px;background:var(--status-warn);color:var(--text-inverse);font-size:11px;font-weight:700;text-align:center;line-height:18px;vertical-align:1px}
.lpa-more{margin-top:12px}.lpa-tr{font-size:12px;color:var(--text-muted)}.lpa-nt{font-size:11px;padding:1px 8px;color:var(--status-info);border-color:var(--status-info-border);background:var(--status-info-bg)}
.lpa-mx .lpa-lv{margin:0}.lpa-mx .lv-warn{color:var(--status-warn);border-color:var(--status-warn-border);background:var(--status-warn-bg)}.lpa-mx .lv-info{color:var(--status-info);border-color:var(--status-info-border);background:var(--status-info-bg)}.lpa-mx .lv-neutral{color:var(--text-muted)}
.lpa-more summary{cursor:pointer;color:var(--text-secondary);font-size:13px}.lpa-more h4{margin:14px 0 6px}
.tokc{white-space:nowrap}.tokc small{color:var(--text-muted);margin-left:4px}.lpa-chip{margin-left:6px;font-size:10.5px;padding:1px 7px;color:var(--status-warn);border-color:var(--status-warn-border);background:var(--status-warn-bg)}
.dc-h{display:flex;justify-content:space-between;align-items:flex-start;gap:14px}.dc-h h3{margin:6px 0 0;font-size:15px;font-weight:600;line-height:1.5}
.dc-go{flex:none;white-space:nowrap}
.dc-g{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:14px 0 12px}
.dc-t{padding:10px 14px;border:1px solid var(--line);border-radius:12px}.dc-t small{display:block;color:var(--muted);font-size:12px}
.dc-t b{display:block;font:700 24px var(--mono);margin:2px 0}.dc-t span{color:var(--muted);font-size:12px}
.dc-t.hot{border-color:var(--warn-bd);background:var(--warn-bg)}.dc-t.hot b{color:var(--warn)}
.pbtns{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 16px}.pbtns .btn{text-decoration:none;min-height:34px}
.pbtns .btn:not(.pri){border-color:var(--line2);color:var(--ink2);background:transparent}
.ph-logo{width:34px;height:34px;border-radius:9px;vertical-align:-6px;margin-right:10px;object-fit:cover}
.pp{padding:16px 18px;display:flex;flex-direction:column;gap:10px}.pp-one{margin:0;font-size:14.5px;line-height:1.6}
.pp-grid{display:grid;grid-template-columns:max-content 1fr;gap:8px 18px;font-size:13.5px;margin-top:4px}
.pp-k{color:var(--muted);white-space:nowrap}.pm{padding:14px 18px;display:grid;grid-template-columns:max-content 1fr;gap:10px 18px;font-size:13.5px}.pm-k{color:var(--muted);white-space:nowrap}.pm-v{line-height:1.55;min-width:0;overflow-wrap:anywhere}@media (max-width:560px){.pm{grid-template-columns:1fr;gap:2px}.pm-v{margin-bottom:10px}}.pp-v{min-width:0;overflow-wrap:anywhere}.pp-v ul{margin:0}
@media (max-width:560px){.pp-grid{grid-template-columns:1fr;gap:2px}.pp-v{margin-bottom:8px}}
.lpbar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:0 0 14px}
.lps{flex:1 1 260px;min-width:0;padding:9px 12px;border-radius:10px;border:1px solid var(--line2);background:var(--card);color:var(--ink);font:inherit;font-size:14px}
.lpfs{display:flex;flex-wrap:wrap;gap:6px}.lpf{font:inherit;font-size:12.5px;padding:5px 11px;border-radius:999px;border:1px solid var(--line2);background:transparent;color:var(--muted);cursor:pointer}
.lpf.on{color:var(--ink);border-color:var(--lime)}
.lpg{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px;margin:0 0 18px}
.lpc{padding:14px 16px;display:flex;flex-direction:column;gap:8px;min-width:0}
.lpc-h{display:flex;gap:12px;align-items:center}.lpc-t{min-width:0}
.lpc-logo{width:40px;height:40px;border-radius:10px;flex:none;object-fit:cover;background:var(--line)}
.lpc-av{display:inline-flex;align-items:center;justify-content:center;font-weight:700;font-size:18px;color:#fff;background:hsl(var(--h,200) 45% 38%)}
.lpc-name{font-weight:700;font-size:15.5px;display:flex;flex-wrap:wrap;gap:6px;align-items:center;overflow-wrap:anywhere}
.lpc-sub{font-size:12px;color:var(--muted);margin-top:2px}
.lpc-tags{display:flex;flex-wrap:wrap;gap:5px}.lpc-tag{font-size:11.5px;padding:2px 8px;border-radius:6px;border:1px solid var(--line2);color:var(--ink)}
.lpc-tag.ai{border-color:var(--up-bd);background:var(--up-bg)}
.lpc-n{margin:0;font-size:13.5px;line-height:1.55}.lpc-none{color:var(--muted)}
.lpc-more{font-size:12.5px;border-top:1px solid var(--line2);padding-top:6px}.lpc-more summary{cursor:pointer;color:var(--ink2)}.lpc-more b{display:block;margin:8px 0 2px;color:var(--ink2);font-weight:600}.lpc-more ul{margin:0;padding-left:18px}.lpc-more p{margin:0;line-height:1.55}
.lpc-src{margin:-4px 0 0;font-size:11.5px;color:var(--muted)}
.lpc-m{font-size:12.5px;color:var(--muted)}.lpc-m b{color:var(--ink);font-weight:600}
.lpc-l{display:flex;flex-wrap:wrap;gap:10px;font-size:12.5px;margin-top:auto}
.dc-ai{margin:0 0 12px;padding:9px 12px;border:1px solid var(--up-bd);background:var(--up-bg);border-radius:10px;font-size:13.5px}.dc-ai .chip{margin-right:6px}
.dc-p{margin-top:10px}.dc-p small{color:var(--muted);font-size:12px}.dc-p ul{list-style:none;margin:6px 0 0;padding:0;display:flex;flex-wrap:wrap;gap:8px 18px}
.dc-p li{font-size:13px}.dc-p li small{margin-left:4px}
@media(max-width:760px){.dc-g{grid-template-columns:repeat(2,minmax(0,1fr))}.dc-h{flex-direction:column}}
.chip.carry{margin-left:6px;font-size:10.5px;padding:1px 7px;cursor:help}.carrynote{color:var(--warn);font-size:12px}.chip.t-cool{border-color:var(--cool-bd);background:var(--cool-bg)}
.grade{font-family:var(--mono);font-size:9.5px;border-radius:4px;padding:0 5px;border:1px solid var(--line2);color:var(--muted);white-space:nowrap;font-weight:400}
.grade.g-v{color:var(--up);border-color:var(--up-bd)}.grade.g-d{color:var(--cool);border-color:var(--cool-bd)}.g-o,.grade.g-o{color:var(--warn);border-color:var(--warn-bd)}

.hero{padding:16px 18px 12px;position:relative;overflow:hidden;text-decoration:none;display:block}
.hero .k{font-size:11.5px;color:var(--muted);display:flex;justify-content:space-between;gap:8px}
.hero .k span{font-family:var(--mono);font-size:10px;letter-spacing:.6px}
.hero .v{font:600 25px/1.2 var(--mono);letter-spacing:-.5px;margin:8px 0 4px}
.hero .s{font-size:12px;color:var(--ink2)}
.hero svg.spk{margin-top:10px;width:100%;height:34px}
a.hero:hover{border-color:var(--line2)}

.sig{padding:16px 18px;text-decoration:none;display:block;border-top:2px solid var(--line2)}
.sig:hover{background:var(--card2);color:inherit}
.sig .n{font-family:var(--mono);font-size:10px;letter-spacing:1.4px;color:var(--muted)}
.sig .q{font-size:12px;color:var(--muted);margin-top:2px}
.sig .v{font-size:15px;font-weight:600;margin:10px 0 8px;line-height:1.4}
.sig ul{list-style:none;margin:0;padding:0;font-size:12px;color:var(--ink2)}
.sig li{display:flex;justify-content:space-between;gap:8px;padding:3px 0;border-top:1px dashed var(--line)}
.sig li b{font-family:var(--mono);font-weight:500;color:var(--ink);text-align:right}
.sig.t-up{border-top-color:var(--up)}.sig.t-dn{border-top-color:var(--dn)}.sig.t-warn{border-top-color:var(--warn)}.sig.t-cool{border-top-color:var(--cool)}

/* ---- 异动预警看台 ---- */
.board{padding:0;overflow:hidden}
.board-hd{display:flex;align-items:center;gap:10px;padding:12px 16px;border-bottom:1px solid var(--line);flex-wrap:wrap}
.board-hd b{font-size:13.5px}
.board-hd .dot{width:8px;height:8px;border-radius:50%;background:var(--dn);box-shadow:0 0 10px var(--dn);animation:pulse 1.6s infinite}
.board-hd .sp{flex:1}
.ticker{overflow:hidden;white-space:nowrap;border-bottom:1px solid var(--line);background:var(--wash);
-webkit-mask-image:linear-gradient(90deg,transparent,#000 6%,#000 94%,transparent);mask-image:linear-gradient(90deg,transparent,#000 6%,#000 94%,transparent)}
.ticker-track{display:inline-flex;gap:38px;padding:9px 0;animation:tick 70s linear infinite;font-family:var(--mono);font-size:12px}
.ticker:hover .ticker-track{animation-play-state:paused}
.ticker-track span{color:var(--ink2)}.ticker-track span b{font-weight:500}
@keyframes tick{from{transform:translateX(0)}to{transform:translateX(-50%)}}
@media (prefers-reduced-motion:reduce){.ticker-track{animation:none}}
.alerts{list-style:none;margin:0;padding:6px 0}
.alerts li{display:flex;gap:12px;align-items:flex-start;padding:8px 16px;font-size:13px;border-bottom:1px solid var(--line)}
.alerts li:last-child{border-bottom:none}
.alerts .lv{font-family:var(--mono);font-size:10px;padding:1px 6px;border-radius:4px;flex:none;margin-top:2px}
.alerts .lv.h{color:var(--dn);background:var(--dn-bg);border:1px solid var(--dn-bd)}
.alerts .lv.m{color:var(--warn);background:var(--warn-bg);border:1px solid var(--warn-bd)}
.alerts .d{font-family:var(--mono);font-size:11px;color:var(--muted);flex:none;margin-top:1px}
.quiet{padding:14px 16px;color:var(--muted);font-size:13px}

.btn{display:inline-flex;align-items:center;gap:7px;font:600 12px/1 var(--sans);padding:8px 12px;border-radius:8px;
border:1px solid var(--lime-bd);color:var(--lime-ink);background:var(--lime-bg);cursor:pointer;text-decoration:none;white-space:nowrap}
.btn:hover{filter:brightness(1.1);color:var(--lime-ink)}
.btn.ghost{border-color:var(--line2);color:var(--ink2);background:transparent}
.btn.ghost:hover{color:var(--ink);border-color:var(--ink2)}
.toast{position:fixed;left:50%;bottom:28px;transform:translateX(-50%) translateY(20px);opacity:0;z-index:99;
background:var(--toast);border:1px solid var(--line2);color:var(--ink);padding:10px 16px;border-radius:10px;font-size:13px;transition:.25s;pointer-events:none}
.toast.on{opacity:1;transform:translateX(-50%)}

/* ---- 指标卡（宏观仪表盘） ---- */
.layer{margin-top:34px;scroll-margin-top:20px}
.layer-hd{display:flex;flex-wrap:wrap;align-items:center;gap:10px 14px;margin-bottom:12px}
.layer-hd .no{font-family:var(--mono);font-size:11px;color:var(--lime-ink);border:1px solid var(--lime-bd);border-radius:6px;padding:2px 7px}
.layer-hd h2{margin:0}
.layer-hd .why{font-size:12.5px;color:var(--muted);width:100%}
.grp{font-family:var(--mono);font-size:10.5px;letter-spacing:1.2px;color:var(--muted);margin:18px 0 8px;display:flex;align-items:center;gap:10px}
.grp:after{content:"";flex:1;height:1px;background:var(--line)}
a.ind{text-decoration:none;color:inherit;transition:border-color .15s,background .15s}
a.ind:hover{border-color:var(--lime-bd);background:var(--card2);color:inherit}
.ind{padding:14px 16px;display:flex;flex-direction:column;gap:6px;min-height:168px}
.ind .top{display:flex;justify-content:space-between;align-items:flex-start;gap:6px 8px;flex-wrap:wrap}
.ind .top .chip{flex:none}
.ind .nm{font-size:13px;font-weight:600;display:flex;flex-wrap:wrap;gap:4px 6px;align-items:center;min-width:0;flex:1 1 150px}
.ind .v{font:600 22px/1.2 var(--mono);letter-spacing:-.4px}
.ind .b{font-size:12px;color:var(--ink2)}
.ind .ft{margin-top:auto;display:flex;justify-content:space-between;gap:8px;font-size:10.5px;color:var(--muted);font-family:var(--mono)}
.ind .ft .stale{color:var(--warn)}
.ind .ft .go{color:var(--lime-ink)}
.ind svg.spk{width:100%;height:32px}
.ind.obs{opacity:.75}
.pend{padding:12px 14px;border:1px dashed var(--line2);border-radius:12px;font-size:12px;color:var(--muted)}
.pend b{display:block;color:var(--ink2);font-size:12.5px;margin-bottom:3px;font-weight:600}
.src{display:flex;flex-wrap:wrap;gap:6px;margin-top:12px}

/* ---- FAQ ---- */
.l2card{position:relative;padding:18px 20px 16px;margin-bottom:14px}
.l2card .eb{display:flex;gap:8px;align-items:center;flex-wrap:wrap;font-size:11.5px;color:var(--muted);letter-spacing:.04em;text-transform:uppercase}
.l2card h3.st{margin:8px 0 4px;font-size:22px;line-height:1.3;color:var(--l2c,var(--ink))}
.l2card h3.st span{font-size:15px;color:var(--ink2);font-weight:500}
.l2card .desc{color:var(--ink2);font-size:13.5px;margin:0 0 10px}
.l2nums{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:12.5px;color:var(--muted);margin:6px 0 4px}
.l2nums b{font-family:var(--mono);color:var(--ink);font-weight:600;margin-left:4px}
.l2sum{font-size:13px;line-height:1.75;color:var(--ink2);margin-top:10px;padding-top:10px;border-top:1px dashed var(--line2)}
.l2sum div:first-child{color:var(--ink);font-weight:600}
.l2next{margin-top:10px;padding:10px 12px;border-radius:10px;background:var(--wash);border:1px solid var(--line);font-size:13px;color:var(--ink2);line-height:1.7}
.l2next b{color:var(--ink)}
.chip.l2chg{background:var(--warn-bg);border-color:var(--warn-bd);color:var(--warn)}
.chip.l2stale{background:var(--wash);border-color:var(--line2);color:var(--muted)}
.l2val .v{font-family:var(--mono);font-size:20px;color:var(--ink)}
.l2val .k{font-size:12px;color:var(--muted)}.l2val .s{font-size:11.5px;color:var(--muted);margin-top:2px}
.l2val>div{padding:12px 14px}
@media(max-width:640px){.grid.g3.l2val{grid-template-columns:repeat(2,minmax(0,1fr))}.l2val .v{font-size:17px}}
.l2sig{padding:12px 14px}
.l2sig h4{margin:0 0 8px;font-size:13px;display:flex;justify-content:space-between;gap:8px}
.l2sig h4 span{font-weight:400;color:var(--muted);font-family:var(--mono)}
.l2sig ul{list-style:none;margin:0;padding:0;display:grid;gap:9px}
.l2sig li{display:grid;grid-template-columns:14px 1fr;gap:8px;font-size:13px;line-height:1.5}
.l2sig .dot{width:10px;height:10px;border-radius:50%;margin-top:5px;border:1.5px solid var(--muted)}
.l2sig li.on .dot{background:var(--l2d,var(--up));border-color:var(--l2d,var(--up))}
.l2sig li:not(.on) .nm{color:var(--ink2)}
.l2sig .meta{display:flex;flex-wrap:wrap;gap:4px 6px;margin-top:3px;align-items:center}
.l2sig .ev{font-size:10.5px;padding:1px 6px;border-radius:6px;border:1px solid var(--line2);color:var(--ink2)}
.l2sig .ref{font-size:10.5px;color:var(--muted);font-family:var(--mono)}
.l2sig .td{font-size:10.5px;padding:1px 6px;border-radius:6px;background:var(--warn-bg);color:var(--warn);border:1px solid var(--warn-bd)}
.l2sig .nt{font-size:12px;color:var(--muted);margin-top:2px}
.ladder{padding:8px 0}
.ladder .rw{display:grid;grid-template-columns:1fr auto 64px;gap:10px;padding:7px 16px;font-size:13px;align-items:center}
.ladder .rw+.rw{border-top:1px solid var(--line)}
.ladder .rw .val{font-family:var(--mono);color:var(--ink)}
.ladder .rw .pc{font-family:var(--mono);text-align:right}
.ladder .up .pc{color:var(--dn)}.ladder .dn .pc{color:var(--up)}
.ladder .now{background:var(--lime-bg);border-top:1px solid var(--lime-bd)!important;border-bottom:1px solid var(--lime-bd)}
.ladder .now b{color:var(--lime-ink)}
.l2leg{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:12px;color:var(--ink2);margin:4px 0 8px}
.l2leg i{display:inline-block;width:12px;height:10px;border-radius:3px;margin-right:5px;vertical-align:-1px;opacity:.55}
.l2disc{font-size:12px;color:var(--muted);line-height:1.7;margin:10px 2px 0}
.faqs{display:grid;gap:8px}
.faq summary{cursor:pointer;padding:12px 16px;font-weight:600;font-size:13.5px;list-style:none;display:flex;justify-content:space-between;gap:10px}
.faq summary::-webkit-details-marker{display:none}
.faq summary:after{content:"+";color:var(--muted);font-family:var(--mono)}
.faq[open] summary:after{content:"−"}
.faq p{margin:0;padding:0 16px 14px;color:var(--ink2);font-size:13.5px;line-height:1.75}


/* ---- 综合研判（四层合成） ---- */
.verdict.comp .txt{font-size:20px;line-height:1.55;margin:10px 0 16px}
.verdict.comp .chips{margin-bottom:6px}
.verdict.comp .segd{margin-top:18px;padding-top:16px;border-top:1px solid var(--line)}
.verdict.comp .segs{gap:0}
.verdict.comp .segs li{padding:12px 0;border-top:1px dashed var(--line);line-height:1.75}
.verdict.comp .segs li:first-child{border-top:none;padding-top:2px}
.verdict.comp .segd>.tnote{margin-top:12px}
.verdict.comp .stamp{margin-top:14px}
.rtools{display:flex;justify-content:flex-end;align-items:center;gap:14px;margin:0 0 10px}
.btn-dl{display:inline-flex;align-items:center;gap:6px;font:600 12.5px/1 var(--sans);padding:8px 13px;border-radius:8px;border:1px solid var(--lime-bd);color:var(--lime-ink);background:var(--lime-bg);text-decoration:none;min-height:34px}
.btn-dl:before{content:"↓";font-weight:700}
.btn-dl:hover{filter:brightness(1.1);color:var(--lime-ink)}
.segd{margin-top:10px}.segd>summary{cursor:pointer;font-size:12px;color:var(--muted);padding:4px 0;list-style:none}
.segd>summary::-webkit-details-marker{display:none}.segd>summary:before{content:"▸ ";}.segd[open]>summary:before{content:"▾ "}
@media(min-width:641px){.segd>summary{display:none}}
.segs{list-style:none;margin:6px 0 0;padding:0;display:grid;gap:8px}
.segs li{display:grid;grid-template-columns:44px 1fr;gap:10px;align-items:start;font-size:13.5px;line-height:1.65;color:var(--ink2)}
.segs li b{color:var(--ink);margin-right:6px}
.segs .num{font-family:var(--mono);color:var(--ink);font-size:12.5px}
a.chip,a.lb{text-decoration:none}
.lb{display:inline-flex;align-items:center;gap:5px;font:600 11px/1 var(--mono);padding:5px 7px;border-radius:7px;border:1px solid var(--line2);text-decoration:none;justify-content:center;min-height:26px}
.lb i{width:7px;height:7px;border-radius:50%;background:currentColor}
.lb.t-up{border-color:var(--up-bd);background:var(--up-bg)}.lb.t-dn{border-color:var(--dn-bd);background:var(--dn-bg)}.lb.t-warn{border-color:var(--warn-bd);background:var(--warn-bg)}
.chg{display:inline-block;font:600 10px/1 var(--sans);padding:3px 5px;border-radius:5px;background:var(--warn-bg);color:var(--warn);border:1px solid var(--warn-bd);margin-left:6px;vertical-align:1px;cursor:help}
.chip.rel{font-size:11px}
.stamp.tl{text-align:left;margin-top:10px}
.grade.g-x{color:var(--dn);border-color:var(--dn-bd)}
.grade.lv{color:var(--ink2);background:var(--wash)}
/* ---- 四层 Tab ---- */
.tabwrap{position:sticky;top:0;z-index:15;background:var(--bg);margin:22px -4px 0;padding:10px 4px 10px}
@media(max-width:960px){.tabwrap{top:49px}}
.tabs{display:flex;gap:8px;overflow-x:auto;scrollbar-width:none;padding:6px;border:1px solid var(--line2);border-radius:14px;background:var(--card2)}
.tabs::-webkit-scrollbar{display:none}
.tab{flex:1 0 auto;min-width:160px;display:flex;flex-direction:column;gap:5px;padding:12px 14px;border:1px solid transparent;border-radius:10px;
text-decoration:none;color:var(--ink2);background:transparent;position:relative;min-height:58px;transition:background .15s,border-color .15s}
.tab:hover{color:var(--ink);background:var(--hover);border-color:var(--line2)}
.tab.on{background:var(--card);color:var(--ink);border-color:var(--lime-bd);box-shadow:inset 0 3px 0 var(--lime),0 6px 18px rgba(0,0,0,.18)}
.tab .tn{font:700 15px/1.3 var(--sans);display:flex;align-items:center;gap:7px;white-space:nowrap}
.tab .tn em{font-style:normal;font-weight:500;color:var(--muted);font-size:13px}
.tab .ts{font-size:12.5px;white-space:nowrap}
.tab .dot{width:8px;height:8px;border-radius:50%;background:currentColor;flex:none}
.tab .chg{position:absolute;top:6px;right:8px;margin:0}
@media(max-width:640px){.tab{min-width:124px;padding:10px 11px;min-height:54px}.tab .tn{font-size:14px}.tab .tn em{display:none}}
.tabp:focus{outline:none}
html.js .tabp{display:none}html.js .tabp.on{display:block}
.tabp{margin-top:18px}
.tabp .ptitle{margin-top:6px}
.legend-d{margin:10px 0 0;font-size:12.5px}
.legend-d summary{cursor:pointer;color:var(--ink2);display:inline-flex;align-items:center;gap:6px;padding:5px 11px;border:1px solid var(--line2);border-radius:999px;list-style:none;min-height:30px}
.legend-d summary::-webkit-details-marker{display:none}
.legend-d summary:before{content:"";width:6px;height:6px;border-right:1.6px solid currentColor;border-bottom:1.6px solid currentColor;transform:rotate(-45deg);transition:transform .15s;margin-right:2px}
.legend-d[open] summary:before{transform:rotate(45deg) translate(-1px,-1px)}
.legend-d summary:hover{color:var(--ink);border-color:var(--ink2)}
.legendbox{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin-top:8px;padding:12px 14px;border:1px dashed var(--line2);border-radius:10px;background:var(--wash)}
.legendbox ul{list-style:none;margin:6px 0 0;padding:0;display:grid;gap:6px}
.legendbox li{display:flex;gap:8px;align-items:baseline;color:var(--ink2);font-size:12px}
.legendbox li>span{flex:none}
@media(max-width:900px){.legendbox{grid-template-columns:1fr}}
/* ---- 本层结论区 ---- */
.lhead{padding:14px 18px;margin:4px 0 14px}

.lh1{display:flex;flex-wrap:wrap;gap:4px 12px;align-items:baseline;margin-bottom:8px}
.lh1 .big{font-size:18px;font-weight:700}
.lh1 .mean{color:var(--ink2);font-size:13.5px;line-height:1.65}
.lrow{display:grid;grid-template-columns:86px 1fr;gap:10px;padding:7px 0;border-top:1px dashed var(--line);font-size:13px;color:var(--ink2);align-items:baseline}
.lrow>b{font-weight:600;color:var(--muted);font-size:12px}
.lrow a.chip{text-decoration:none;white-space:normal}
@media(max-width:640px){.lrow{grid-template-columns:1fr;gap:4px}}
.anch{position:sticky;top:76px;z-index:14;display:flex;gap:6px;overflow-x:auto;padding:8px 0;margin:-6px 0 10px;background:var(--bg);scrollbar-width:none}
.anch::-webkit-scrollbar{display:none}
@media(max-width:960px){.anch{top:125px}}
.anch a{flex:none;font-size:12px;padding:5px 10px;border-radius:999px;border:1px solid var(--line2);text-decoration:none;color:var(--ink2);min-height:30px;display:inline-flex;align-items:center}
.anch a.on{background:var(--lime);border-color:var(--lime);color:var(--on-lime)}
.grp,h3[id],[id^="grp-"],#scen,#rotm,#l1-faq,#l2-signals,#l2-levels{scroll-margin-top:140px}
.card.flash,.ind.flash{animation:flash 1.2s ease}
@keyframes flash{0%,60%{box-shadow:0 0 0 2px var(--lime)}100%{box-shadow:none}}
details.fold,details.raw{margin:10px 0 14px}
details.fold>summary,details.raw>summary{cursor:pointer;padding:10px 14px;font-size:13px;font-weight:600;color:var(--ink2)}
details.raw>summary{padding:6px 0;font-weight:500;font-size:12px}
details.fold .l1line,details.raw .l1line{margin:0 14px 12px}
.inval{margin:6px 0 4px;font-size:13px;color:var(--ink2)}
.exetf-line{font-size:13.5px;line-height:1.7;color:var(--ink2);margin:4px 0 8px;padding:8px 12px;border-radius:8px;background:var(--wash);border:1px solid var(--line)}

/* ---- 说明收进 ⓘ（hover / 点按显示），页面只留结论 ---- */
.info{display:inline-flex;align-items:center;justify-content:center;width:18px;height:18px;border-radius:50%;border:1px solid var(--line2);background:transparent;color:var(--muted);
font:italic 700 11px/1 Georgia,serif;cursor:help;position:relative;vertical-align:middle;margin-left:8px;padding:0;-webkit-appearance:none;appearance:none}
.info:hover,.info:focus{color:var(--ink);border-color:var(--ink2);outline:none}
.info:hover::after,.info:focus::after{content:attr(data-tip);position:absolute;z-index:40;left:50%;top:calc(100% + 8px);transform:translateX(-50%);width:max-content;max-width:min(420px,80vw);
padding:10px 12px;border-radius:10px;background:var(--toast);border:1px solid var(--line2);color:var(--ink2);font:400 12.5px/1.65 var(--sans);text-align:left;white-space:normal;box-shadow:0 8px 24px rgba(0,0,0,.25)}
h1 .info{width:20px;height:20px;font-size:12px;margin-left:10px}
h1 .info:hover::after,h1 .info:focus::after{left:0;transform:none;font-weight:400}
.uc-jt .info:hover::after,.uc-jt .info:focus::after{display:none}
.uc-ipop{max-width:420px;padding:10px 12px;border-radius:10px;color:var(--ink2);white-space:pre-line}
.uc-bar .uc-info{margin-left:auto}
.uc-bar .uc-info:hover::after,.uc-bar .uc-info:focus::after{left:auto;right:0;transform:none}
.srcd{margin:-2px 0 12px}.srcd>summary{list-style:none;cursor:pointer;display:inline-block}.srcd>summary::-webkit-details-marker{display:none}.srcd .src{margin-top:8px}

/* ---- 四层面板视觉层级：核心突出、辅助弱化 ---- */
.card.ind.core{background:var(--bg-surface-elevated);border-color:var(--border-strong)}
.card.ind.core .v{font-size:24px}
.card.ind.aux{padding:12px 14px;background:transparent;border-style:dashed}
.card.ind.aux .v{font-size:16px;color:var(--ink2)}
.card.ind.aux .nm{font-size:12.5px;font-weight:500;color:var(--ink2)}
.card.ind.aux svg{display:none}.card.ind.aux .b{font-size:11.5px;color:var(--muted)}
.card.ind.aux .ft{margin-top:4px}
.auxgrid{margin-top:10px}
.auxfold>summary{cursor:pointer;font-size:12.5px;color:var(--muted);padding:6px 0;list-style:none}
.auxfold>summary::-webkit-details-marker{display:none}.auxfold>summary:before{content:"▸ "}.auxfold[open]>summary:before{content:"▾ "}
.auxg{font-size:12px;color:var(--muted);margin:14px 0 2px;letter-spacing:.04em}
/* ---- 发射台活动温度 ---- */
.cyctag{font:500 12px var(--sans);padding:4px 10px;border-radius:999px;border:1px solid var(--line2);text-decoration:none;color:var(--ink2);margin-left:8px;white-space:nowrap}
.cyctag b{color:var(--ink);font-family:var(--mono)}
.cycentry{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;padding:14px 18px;margin:18px 0;text-decoration:none;color:var(--ink2)}
.cycentry b{color:var(--ink)}.cycentry span{font-family:var(--mono);font-size:13px}.cycentry em{margin-left:auto;font-style:normal;color:var(--lime-ink)}
.mwcard{padding:16px 18px}.mwcard h4{margin:14px 0 6px;font-size:13px;color:var(--ink2)}
.chainleg.mw span em{font-style:normal;font-size:11px;margin-left:4px;color:var(--muted)}
/* ---- 事件日历 ---- */
.calnext{margin:-4px 0 12px;font-size:13px}.calnext a{color:var(--ink2);text-decoration:none;border-bottom:1px dashed var(--line2)}
.caltabs{position:static;margin-top:10px}
.caltabs .tab.w3t.on{border-color:var(--cool-bd);box-shadow:inset 0 3px 0 var(--cool)}
.calp{display:none;margin-top:16px}.calp.on{display:block}
.calp.w3p{border:1px dashed var(--cool-bd)}
.calintro{max-width:none}
.calbig{padding:18px 20px;margin:12px 0}
.calbig .eb{font-size:11.5px;color:var(--muted);letter-spacing:.06em;text-transform:uppercase}
.calbig .row1{display:flex;gap:10px;align-items:center;flex-wrap:wrap}.calbig h3{margin:6px 0;font-size:22px}
.calbig .cd{font:700 22px var(--mono);color:var(--warn);margin:4px 0}
.calbig .tz{font-size:12.5px;color:var(--muted)}.calbig .tz b{color:var(--ink);font-family:var(--mono);font-weight:600}
.calbig .imp,.calbig .use{font-size:14px;line-height:1.75;color:var(--ink2);margin:10px 0 0}.calbig b{color:var(--ink)}
table.calimp tr.faint td{opacity:.55}
.cmp{display:flex;align-items:center;gap:8px;margin:3px 0;min-width:180px}.cmp span{height:8px;border-radius:99px;display:block}
.cmp .a{background:var(--warn)}.cmp .n{background:var(--line2)}.cmp em{font-style:normal;font-size:11.5px;color:var(--muted);white-space:nowrap}
.grade.dashed{border-style:dashed}
.callist{display:grid;gap:6px}
.calrow{border:1px solid var(--line);border-radius:10px;background:var(--card)}
.calrow summary{display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:10px 14px;cursor:pointer;list-style:none;font-size:13px}
.calrow summary::-webkit-details-marker{display:none}
.calrow .d,.calrow .t{font-family:var(--mono);color:var(--muted);font-size:12px}.calrow .lv{font-size:12px;color:var(--ink2)}.calrow em{margin-left:auto;font-style:normal;font-size:12px;color:var(--muted)}
.calrow.faint{opacity:.6}.calrow .body{padding:0 14px 12px;font-size:13px;color:var(--ink2);line-height:1.75}.calrow .body p{margin:6px 0}
.calhome ul{list-style:none;margin:0;padding:6px 4px;display:grid;gap:2px}
.calhome li a{display:flex;gap:10px;align-items:center;padding:8px 10px;border-radius:8px;text-decoration:none;color:var(--ink2);font-size:13px}
.calhome li a:hover{background:var(--hover)}.calhome .d{font-family:var(--mono);font-size:12px;color:var(--muted);min-width:96px}.calhome b{color:var(--ink);font-weight:600}
.w3f{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:10px 0 14px}
.w3s{background:var(--card);border:1px solid var(--line2);color:var(--ink);border-radius:8px;padding:7px 10px;font-size:13px;min-width:200px}
.w3imp{font-size:12.5px;color:var(--ink2)}
.w3wrap h4{margin:16px 0 6px;font-size:12px;color:var(--muted);letter-spacing:.06em}
.w3l{list-style:none;margin:0;padding:0;display:grid;gap:4px}
.w3l li{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;padding:8px 12px;border:1px solid var(--line);border-radius:8px;background:var(--card);font-size:13px}
.w3l li.imp3 b{font-weight:800}.w3l li b{font-weight:500;color:var(--ink)}.w3l li a{text-decoration:none}
.w3l .d{font-family:var(--mono);font-size:12px;color:var(--muted);min-width:96px}.w3l .cat{font-size:11px;padding:2px 7px;border-radius:6px;border:1px solid var(--cool-bd);color:var(--cool)}
.w3l .coin{font:600 11px var(--mono);padding:2px 6px;border-radius:5px;background:var(--cool-bg);color:var(--ink)}.w3l .city{font-size:12px;color:var(--muted)}.w3l small{margin-left:auto;font-size:11px;color:var(--muted)}
/* ---- L4 情绪衍生品 ---- */

.l4nums{display:flex;flex-wrap:wrap;gap:6px 22px;font-size:12.5px;color:var(--muted);margin-top:8px}
.l4nums b{color:var(--ink);font-size:15px;margin-left:6px}
.l4para{font-size:14px;line-height:1.75;color:var(--ink2);margin:8px 0 4px}
.l4sig.on{border-color:var(--up-bd)}.l4sig.on .lamp i{background:var(--up);box-shadow:0 0 0 4px var(--up-bg),0 0 18px var(--up)}.l4sig.on .lamp b{color:var(--up)}
.l4sig.stale{opacity:.7}.l4sig.stale .lamp i{background:var(--line2)}
.lamp .dd{font-size:12.5px;color:var(--muted);margin-left:4px}
.zbar{position:relative;width:100%;height:10px;border-radius:99px;background:var(--wash);border:1px solid var(--line);margin:10px 0 2px}
.zbar .neg{position:absolute;left:0;top:0;bottom:0;background:var(--up-bg);border-radius:99px 0 0 99px}
.zbar .z{position:absolute;top:-5px;bottom:-5px;width:2px;background:var(--ink2)}
.zbar .pt{position:absolute;top:50%;width:12px;height:12px;margin:-6px 0 0 -6px;border-radius:50%;background:var(--ink);box-shadow:0 0 0 3px var(--card)}
.zlab{position:relative;width:100%;height:16px;font:11px var(--mono);color:var(--muted)}.zlab span{position:absolute}.zlab span:first-child{left:0}.zlab span:last-child{right:0}.zlab span:nth-child(2){transform:translateX(-50%)}
.l4t .v{font-size:20px}
.pbar4{position:relative;width:100%;height:8px;border-radius:99px;margin:10px 0 4px;background:linear-gradient(90deg,var(--cool-bg) 0 30%,var(--wash) 30% 70%,var(--warn-bg) 70% 100%);border:1px solid var(--line)}
.pbar4 i{position:absolute;top:-3px;bottom:-3px;width:1px;background:var(--line2)}
.pbar4 b{position:absolute;top:50%;width:10px;height:10px;margin:-5px 0 0 -5px;border-radius:50%;background:var(--ink);box-shadow:0 0 0 2px var(--card)}
.l4why{font-size:11.5px;color:var(--muted);line-height:1.6;margin:8px 0 0;border-top:1px dashed var(--line);padding-top:8px}
.l4watch ul{list-style:none;padding:0;margin:8px 0 0;display:grid;gap:6px}
.l4watch li{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 10px;font-size:12.5px;color:var(--ink2);padding:8px 0;border-top:1px dashed var(--line)}
.l4watch li b{color:var(--ink2);font-weight:600}.l4watch li.on b{color:var(--ink)}
.l4watch li em{grid-column:1/-1;font-style:normal;font-size:11px;color:var(--muted)}.l4watch li .s{grid-column:1/-1;font-size:12px;color:var(--muted)}
.obsfold{opacity:.9}
/* ---- L3 筹码层 ---- */
.l3pos{padding:16px 20px 12px;margin-bottom:14px}
.l3pos .eb{display:flex;gap:8px;align-items:center;flex-wrap:wrap;font-size:11.5px;color:var(--muted);letter-spacing:.04em;text-transform:uppercase}
.l3pos h3.st{margin:8px 0 6px;font-size:20px;line-height:1.35}
.pbar{position:relative;height:96px;margin:6px 8px 4px;border-bottom:2px solid var(--line2)}
.pb-zone{position:absolute;bottom:0;height:100%;background:var(--warn-bg);border-left:1px dashed var(--warn-bd);border-right:1px dashed var(--warn-bd)}
.pb-m{position:absolute;bottom:0;height:100%;width:0}
.pb-m>i{position:absolute;left:-1px;bottom:0;width:2px;height:46%;background:var(--ink2)}
.pb-m.up>i{height:100%}
.pb-m>span{position:absolute;bottom:4px;left:6px;white-space:nowrap;font:600 11.5px/1.3 var(--mono);color:var(--ink2);display:flex;flex-direction:column}
.pb-m.up>span{bottom:auto;top:2px}
.pb-m>span b{font:600 11px/1.3 var(--sans);color:var(--muted)}
.pb-m.px>i{background:var(--ink);height:100%;width:3px}.pb-m.px>span{color:var(--ink);top:auto;bottom:50%}
.pb-m.p1s>i{background:var(--warn)}.pb-m.p1s>span{color:var(--warn)}
.pb-m.sth>i{background:var(--s3)}.pb-m.sth>span{color:var(--s3)}
.pb-m.s13>i{background:var(--line2)}.pb-m.s13>span{left:auto;right:6px;align-items:flex-end;opacity:.8}
.l3mains{margin-bottom:12px}
.l3main{padding:16px 18px}
.l3main .top{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}
.l3main .nm{font-weight:700;font-size:14px}
.l3main .v{font:700 26px/1.3 var(--mono);margin:8px 0 2px}
.l3main .v .sub{font:500 13px var(--sans);color:var(--muted);margin-left:6px}
.l3main .b{font-size:13px;color:var(--ink2);display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.l3main .sub2{font-size:12px;color:var(--muted);margin:12px 0 4px}
table.l3t td,table.l3t th{font-size:12px;padding:6px 8px}
table.l3t .d{font-family:var(--mono);font-size:11px;color:var(--muted);margin-left:4px}
.l3warn .lamp{display:flex;align-items:center;gap:10px;margin:10px 0 6px}
.l3warn .lamp i{width:18px;height:18px;border-radius:50%;background:var(--line2);box-shadow:inset 0 0 0 2px var(--card)}
.l3warn.on .lamp i{background:var(--warn);box-shadow:0 0 0 4px var(--warn-bg),0 0 18px var(--warn)}
.l3warn .lamp b{font-size:20px}.l3warn.on .lamp b{color:var(--warn)}
.l3warn .big{font-size:15px;font-weight:600;line-height:1.6;margin:4px 0 12px}.l3warn .big.quiet0{font-weight:500;color:var(--ink2);font-size:13.5px}
.meter{margin:8px 0}
.meter .ml{display:flex;gap:8px;align-items:baseline;font-size:12.5px;color:var(--ink2)}
.meter .ml b{font-family:var(--mono);color:var(--ink)}.meter .ml em{font-style:normal;color:var(--muted);font-size:11.5px;margin-left:auto}
.meter .mb{position:relative;height:8px;border-radius:99px;background:var(--wash);border:1px solid var(--line);margin-top:4px}
.meter .mb span{position:absolute;left:0;top:0;bottom:0;border-radius:99px;background:var(--ink2);opacity:.5}
.meter .mb span.ok{background:var(--warn);opacity:1}
.meter .mb i{position:absolute;top:-4px;bottom:-4px;width:2px;background:var(--ink)}
.l3map{width:100%;height:220px;display:block;margin-top:6px}
.l3map rect.dn0{fill:var(--cool)}.l3map rect.md0{fill:var(--cool);opacity:.45}.l3map rect.sp0{fill:var(--cool);opacity:.16}
.l3map .pxl{stroke:var(--ink);stroke-width:2}.l3map .ax{font:11px var(--mono);fill:var(--muted)}
.l2leg i.dn0{background:var(--cool)}.l2leg i.md0{background:var(--cool);opacity:.45}.l2leg i.sp0{background:var(--cool);opacity:.16}.l2leg i.pxi{background:var(--ink);width:3px;height:12px;border-radius:0}
.l3d{margin:4px 0 14px}
.l3ban{list-style:none;padding:0;margin:8px 0 0;display:grid;gap:8px}
.l3ban li{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1.6fr) 44px;gap:10px;font-size:12.5px;color:var(--ink2);padding:8px 0;border-top:1px dashed var(--line)}
.l3ban li b{color:var(--ink);font-weight:600}.l3ban li em{font-style:normal;font-family:var(--mono);color:var(--muted);font-size:11px}
@media(max-width:640px){.l3ban li{grid-template-columns:1fr}.pbar{height:110px}.l3main .v{font-size:22px}.pb-m.s13>span{display:none}}
.inval b{font-family:var(--mono);color:var(--dn)}
.l2nums{padding:10px 14px;margin:0 0 6px}
/* ---- L2 信号 ---- */
.l2sig>summary{display:flex;justify-content:space-between;gap:8px;cursor:pointer;font-size:13px;margin:0 0 8px;list-style:none}
.l2sig>summary::-webkit-details-marker{display:none}
.l2sig>summary span{color:var(--muted);font-family:var(--mono)}
.l2sig .nm a{text-decoration:none;border-bottom:1px dashed var(--line2)}
.l2sig .rd{display:block;font-family:var(--mono);font-size:11.5px;color:var(--ink2);margin-top:1px}
.l2sig .st{font-size:10.5px;padding:1px 6px;border-radius:6px;border:1px dashed var(--line2);color:var(--muted)}
.l2sig .st.on{border-style:solid;color:var(--ink2)}
/* ---- 价格刻度尺 ---- */
.ruler{padding:12px 14px;position:relative}
.mcard{padding:16px 20px;font-size:13.5px;color:var(--ink2);line-height:1.75}.mcard h4{margin:16px 0 8px;font-size:13px;color:var(--ink)}.mcard ul,.mcard ol{padding-left:20px;margin:6px 0}
.anch.static{position:static;flex-wrap:wrap;margin:0 0 6px}
.ruler .rtg{position:absolute;opacity:0;pointer-events:none}
.ruler label.pill{position:absolute;right:14px;top:12px;z-index:2}
.ruler .b,.ruler .r13{display:none}
.ruler .rtg:checked~label .a{display:none}.ruler .rtg:checked~label .b{display:inline}
.ruler .rtg:checked~.r6{display:none}.ruler .rtg:checked~.r13{display:block}
.ruler-svg{display:block;width:100%;max-width:700px;height:auto;min-height:360px;margin:0 auto}
.ruler-svg .rax{stroke:var(--line2);stroke-width:2}
.ruler-svg .rsafe{fill:var(--up);opacity:.14}.ruler-svg .rres{fill:var(--dn);opacity:.12}
.ruler-svg .rbt{font-size:11px;font-family:var(--sans)}.ruler-svg .rbt.up{fill:var(--up)}.ruler-svg .rbt.dn{fill:var(--dn)}
.ruler-svg .rtk{stroke-width:2}.ruler-svg .rtk.up{stroke:var(--up)}.ruler-svg .rtk.dn{stroke:var(--dn)}
.ruler-svg .rlb{font-size:11.5px;fill:var(--ink2);font-family:var(--sans)}
.ruler-svg .rnow{stroke:var(--lime-ink);stroke-width:2.5}
.ruler-svg .rld{fill:none;stroke-width:1;opacity:.55}.ruler-svg .rld.up{stroke:var(--up)}.ruler-svg .rld.dn{stroke:var(--dn)}
.ruler-svg .rnl{font-size:12.5px;font-weight:700;fill:var(--lime-ink);font-family:var(--mono)}
/* ---- 空状态（G5） ---- */
.es{display:flex;gap:12px;align-items:flex-start;padding:14px 16px;border:1px dashed var(--line2);border-radius:12px;background:var(--wash);color:var(--ink2);font-size:13px}
.es .ic{font-size:18px;line-height:1.2;color:var(--muted);flex:none;width:auto;height:auto}
.es b{color:var(--ink);font-size:13.5px}.es p{margin:3px 0 0}.es p.c{color:var(--muted);font-size:12.5px}
.es-recording{border-color:var(--warn-bd)}.es-retired{border-color:var(--dn-bd)}
.rb{height:6px;border-radius:3px;background:var(--card2);overflow:hidden;margin-top:8px;max-width:320px}
.rb i{display:block;height:100%;background:var(--warn)}
.recbar{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;margin-top:10px;font-size:12px;color:var(--ink2)}
.recbar .rb{flex:0 0 140px;margin:0}
.ind .rc{align-self:flex-start;font-size:10.5px}
.pendc{border-style:dashed;background:transparent;color:var(--muted);min-height:120px}
.pendc .nm{color:var(--ink2)}
.interp{padding:14px 18px;margin:0 0 6px}
.interp b{font-size:12.5px;color:var(--lime-ink)}.interp p{margin:6px 0 0;color:var(--ink2);line-height:1.75}
.chartcard{padding:14px 18px}
.pgfoot{display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center;justify-content:space-between;margin-top:22px}
.pgfoot .tnote{margin:0}
.btn.fb{min-height:36px}
/* ---- 今日变化 ---- */
.changes{padding:4px 0}
.changes .cg+.cg{border-top:1px solid var(--line)}
.changes .cgh{font:600 11px/1 var(--mono);letter-spacing:1px;color:var(--muted);padding:12px 16px 2px}
.changes .alerts a{text-decoration:none;border-bottom:1px dashed var(--line2)}
h2 .sp{flex:1}
.chip.frz{font-size:10.5px;color:var(--muted)}
/* ---- 日志列表 ---- */
.mgrp{margin-bottom:10px}
.mgrp>summary{cursor:pointer;padding:12px 16px;font-weight:600;font-size:14px}
.mgrp>summary .sub{font-weight:400;font-size:12px;color:var(--muted);margin-left:8px}
.list li.same>span>a{color:var(--muted);font-weight:500}
.samel{font-style:normal;font-size:11px;color:var(--muted);margin-left:6px}
.list .d small{display:block;font-size:10px;color:var(--muted)}
.chip.hl{box-shadow:0 0 0 1.5px currentColor;font-weight:600}
.list li.rsep{background:var(--warn-bg);font-size:12.5px;color:var(--warn)}
.list li.rsep a{font-weight:500;color:inherit}
@media(max-width:640px){.ticker{display:none}.list li{flex-wrap:wrap}.list .x{margin-left:0}}
/* ---- 术语 / 标签提示（G7） ---- */
.term{text-decoration:underline dotted;text-underline-offset:3px;cursor:help}
[data-tag]{cursor:help}
.uc-pop{position:absolute;z-index:60;max-width:300px;background:var(--toast);border:1px solid var(--line2);border-radius:8px;padding:8px 10px;font-size:12.5px;line-height:1.6;color:var(--ink);box-shadow:0 8px 28px rgba(0,0,0,.3)}
.uc-pop b{display:block;font-size:12px;color:var(--lime-ink);margin-bottom:2px}


/* ---- 弹窗（G1、G2） ---- */
html.ucg-on{overflow:hidden}
.ucg{position:fixed;inset:0;z-index:90;background:var(--scrim);display:flex;align-items:center;justify-content:center;padding:16px}
.ucg-box{position:relative;background:var(--card);border:1px solid var(--line2);border-radius:16px;max-width:560px;width:100%;max-height:85vh;overflow:auto;padding:22px 24px;
box-shadow:0 20px 60px rgba(0,0,0,.45);animation:ucgIn .2s ease}
@keyframes ucgIn{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){.ucg-box{animation:none}}
.ucg-box h2{margin:0 0 10px;font-size:19px}.ucg-box h3{margin:0 0 4px;font-size:15px}
.ucg-box p,.ucg-box li{font-size:13.5px;line-height:1.75;color:var(--ink2)}.ucg-box ul{padding-left:20px;margin:6px 0 10px}
.ucg-box .muted{color:var(--muted);font-size:12.5px}
.ucg-x{position:absolute;right:10px;top:8px;width:40px;height:40px;border:none;background:transparent;color:var(--muted);font-size:24px;cursor:pointer;border-radius:8px}
.ucg-x:hover{color:var(--ink);background:var(--hover)}
.ucg-ft{display:flex;flex-wrap:wrap;gap:10px 14px;align-items:center;margin-top:16px;padding-top:14px;border-top:1px solid var(--line)}
.ucg-ft .btn{min-height:44px;padding:10px 18px;font-size:13.5px}.ucg-ft small{color:var(--muted);font-size:11.5px}
.ucg-v+.ucg-v{margin-top:14px;padding-top:12px;border-top:1px dashed var(--line2)}
@media (max-width:640px){.ucg{align-items:flex-end;padding:0}.ucg-box{border-radius:16px 16px 0 0;max-height:85vh;padding:20px 18px 24px;max-width:none}}
ul.cl{list-style:none;padding:0;margin:8px 0 0;display:grid;gap:8px}
ul.cl li{display:flex;gap:10px;align-items:baseline}
.cltag{flex:none;font:600 10.5px/1 var(--sans);padding:4px 7px;border-radius:5px;border:1px solid var(--line2)}
.cl-new{color:var(--up);border-color:var(--up-bd)}.cl-improve{color:var(--cool);border-color:var(--cool-bd)}.cl-fix{color:var(--warn);border-color:var(--warn-bd)}.cl-data{color:var(--dn);border-color:var(--dn-bd)}
.clv{padding:16px 20px;margin-bottom:12px}.clh{display:flex;justify-content:space-between;gap:10px;align-items:baseline}.clh b{font-family:var(--mono);font-size:15px}
.clv h3{margin:6px 0 4px}
.navbtn{display:flex;align-items:center;gap:10px;padding:8px 10px;border-radius:8px;border:none;background:transparent;color:var(--ink2);font:13.5px var(--sans);cursor:pointer;text-align:left;width:100%}
.navbtn:hover{background:var(--hover);color:var(--ink)}
.snav .ver{font-family:var(--mono);font-size:10px;color:var(--muted);margin-left:auto}
.rdot{width:7px;height:7px;border-radius:50%;background:var(--dn);box-shadow:0 0 6px var(--dn);flex:none}
.ntag{font-size:9.5px;font-family:var(--mono);color:var(--muted);border:1px solid var(--line2);border-radius:4px;padding:0 4px;margin-left:auto}
.sfb{margin-left:10px}
.foot .disc{width:100%}
/* ---- 情境格 ---- */
.scen{display:grid;grid-template-columns:150px repeat(4,minmax(0,1fr));gap:1px;background:var(--line);border:1px solid var(--line);border-radius:12px;overflow:hidden;font-size:12.5px}
.scen>div{background:var(--card);padding:10px 12px}
.scen .h{font-size:11px;color:var(--muted);font-family:var(--mono)}
.scen .r{color:var(--ink2);font-size:12px}
.scen .c b{display:block;font:600 16px/1.3 var(--mono)}
.scen .c span{font-size:11px;color:var(--muted)}
.scen .c.on{outline:2px solid var(--status-info);outline-offset:-2px;background:var(--status-info-bg)}   /* 当前所在格：信息色，品牌青柠只给导航 / 按钮（UI 规范 §1） */
.scen .c.worst:after{content:attr(data-w);display:block;font-size:10.5px;color:var(--warn);margin-top:2px}
@media(max-width:760px){.scen{grid-template-columns:110px repeat(4,minmax(86px,1fr));overflow-x:auto}}
.scen-wrap{overflow-x:auto}

/* ---- 表格 ---- */
.tw{overflow-x:auto;border:1px solid var(--line);border-radius:12px;background:var(--card)}
table{border-collapse:collapse;width:100%;font-size:13px}
th{font-size:10.5px;letter-spacing:.6px;text-transform:uppercase;color:var(--muted);font-weight:600;text-align:right;
padding:10px 12px;border-bottom:1px solid var(--line);white-space:nowrap;background:var(--wash)}
td{padding:9px 12px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap;font-family:var(--mono);font-variant-numeric:tabular-nums}
th.l,td.l{text-align:left}
td.l{font-family:var(--sans)}
td.wrap{white-space:normal;font-family:var(--sans)}
tr:last-child td{border-bottom:none}
tbody tr:hover td{background:var(--hover)}
tr.cur td{background:var(--lime-bg)}
td.rk{color:var(--muted);width:1%;font-size:11.5px}
th.hl{color:var(--lime-ink)} td.hl{color:var(--ink);background:var(--lime-bg)}
.pname{display:flex;align-items:center;gap:9px;font-weight:600}
.pname img{width:18px;height:18px;border-radius:50%;background:var(--card2);flex:none}
.pname a{text-decoration:none}
.pname .deep{font-family:var(--mono);font-size:9px;color:var(--lime-ink);border:1px solid var(--lime-bd);border-radius:3px;padding:0 4px;font-weight:500}
.badge{display:inline-block;font-family:var(--mono);font-size:10px;padding:1px 7px;border-radius:999px;border:1px solid currentColor;margin-left:4px;opacity:.9;font-weight:400}
.b-solana{color:var(--c-solana)}.b-robinhood{color:var(--c-robinhood)}.b-bsc{color:var(--c-bsc)}.b-base{color:var(--c-base)}.b-arc{color:var(--c-arc)}
.b-monad{color:var(--c-monad)}.b-ethereum{color:var(--c-ethereum)}.b-other{color:var(--muted)}
.d.up{color:var(--up)}.d.dn{color:var(--dn)}.d{color:var(--ink2)}
svg.spk{display:block;width:92px;height:26px;margin-left:auto}
.tw.scroll{max-height:720px;overflow:auto}.tw.scroll thead th{position:sticky;top:0;z-index:2;background:var(--thead)}
.tnote{font-size:12px;color:var(--muted);margin:10px 2px 0;line-height:1.7}
.share{display:flex;align-items:center;gap:8px;min-width:120px}
.share .bar{flex:1;height:8px;background:var(--wash);border-radius:4px;overflow:hidden;min-width:70px}
.share .bar i{display:block;height:100%;border-radius:0 4px 4px 0}
.share b{font-weight:500;min-width:44px;text-align:right}
.zbar{display:inline-block;height:8px;border-radius:0 4px 4px 0;vertical-align:middle;margin-right:8px;opacity:.8}

/* ---- 过滤器 ---- */
.fbar{display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center;padding:12px 14px;margin:0 0 12px}
.fg{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.fg .fl{font-family:var(--mono);font-size:10px;letter-spacing:1.2px;color:var(--muted);text-transform:uppercase;margin-right:2px}
@media(max-width:640px){.pill{min-height:40px;padding:8px 12px}.snav a,.navbtn{min-height:44px}}
.pill{font:500 12px/1 var(--sans);padding:6px 10px;border-radius:7px;border:1px solid var(--line2);color:var(--ink2);background:transparent;cursor:pointer}
.pill:hover{color:var(--ink);border-color:var(--ink2)}
.pill.on{color:var(--on-lime);background:var(--lime);border-color:var(--lime)}
.pill small{font-family:var(--mono);font-size:10px;opacity:.75;margin-left:4px}
.fcount{margin-left:auto;font-family:var(--mono);font-size:11px;color:var(--muted)}
.chainbar{display:flex;height:8px;border-radius:5px;overflow:hidden;margin:12px 0 6px;background:var(--card2);gap:2px}
.chainbar i{display:block;height:100%}
.chainleg{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:11.5px;color:var(--ink2)}
.chainleg span{display:inline-flex;align-items:center;gap:6px}.chainleg i{width:8px;height:8px;border-radius:2px}
.chainleg b{font-family:var(--mono);font-weight:500;color:var(--ink)}

/* ---- 静态小图 / 交互图 ---- */
.plot{overflow-x:auto}
.tsvg{display:block;width:100%;min-width:520px;height:auto}
.tsvg .gl{stroke:var(--grid);stroke-width:1}
.tsvg .ax{fill:var(--muted);font-size:10.5px;font-family:var(--mono)}
.legend{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:12px;color:var(--ink2);margin:4px 0 8px}
.legend span{display:inline-flex;align-items:center;gap:6px}.legend i{width:10px;height:3px;border-radius:2px}
.legend i.box{width:10px;height:10px;border-radius:2px}
.legend b{font-family:var(--mono);color:var(--ink);font-weight:500}
.uc-chart{position:relative}
.uc-bar{display:flex;flex-wrap:wrap;align-items:center;gap:6px 14px;margin:0 0 8px}
.uc-bar .fg{gap:4px}
.uc-plot{position:relative;width:100%;touch-action:pan-y;user-select:none;-webkit-user-select:none}
.uc-plot svg{display:block;width:100%;overflow:visible}
.uc-plot .gl{stroke:var(--grid);stroke-width:1}
.uc-plot .ax{fill:var(--muted);font-size:10.5px;font-family:var(--mono)}
.uc-plot .thr{stroke-width:1;stroke-dasharray:4 4;opacity:.85}
.uc-plot .thl{font-size:10px;font-family:var(--sans)}
.uc-plot .zero{stroke:var(--line2);stroke-width:1}
.uc-plot .xh{stroke:var(--ink2);stroke-width:1;opacity:.6}
.uc-tip{position:absolute;pointer-events:none;z-index:5;background:var(--card);border:1px solid var(--line2);border-radius:8px;
padding:8px 10px;font-size:12px;min-width:150px;box-shadow:0 6px 24px rgba(0,0,0,.25);display:none}
.uc-tip .td{font-family:var(--mono);font-size:10.5px;color:var(--muted);margin-bottom:4px}
.uc-tip .tr{display:flex;align-items:center;gap:8px;line-height:1.55}
.uc-tip .tr i{width:10px;height:2px;border-radius:1px;flex:none}
.uc-tip .tr b{font-family:var(--mono);font-weight:600;color:var(--ink);margin-left:auto;padding-left:10px}
.uc-tip .tr span{color:var(--ink2)}
.uc-empty{padding:30px 10px;text-align:center;color:var(--muted);font-size:12.5px;border:1px dashed var(--line2);border-radius:10px}
.uc-note{font-size:11.5px;color:var(--muted);margin-top:6px}
.uc-plot .mk{stroke:var(--ink2);stroke-width:1;stroke-dasharray:3 4;opacity:.55}
.uc-plot .mk.live{stroke:var(--status-info);stroke-dasharray:none;opacity:.9;stroke-width:1.5}
.uc-plot .mkl{fill:var(--muted);font-size:10px;font-family:var(--sans)}
.uc-plot .shl{fill:var(--muted);font-size:10px;font-family:var(--sans)}
.uc-plot .stl{font-size:10.5px;font-family:var(--sans);font-weight:600;opacity:.95}
.uc-plot .sgl{font-size:10.5px;font-family:var(--sans);font-weight:600;paint-order:stroke;stroke:var(--card);stroke-width:3px;stroke-linejoin:round}
.uc-plot .sgl .sgp{font-family:var(--mono);font-size:10px;font-weight:500}
.uc-plot .zsel{fill:var(--lime);opacity:.12}
.uc-zoom .pill{min-width:30px}
.uc-plot .lnf{fill:var(--ink);font-size:11px;font-family:var(--sans);font-weight:600}
.uc-plot .lnl{fill:var(--muted);font-size:10px;font-family:var(--sans);paint-order:stroke;stroke:var(--card);stroke-width:3px;stroke-linejoin:round}
.uc-plot .lastv{font-size:10.5px;font-family:var(--mono);font-weight:600}
.uc-plot .clipm{fill:var(--warn);opacity:.8}
.uc-hint{font-size:11px;color:var(--muted);margin-left:auto}
.legend{margin:8px 0 0}
.legend .lg{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--line2);background:transparent;color:var(--ink2);border-radius:999px;padding:3px 9px;font:12px var(--sans);cursor:pointer}
.legend .lg.off{opacity:.45}.legend .lg.off i{background:var(--muted)!important}
.stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:1px;background:var(--line);border:1px solid var(--line);border-radius:12px;overflow:hidden}
.stats>div{background:var(--card);padding:12px 14px}
.stats .k{font-size:11px;color:var(--muted)}.stats .v{font:600 17px/1.3 var(--mono);margin-top:4px}.stats .s{font-size:11px;color:var(--muted)}
@media(max-width:760px){.stats{grid-template-columns:repeat(2,minmax(0,1fr))}}
.gauge{position:relative;height:26px;margin:14px 0 4px}
.gauge .trk{position:absolute;left:0;right:0;top:10px;height:6px;border-radius:3px;background:var(--card2)}
.gauge .iqr{position:absolute;top:10px;height:6px;background:var(--cool-bg);border:1px solid var(--cool-bd);border-radius:3px}
.gauge .p90{position:absolute;top:8px;height:10px;border-left:1px solid var(--line2);border-right:1px solid var(--line2)}
.gauge .now{position:absolute;top:2px;width:3px;height:22px;background:var(--ink);border-radius:2px;transform:translateX(-1px)}
.gauge-lbl{display:flex;justify-content:space-between;font-family:var(--mono);font-size:10.5px;color:var(--muted)}

/* ---- 列表 / 日志 ---- */
.list{list-style:none;margin:0;padding:0}
.list li{display:flex;gap:14px;align-items:baseline;padding:11px 16px;border-bottom:1px solid var(--line)}
.list li:last-child{border-bottom:none}
.list .d{font-family:var(--mono);font-size:11.5px;color:var(--muted);flex:none;min-width:92px}
.list a{text-decoration:none;font-weight:600}
.list .s{display:block;font-size:12.5px;color:var(--ink2);margin-top:3px;font-weight:400}
.list .x{margin-left:auto;flex:none}
.empty{padding:18px 20px;color:var(--ink2);font-size:13px;border:1px dashed var(--line2);border-radius:12px}
.pager{display:flex;justify-content:space-between;gap:10px;margin-top:26px;font-size:13px}
.pager a{text-decoration:none;color:var(--ink2)}
.cmt{border:1px solid var(--border-default);padding:14px 18px;background:var(--bg-surface);border-radius:10px;margin-top:12px}
.cmt p{margin:0 0 10px}.cmt p:last-child{margin:0}

/* ---- 分析报告 ---- */
.rcard{padding:18px 20px;text-decoration:none;display:flex;flex-direction:column;gap:8px}
a.rcard:hover{border-color:var(--lime-bd);color:inherit}
.rcard .d{font-family:var(--mono);font-size:11px;color:var(--muted)}
.rcard b{font-size:16px;line-height:1.4}
.rcard p{margin:0;font-size:13px;color:var(--ink2)}
.rsum{padding:18px 22px;margin:6px 0 22px}
.rsum h4{margin:0 0 8px;font-size:12px;letter-spacing:1px;color:var(--lime-ink);font-family:var(--mono);text-transform:uppercase}
.rsum ul{margin:8px 0 0;padding-left:20px}.rsum li{margin:4px 0}
.rbody{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:26px 30px;overflow-x:auto}
@media(max-width:640px){.rbody{padding:16px}}

/* ---- 板块轮动 ---- */
.cat{padding:13px 14px;display:flex;flex-direction:column;gap:4px}
.cat .nm{font-size:13px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cat .v{font:600 19px/1.2 var(--mono)}
.cat .s{font-size:11px;color:var(--muted);font-family:var(--mono)}
.cat .t3{font-size:10.5px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cat.t-up{box-shadow:inset 0 2px 0 var(--up)}.cat.t-dn{box-shadow:inset 0 2px 0 var(--dn)}

/* ---- 文章（手写 md） ---- */
.article{max-width:74ch;font-size:15px;line-height:1.8}
.article p{margin:0 0 14px}
.article blockquote{margin:0 0 14px;padding:10px 18px;color:var(--ink2);background:var(--wash);border-radius:8px}
.article code{background:var(--hover);padding:1px 5px;border-radius:4px;font-family:var(--mono);font-size:.88em}
.article ul{padding-left:22px}.article li{margin:0 0 7px}
.alpha-doc{max-width:960px}.alpha-doc .scroll{overflow-x:auto;margin:0 0 16px}
.alpha-doc table.rt{font-size:13px;min-width:560px}.alpha-doc table.rt th,.alpha-doc table.rt td{text-align:left;white-space:normal;vertical-align:top;font-family:var(--sans);line-height:1.6}
.alpha-doc h2{margin-top:30px}.alpha-doc h3{margin-top:22px}.alpha-doc h4,.alpha-doc h5{margin:18px 0 8px;font-size:15px}
.callout{border:1px solid var(--border-default);background:var(--bg-surface);padding:14px 18px;margin:20px 0;border-radius:10px}
.callout h4{margin:0 0 6px;font-size:13px;color:var(--lime-ink)}
.callout.blue{border-color:var(--cool);background:var(--cool-bg)}.callout.blue h4{color:var(--cool)}
.callout.red{border-color:var(--dn);background:var(--dn-bg)}.callout.red h4{color:var(--dn)}
.callout.green,.callout.gray{border-color:var(--up);background:var(--up-bg)}.callout.green h4,.callout.gray h4{color:var(--up)}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:1px;background:var(--line);border:1px solid var(--line);border-radius:10px;overflow:hidden;margin:20px 0}
.kpi{background:var(--card);padding:14px}.kpi .k{font-size:11px;color:var(--muted)}.kpi .v{font:600 22px/1.2 var(--mono)}.kpi .s{font-size:11.5px;color:var(--muted)}

/* ---- 分享长图舞台（屏幕外渲染，html2canvas 截图；长图固定深色） ---- */
.sc{position:fixed;left:-12000px;top:0;width:1080px;padding:54px 56px 40px;background:#05070c;color:#e8ecf3;font-family:var(--sans);
--ink:#e8ecf3;--ink2:#a7afc0;--muted:#6b7488;--up:#12e5b8;--dn:#ff456e;--warn:#ffb020;--cool:#5b8cff;--line:rgba(255,255,255,.06);--line2:rgba(255,255,255,.11);
--up-bg:rgba(18,229,184,.08);--dn-bg:rgba(255,69,110,.09);--warn-bg:rgba(255,176,32,.09);--cool-bg:rgba(91,140,255,.10);--card:#0b0e17;--wash:rgba(255,255,255,.015);
background-image:radial-gradient(700px 400px at 0% 0%,rgba(18,229,184,.10),transparent 70%),radial-gradient(600px 400px at 100% 100%,rgba(163,230,53,.08),transparent 70%)}
.sc-hd{display:flex;align-items:center;gap:16px}
.sc-hd img{width:64px;height:64px;border-radius:50%;box-shadow:0 0 0 3px #a3e635}
.sc-hd b{display:block;font-size:26px}.sc-hd i{display:block;font-style:normal;font-family:var(--mono);font-size:16px;color:#8c94a6;margin-top:2px}
.sc-date{margin-left:auto;font-family:var(--mono);font-size:18px;color:#a7afc0;text-align:right}
.sc-title{font-size:40px;font-weight:700;margin:34px 0 8px;letter-spacing:-.5px}
.sc-sub{font-size:19px;color:#a7afc0;margin-bottom:24px;line-height:1.5}
.sc table{font-size:20px}.sc th{font-size:14px;padding:12px 14px}.sc td{padding:13px 14px}
.sc .sc-box{border:1px solid rgba(255,255,255,.08);border-radius:18px;background:#0b0e17;overflow:hidden;margin-bottom:22px}
.sc .sc-kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:22px}
.sc .sc-kpi{border:1px solid rgba(255,255,255,.08);border-radius:16px;background:#0b0e17;padding:18px}
.sc .sc-kpi .k{font-size:15px;color:#8c94a6}.sc .sc-kpi .v{font:600 30px/1.2 var(--mono);margin-top:8px}.sc .sc-kpi .s{font-size:15px;margin-top:4px}
.sc .sc-al{list-style:none;margin:0;padding:6px 0;font-size:19px}.sc .sc-al li{padding:11px 20px;border-bottom:1px solid rgba(255,255,255,.06)}
.sc .sc-al li:last-child{border:none}
.sc .chip{font-size:17px;padding:6px 14px}
.sc-ft{display:flex;gap:24px;align-items:center;margin-top:26px;padding-top:18px;border-top:1px solid rgba(255,255,255,.08);font-family:var(--mono);font-size:15px;color:#6b7488}
.sc-ft b{color:#a3e635;font-size:18px}

/* ==== UI 规范 v2.1 · 公共组件层（docs/UI规范.md §5；11-29） ==== */
.snav .nsubs{display:flex;flex-direction:column;gap:1px;margin:2px 0 6px 21px;padding-left:10px;border-left:1px solid var(--border-default)}
.snav .nsubl{font-family:var(--mono);font-size:9.5px;letter-spacing:1.2px;color:var(--text-muted);padding:4px 8px 2px;text-transform:uppercase}
.snav a.nsub{padding:5px 8px;font-size:12.5px;color:var(--text-muted);border-radius:6px}
.snav a.nsub:hover{color:var(--text-primary);background:var(--bg-surface-hover)}
.snav a.nsub.on{background:var(--brand-bg);color:var(--brand-text);font-weight:600}
.snav a.nsub.on:before{display:none}
.snav a.pon{color:var(--text-primary)}
.snav a.pon svg.ic{color:var(--brand-text)}
.snav a.on{background:var(--brand-bg);color:var(--brand-text);font-weight:600}
.card{border-radius:8px;border-color:var(--border-subtle);box-shadow:var(--shadow-inset-top)}
a.card{transition:background .12s,border-color .12s,box-shadow .12s}
a.card:hover{border-color:var(--border-default);background:var(--bg-surface-hover);box-shadow:var(--shadow-inset-top),var(--shadow-sm)}
.stats,.kpis{border-radius:8px}
.empty{border-radius:8px}
.tabs{border-radius:10px;border-color:var(--border-subtle);background:var(--bg-surface-sunken)}
.tab{border-radius:8px}
.tab.on{background:var(--bg-surface);border-color:var(--border-default);box-shadow:inset 0 -2px 0 var(--brand-accent),var(--shadow-xs)}
.pill{border-radius:6px;transition:background .12s,color .12s,border-color .12s}
.pill:hover{background:var(--bg-surface-hover)}
.pill.on:hover{background:var(--brand-hover);border-color:var(--brand-hover);color:var(--brand-on-accent)}
.btn,.btn-dl{border-radius:6px;transition:background .12s,border-color .12s,filter .12s}
.btn:active,.btn-dl:active,.pill:active{transform:translateY(1px)}
table thead th{background:var(--bg-surface-elevated);color:var(--text-secondary);border-bottom:1px solid var(--border-default)}
table tbody tr{transition:background .12s}
table tbody tr:hover{background:var(--bg-surface-hover)}
details.fold{border:1px solid var(--border-subtle);border-radius:8px;background:var(--bg-surface)}
details.fold[open]{border-color:var(--border-default)}
details.fold>summary{min-height:40px;display:flex;align-items:center;gap:8px;list-style:none;border-radius:8px;transition:background .12s}
details.fold>summary::-webkit-details-marker{display:none}
details.fold>summary:before{content:"▸";color:var(--text-muted);font-size:11px;transition:transform .18s}
details.fold[open]>summary:before{transform:rotate(90deg);color:var(--text-primary)}
details.fold>summary:hover{background:var(--bg-surface-hover);color:var(--text-primary)}
.term{text-decoration-color:var(--text-muted)}
a:focus-visible,button:focus-visible,summary:focus-visible,[tabindex]:focus-visible,input:focus-visible,select:focus-visible{outline:none;box-shadow:var(--focus-ring);border-radius:6px}
.grid>*{min-width:0}
.tw{border-radius:8px;border-color:var(--border-subtle)}
.grade.g-d,.grade.g-v{color:var(--text-primary);border:1px solid var(--border-strong);background:var(--bg-surface-elevated)}
.grade.g-o{color:var(--text-secondary);border:1px dashed var(--border-strong);background:transparent}
.grade.g-x{color:var(--text-muted);border:1px dotted var(--border-default);text-decoration:line-through}
.chip.t-alert{color:var(--status-alert);border-color:var(--status-alert-border);background:var(--status-alert-bg)}
@media(max-width:767px){.btn,.btn-dl,.pill,.tab,details.fold>summary,details.raw>summary,.crumbs a,.lang a,.thm{min-height:40px}
.thm{min-width:40px}.snav a.nsub{min-height:40px;display:flex;align-items:center}}
/* ---- 11-30 宏观页改版：图表开关 / 说明弹窗 / 分区标题 / 三卡一排 ---- */
.uc-tg{position:relative;display:inline-flex;align-items:center;gap:8px;padding:6px 12px 6px 52px!important;font-weight:600;color:var(--text-primary)}
.uc-tg:before{content:"";position:absolute;left:10px;top:50%;width:34px;height:18px;margin-top:-9px;border-radius:9px;background:var(--border-strong);transition:background .15s}
.uc-tg:after{content:"";position:absolute;left:12px;top:50%;width:14px;height:14px;margin-top:-7px;border-radius:50%;background:var(--text-primary);box-shadow:var(--shadow-xs);transition:transform .15s}
.uc-tg.is-on{border-color:var(--status-info-border);background:var(--status-info-bg)}.uc-tg.is-on:before{background:var(--status-info)}.uc-tg.is-on:after{transform:translateX(16px);background:#fff}
.uc-tg .st{font-weight:400;font-size:11.5px;color:var(--text-muted)}.uc-tg.is-on .st{color:var(--status-info)}
.uc-bar .uc-tg{margin-left:auto}.uc-bar .uc-tg~.uc-dlgb{margin-left:0}.uc-bar .uc-dlgb{margin-left:auto}
dialog.uc-dlg{width:min(720px,calc(100vw - 32px));max-height:min(80vh,760px);padding:0;border:1px solid var(--border-default);border-radius:12px;background:var(--bg-surface);color:var(--text-primary);box-shadow:var(--shadow-lg)}
dialog.uc-dlg::backdrop{background:var(--scrim)}
dialog.uc-dlg .dh{position:sticky;top:0;display:flex;justify-content:space-between;align-items:center;padding:12px 16px;background:var(--bg-surface);border-bottom:1px solid var(--border-subtle)}
dialog.uc-dlg .dh h3{margin:0;font-size:15px}
dialog.uc-dlg .dh button{min-width:40px;min-height:40px;border:0;background:transparent;color:var(--text-secondary);font-size:20px;cursor:pointer;border-radius:8px}
dialog.uc-dlg .dh button:hover{background:var(--bg-surface-hover)}
dialog.uc-dlg .db{padding:4px 16px 16px;font-size:13.5px;line-height:1.75;color:var(--text-secondary)}
dialog.uc-dlg .db h4{margin:14px 0 4px;font-size:13.5px;color:var(--text-primary)}
dialog.uc-dlg .db p{margin:0 0 6px}
dialog.uc-dlg .db ul{margin:0 0 4px;padding-left:18px}dialog.uc-dlg .db li{margin:2px 0}dialog.uc-dlg .db b{color:var(--text-primary)}
.mph{margin-bottom:14px}.mph h1{margin-top:0}
.msec{margin:0 0 22px}
.msh{display:flex;align-items:baseline;flex-wrap:wrap;gap:4px 12px;margin:0 0 10px}
.msh h2{margin:0;font-size:18px}
.msh .sub{font-size:12.5px;color:var(--text-muted)}
.msh .go{margin-left:auto;font-size:12.5px;color:var(--brand-text);text-decoration:none;min-height:32px;display:inline-flex;align-items:center}
.msh .go:hover{text-decoration:underline}
.linkbtn{border:0;background:none;padding:0;font:inherit;cursor:pointer}
.fmeta{display:flex;flex-wrap:wrap;align-items:center;gap:6px 16px;margin:10px 0 14px}.fmeta .calnext{margin:0}.fmeta .srcd{margin:0}
.cyc-now{display:block;font-size:13px;color:var(--text-secondary);margin:6px 0 0}
.cyc-now b{color:var(--text-primary)}
.fedcmp{margin-top:12px;padding-top:12px;border-top:1px solid var(--border-subtle)}
.fedcmp h4{margin:0 0 6px;font-size:13.5px}
.fedcmp .sum{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 8px}
.fedcmp .sum div{flex:1 1 150px;background:var(--bg-surface-sunken);border:1px solid var(--border-subtle);border-radius:8px;padding:8px 10px;font-size:12.5px;color:var(--text-secondary)}
.fedcmp .sum b{display:block;font-size:14px;color:var(--text-primary)}
.fedcmp table{font-size:12.5px}.fedcmp .up{color:var(--signal-up)}.fedcmp .dn{color:var(--signal-down)}
.fedcmp p{font-size:12.5px;color:var(--text-secondary);margin:8px 0 0}
.mentry{margin:-4px 0 14px;font-size:12.5px;color:var(--text-muted);line-height:1.9}
.mentry a{color:var(--text-secondary);text-decoration:underline;text-decoration-color:var(--border-strong);text-underline-offset:3px;margin-right:12px}
.mentry a:hover{color:var(--brand-text)}
.st3{display:grid;grid-template-columns:minmax(0,1fr);gap:10px;align-items:stretch}
.lg.legh.st3 #leg-card,.lg.legh.st3 #leg-card>.card{display:contents}
.st3 .mod{margin:0!important}.st3 .mod.m1{order:1}.st3 .co-cell{order:2;display:flex}.st3 .mod.m3{order:3}.st3 .card-foot,.st3 #leg-card>.card>div:not(.mod){order:4;grid-column:1/-1}
.st3 .co-cell .coil{flex:1}
@media (min-width:700px){.st3{grid-template-columns:repeat(2,minmax(0,1fr))}.st3 .co-cell{order:4;grid-column:1/-1}.st3 .card-foot{order:5}}
@media (min-width:1240px){.st3{grid-template-columns:repeat(3,minmax(0,1fr))}.st3 .co-cell{order:2;grid-column:auto}}
.l2basis{display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;margin:8px 0}.l2basis>b{font-size:12.5px;color:var(--text-secondary);margin-right:4px}.l2basis .sub{font-size:12.5px;color:var(--brand-text);text-decoration:none;margin-left:4px}
.fhero{position:relative;margin:0 0 14px;padding:18px 22px 16px;border:1px solid var(--border-strong);border-radius:10px;background:var(--bg-surface-elevated);box-shadow:var(--shadow-md),var(--shadow-inset-top);overflow:hidden}
.fhl{display:flex;align-items:center;flex-wrap:wrap;gap:6px 12px}
.fbadge{font-size:12px;font-weight:700;letter-spacing:.5px;padding:4px 10px;border-radius:999px;color:var(--status-info);background:var(--status-info-bg);border:1px solid var(--status-info-border)}
.fhs{font-size:12.5px;color:var(--text-muted)}
.fht{margin:12px 0 8px;font-size:24px;line-height:1.45;font-weight:750;color:var(--text-primary);letter-spacing:.2px}
@media (max-width:640px){.fht{font-size:19px}.fhero{padding:14px 16px 12px}}
.fhead{background:var(--bg-surface);border:1px solid var(--border-default);border-radius:8px;padding:16px 18px;margin:0 0 12px;box-shadow:var(--shadow-inset-top)}
.fhead .lbl{font-size:12px;color:var(--text-muted)}.fhead .txt{font-size:20px;font-weight:700;line-height:1.45;margin:4px 0 2px;color:var(--text-primary)}
.fhead .sub{font-size:12.5px;color:var(--text-secondary)}.fhead .stamp{margin-top:8px}
.fgrid{display:grid;grid-template-columns:minmax(0,1fr);gap:12px;margin:0 0 14px}@media (min-width:980px){.fgrid{grid-template-columns:repeat(2,minmax(0,1fr))}}
.fcard{display:flex;flex-direction:column;background:var(--bg-surface);border:1px solid var(--border-default);border-radius:8px;padding:14px 16px 10px;box-shadow:var(--shadow-inset-top);min-width:0}
.fhd{display:flex;align-items:center;gap:8px}.fhd h3{margin:0;font-size:15px}.fhd .chip{margin-left:auto}
.ftag{font:600 11px/1 var(--mono);padding:4px 6px;border-radius:5px;border:1px solid var(--border-strong);color:var(--text-primary)}
.fv{margin:10px 0 12px;font-size:13.5px;line-height:1.7;color:var(--text-secondary)}
.fks{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}@media (max-width:520px){.fks{grid-template-columns:1fr}}
.fk{background:var(--bg-surface-sunken);border:1px solid var(--border-subtle);border-radius:8px;padding:10px 12px 12px;min-width:0}
.fkt{font-size:12px;color:var(--text-secondary);margin:0 0 4px}.fkt b{font-weight:600}
.fkv{display:flex;align-items:baseline;flex-wrap:wrap;gap:2px 8px;margin:0 0 8px}.fkv>span{font-size:19px;font-weight:700;color:var(--text-primary)}.fkv small{font-size:11.5px;color:var(--text-muted)}
.fk2{display:grid;grid-template-columns:118px 1fr;align-items:center;gap:8px;margin:4px 0}.fk2>span{font-size:12.5px}.fk2 small{color:var(--text-muted);font-size:11px;margin-left:4px}.fk2 .mbar{margin:0}
.mbar{position:relative;height:6px;border-radius:3px;background:var(--border-default);margin:6px 0 12px}
.mbar i{position:absolute;left:0;top:0;bottom:0;border-radius:3px;opacity:.85}.mbar b{position:absolute;top:50%;width:12px;height:12px;margin:-6px 0 0 -6px;border-radius:50%;background:var(--bg-surface);border:2px solid var(--text-primary)}
.f-info i{background:var(--status-info)}.f-warn i{background:var(--status-warn)}.f-alert i{background:var(--status-alert)}.f-neutral i{background:var(--status-neutral)}
.mbar .tk{position:absolute;top:-3px;bottom:-3px;width:1px;background:var(--text-muted)}.mbar em{position:absolute;top:9px;transform:translateX(-50%);font:normal 10.5px/1 var(--sans);color:var(--text-muted);white-space:nowrap}
.fstep{display:grid;grid-template-columns:repeat(6,1fr);gap:3px}.fstep i{height:6px;border-radius:3px;background:var(--border-default)}.fstep i.on{background:var(--status-info)}
.ftemp{display:grid;grid-template-columns:repeat(5,1fr);gap:3px}.ftemp i{height:6px;border-radius:3px;opacity:.25}.ftemp i.on{opacity:1;box-shadow:0 0 0 2px var(--bg-surface),0 0 0 3px var(--text-muted)}
.fch{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 0}.fch span{font-size:11.5px;padding:3px 8px;border-radius:5px;border:1px solid var(--border-subtle);background:var(--bg-surface-elevated);color:var(--text-secondary)}
.fft{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:4px 12px;margin-top:auto;padding-top:10px;border-top:1px solid var(--border-subtle);font-size:12px;color:var(--text-muted)}
.fcard .fch{margin-bottom:12px}
.fft a{color:var(--brand-text);text-decoration:none;font-weight:600;min-height:36px;display:inline-flex;align-items:center}.fft a:hover{text-decoration:underline}
#framework .tab .ts,#framework .tab .chg{display:none}
/* 12-13 研报详情页：右下角悬浮「目录」+ 弹出目录（出网站.REPORT_TOC_JS 填条目）；z 在顶栏 20 之上、手机菜单遮罩 25 之下 */
.rtoc-fab{position:fixed;right:24px;bottom:28px;z-index:24;width:60px;height:60px;border-radius:50%;padding:0;cursor:pointer;
border:1px solid var(--brand-border);background:linear-gradient(var(--brand-bg),var(--brand-bg)),var(--bg-surface);color:var(--brand-text);
display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;font:700 12.5px/1 var(--sans);letter-spacing:.04em;
box-shadow:var(--shadow-md);transition:transform .15s,box-shadow .15s,opacity .2s}
.rtoc-fab svg{width:17px;height:17px;stroke:currentColor;fill:none;stroke-width:1.7;stroke-linecap:round}
.rtoc-fab:hover{transform:translateY(-2px);box-shadow:var(--shadow-lg)}
.rtoc-fab:focus-visible{outline:none;box-shadow:var(--focus-ring),var(--shadow-md)}
.rtoc-fab[aria-expanded=true]{background:var(--bg-surface-elevated);border-color:var(--border-strong);color:var(--text-primary)}
.rtoc-fab[hidden]{display:none}
html[lang=en] .rtoc-fab{font-size:10.5px;letter-spacing:.02em}
.rtoc{position:fixed;right:24px;bottom:100px;z-index:24;width:360px;max-height:min(72vh,600px);display:flex;flex-direction:column;
background:var(--bg-surface);border:1px solid var(--border-default);border-radius:12px;box-shadow:var(--shadow-lg);
opacity:0;visibility:hidden;transform:translateY(8px) scale(.98);transform-origin:bottom right;transition:opacity .16s,transform .16s,visibility 0s .16s}
.rtoc.on{opacity:1;visibility:visible;transform:none;transition:opacity .16s,transform .16s}
.rtoc .rth{display:flex;align-items:center;gap:8px;padding:8px 6px 8px 16px;border-bottom:1px solid var(--border-subtle)}
.rtoc .rth b{font-size:14px;color:var(--text-primary)}.rtoc .rth small{font:500 11.5px var(--mono);color:var(--text-muted)}
.rtoc .rth button{margin-left:auto;min-width:40px;min-height:40px;border:0;background:transparent;color:var(--text-secondary);font-size:20px;cursor:pointer;border-radius:8px}
.rtoc .rth button:hover{background:var(--bg-surface-hover);color:var(--text-primary)}
.rtoc ol{list-style:none;margin:0;padding:6px;overflow-y:auto;overscroll-behavior:contain}
.rtoc li a{display:flex;gap:10px;align-items:baseline;padding:8px 10px;border-radius:8px;color:var(--text-primary);text-decoration:none;font-size:13.5px;line-height:1.45;font-weight:600}
.rtoc li a:hover{background:var(--bg-surface-hover)}
.rtoc li a:focus-visible{outline:none;box-shadow:var(--focus-ring)}
.rtoc li a .n{flex:none;min-width:22px;font:600 11.5px/1.45 var(--mono);font-variant-numeric:tabular-nums;color:var(--text-muted)}
.rtoc li.h3 a{padding:6px 10px 6px 42px;font-size:12.5px;font-weight:400;color:var(--text-secondary)}
.rtoc li.h3 a .n{min-width:0;font-size:11px}
.rtoc ol.non li:not(.top) a .n{display:none}.rtoc ol.non li.h3 a{padding-left:24px}
.rtoc li.top{margin-bottom:4px;padding-bottom:4px;border-bottom:1px solid var(--border-subtle)}
.rtoc li.top a{color:var(--brand-text)}
.rtoc li.top a .n{color:var(--brand-text);font-family:var(--sans);font-size:13px}
.rtoc li a.cur{background:var(--bg-surface-elevated)}.rtoc li a.cur .n{color:var(--brand-text)}
.rtoc li a.cur:after{content:"";flex:none;align-self:center;margin-left:auto;width:6px;height:6px;border-radius:50%;background:var(--brand-text)}
@media(max-width:767px){.rtoc-fab{right:16px;bottom:calc(16px + env(safe-area-inset-bottom));width:56px;height:56px}
 .rtoc{left:12px;right:12px;width:auto;bottom:calc(84px + env(safe-area-inset-bottom));max-height:66vh}
 .rtoc li a{min-height:40px;align-items:center}}
@media print{.rtoc-fab,.rtoc{display:none}}
@media(prefers-reduced-motion:reduce){*,*:before,*:after{transition-duration:.01ms!important;animation-duration:.01ms!important}}
"""

# 不再加载 Google Fonts：国内经常连不上，<head> 里的字体样式表会卡住整页渲染好几秒。全部用系统字体（字体栈在 SITE_CSS 的 --sans / --mono）。
FONTS = ""

# <head> 里最先跑：没存过偏好就用深色（终端风是品牌默认），存过就用存的
HEAD_JS = ("(function(){document.documentElement.classList.add('js');try{var t=localStorage.getItem('uc-theme');if(t==='light'||t==='dark')"
           "document.documentElement.setAttribute('data-theme',t)}catch(e){}})();")

UI_JS = r"""
// 横向滚动的长周期图（手机上全部历史放不下）：一打开先停在最右边 = 最近的走势（12-01 大叔）
document.querySelectorAll('.cd-miniw').forEach(e=>{if(e.scrollWidth>e.clientWidth)e.scrollLeft=e.scrollWidth});
// 页面导语收进标题旁的 ⓘ：页面只留结论，方法和背景 hover / 点按再看（无 JS 时照常显示原文）
document.querySelectorAll('.ph p.lede:not(.keep)').forEach(p=>{const h=p.parentElement.querySelector('h1');if(!h||!p.textContent.trim())return;
 const b=document.createElement('button');b.type='button';b.className='info';b.textContent='i';b.setAttribute('aria-label',document.documentElement.lang.startsWith('zh')?'说明':'About this page');
 b.dataset.tip=p.textContent.trim();h.appendChild(b);p.remove()});
// ⓘ 说明浮层：挂在 body 上、按视口夹边，不会被卡片 overflow:hidden 裁掉（11-15；无 JS 时回落到 CSS ::after）
(function(){
 const pop=document.createElement('div');pop.className='uc-pop uc-ipop';pop.hidden=true;pop.setAttribute('role','tooltip');document.body.appendChild(pop);
 document.documentElement.classList.add('uc-jt');let cur=null;
 const hit=e=>e.target.closest&&e.target.closest('.info[data-tip]');
 function show(b){cur=b;pop.textContent=b.dataset.tip;pop.hidden=false;const w=Math.min(420,innerWidth-16);pop.style.maxWidth=w+'px';pop.style.left='0px';pop.style.top='0px';
  const r=b.getBoundingClientRect(),pw=pop.offsetWidth,ph=pop.offsetHeight;let x=r.left+r.width/2-pw/2;x=Math.max(8,Math.min(x,innerWidth-8-pw));
  let y=r.bottom+8;if(y+ph>innerHeight-8&&r.top-8-ph>8)y=r.top-8-ph;pop.style.left=(x+scrollX)+'px';pop.style.top=(y+scrollY)+'px'}
 const hide=()=>{cur=null;pop.hidden=true};
 document.addEventListener('mouseover',e=>{const b=hit(e);if(b)show(b)},{passive:true});
 document.addEventListener('mouseout',e=>{const b=hit(e);if(b&&!b.contains(e.relatedTarget)&&document.activeElement!==b)hide()},{passive:true});
 document.addEventListener('focusin',e=>{const b=hit(e);if(b)show(b)});
 document.addEventListener('focusout',e=>{if(hit(e))hide()});
 document.addEventListener('click',e=>{const b=hit(e);if(b){e.preventDefault();if(cur===b&&!pop.hidden)hide();else show(b)}else if(cur)hide()});
 addEventListener('scroll',()=>{if(cur)hide()},{passive:true});addEventListener('resize',hide);
})();
(function(){
const root=document.documentElement;
function setT(t){root.setAttribute('data-theme',t);try{localStorage.setItem('uc-theme',t)}catch(e){}
 document.querySelectorAll('.thm').forEach(b=>b.setAttribute('aria-pressed',t==='light'?'true':'false'));
 window.dispatchEvent(new Event('uc-theme'))}
document.querySelectorAll('.thm').forEach(b=>b.addEventListener('click',()=>setT(root.getAttribute('data-theme')==='light'?'dark':'light')));
// 预取：鼠标停在站内链接上 65ms，或手指按下，就提前下载那一页
const seen=new Set([location.pathname]);let tm=null;
function pf(a){if(!a||!a.href)return;let u;try{u=new URL(a.href)}catch(e){return}
 if(u.origin!==location.origin||seen.has(u.pathname)||a.target==='_blank'||/\.(png|jpe?g|svg|json)$/.test(u.pathname))return;
 seen.add(u.pathname);const l=document.createElement('link');l.rel='prefetch';l.href=u.pathname;document.head.appendChild(l)}
document.addEventListener('mouseover',e=>{const a=e.target.closest&&e.target.closest('a[href]');if(!a)return;clearTimeout(tm);tm=setTimeout(()=>pf(a),65)},{passive:true});
document.addEventListener('mouseout',()=>clearTimeout(tm),{passive:true});
document.addEventListener('touchstart',e=>{const a=e.target.closest&&e.target.closest('a[href]');if(a)pf(a)},{passive:true});
// 语言切换时带上当前的 #筛选状态
document.querySelectorAll('.lang a').forEach(a=>a.addEventListener('click',()=>{if(location.hash)a.href=a.getAttribute('href')+location.hash}));
})();

// 层卡片「Lx 完整指标 →」：切到对应页签并滚到页签处（11-30）
document.addEventListener('click',e=>{const a=e.target.closest&&e.target.closest('[data-goto-tab]');if(!a)return;const t=document.getElementById('tab-'+a.dataset.gotoTab);if(!t)return;e.preventDefault();t.click();const an=document.getElementById('tabs-anchor');if(an)an.scrollIntoView({behavior:'smooth',block:'start'})});
// 说明弹窗：[data-dlg=id] 打开 <dialog id>；点遮罩或 [data-close] 关闭（11-30）
document.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('[data-dlg]');if(!b)return;const d=document.getElementById(b.dataset.dlg);if(d&&d.showModal){e.preventDefault();d.showModal()}});
document.querySelectorAll('dialog.uc-dlg').forEach(d=>d.addEventListener('click',e=>{if(e.target===d||(e.target.closest&&e.target.closest('[data-close]')))d.close()}));
if(innerWidth<641)document.querySelectorAll('details.segd').forEach(d=>d.removeAttribute('open'));
// ---- 宏观页四层 Tab（M1）：#layer-N 锚点直达；切换用 replaceState 不跳动；左右方向键；从详情页回来恢复原 Tab 原位置
(function(){
 const bar=document.querySelector('[data-tabs]');if(!bar)return;
 const tabs=[...bar.querySelectorAll('[role=tab]')];const KEY='uc-macro-pos';
 function panelOf(el){return el&&el.closest?el.closest('.tabp'):null}
 function act(n,focus){tabs.forEach(t=>{const on=t.dataset.tab==String(n);t.classList.toggle('on',on);t.setAttribute('aria-selected',on?'true':'false');t.tabIndex=on?0:-1;
   const p=document.getElementById(t.getAttribute('aria-controls'));if(p)p.classList.toggle('on',on);
   if(on&&(t.offsetLeft<bar.scrollLeft||t.offsetLeft+t.offsetWidth>bar.scrollLeft+bar.clientWidth))bar.scrollLeft=Math.max(0,t.offsetLeft-8)});if(focus){const t=tabs.find(t=>t.dataset.tab==String(n));t&&t.focus()}
  if(window.ucBootCharts)setTimeout(()=>window.ucBootCharts(document.getElementById('layer-'+n)),30)}
 function cur(){const t=tabs.find(t=>t.classList.contains('on'));return t?t.dataset.tab:'1'}
 function go(hash,scroll){if(!hash)return false;const id=hash.slice(1);const el=document.getElementById(id);if(!el)return false;
  let n=null;const m=/^layer-(\d)$/.exec(id);if(m)n=m[1];else{const p=panelOf(el);if(p)n=p.id.split('-')[1]}
  if(!n)return false;act(n);if(scroll){if(m){const tw=document.querySelector('.tabwrap');window.scrollTo({top:Math.max(0,tw.getBoundingClientRect().top+scrollY-8)})}else setTimeout(()=>{el.scrollIntoView({block:'start'});flash(el)},40)}return true}
 function flash(el){if(!el)return;el.classList.remove('flash');void el.offsetWidth;el.classList.add('flash')}
 function keep(){const tw=document.querySelector('.tabwrap');const top=tw.getBoundingClientRect().top;const st=parseFloat(getComputedStyle(tw).top)||0;
  // Tab 栏已经吸顶（用户往下滑过）：切换后停在新面板开头；没吸顶：页面不动
  if(top<=st+1){const a=document.getElementById('tabs-anchor');if(a)window.scrollTo({top:Math.max(0,a.getBoundingClientRect().top+scrollY-st)})}}
 tabs.forEach((t,k)=>{t.addEventListener('click',e=>{e.preventDefault();e.stopPropagation();act(t.dataset.tab);keep();history.replaceState(null,'','#layer-'+t.dataset.tab)});
  t.addEventListener('keydown',e=>{if(e.key!=='ArrowRight'&&e.key!=='ArrowLeft')return;e.preventDefault();const j=(k+(e.key==='ArrowRight'?1:-1)+tabs.length)%tabs.length;
   act(tabs[j].dataset.tab,true);history.replaceState(null,'','#layer-'+tabs[j].dataset.tab)})});
 // 页面里指向其他 Tab 的链接（综合研判的层徽章、依据小芯片、#l2-levels 等）
 document.addEventListener('click',e=>{const a=e.target.closest&&e.target.closest('a[href^="#"]');if(!a)return;const h=a.getAttribute('href');
  if(go(h,true)){e.preventDefault();history.replaceState(null,'',h)}});
 document.querySelectorAll('.segs a[data-tab],a.lb[data-tab]').forEach(a=>a.addEventListener('click',e=>{if(location.pathname===new URL(a.href).pathname){e.preventDefault();act(a.dataset.tab);
  history.replaceState(null,'','#layer-'+a.dataset.tab);const tw=document.querySelector('.tabwrap');window.scrollTo({top:Math.max(0,tw.getBoundingClientRect().top+scrollY-8),behavior:'smooth'})}}));
 window.addEventListener('hashchange',()=>go(location.hash,true));
 // 恢复位置：浏览器后退，或从本站指标详情页点面包屑回来
 let st=null;try{st=JSON.parse(sessionStorage.getItem(KEY)||'null')}catch(e){}
 const nav=(performance.getEntriesByType&&performance.getEntriesByType('navigation')[0]||{}).type;
 const fromDetail=/\/macro\/[a-z0-9_]+\/?$/.test(document.referrer.replace(/^https?:\/\/[^/]+/,'').replace(/^\/en/,''));
 if(!go(location.hash,false))act(st&&(nav==='back_forward'||fromDetail)?st.tab:'1');
 else if(location.hash&&!/^#layer-\d$/.test(location.hash))go(location.hash,true);
 if(st&&(nav==='back_forward'||fromDetail)&&st.tab===cur()&&st.y)setTimeout(()=>window.scrollTo(0,st.y),60);
 let tm=null;const save=()=>{try{sessionStorage.setItem(KEY,JSON.stringify({tab:cur(),y:Math.round(scrollY)}))}catch(e){}};
 window.addEventListener('scroll',()=>{clearTimeout(tm);tm=setTimeout(save,150)},{passive:true});window.addEventListener('pagehide',save);
 // 依据小芯片：跳到对应卡片并高亮 1 秒
 document.querySelectorAll('[data-hl]').forEach(a=>a.addEventListener('click',()=>setTimeout(()=>flash(document.getElementById(a.dataset.hl)),300)));
 // L1 二级锚点：滚动时当前分组高亮
 const an=[...document.querySelectorAll('.anch a')];if(an.length&&'IntersectionObserver' in window){const io=new IntersectionObserver(es=>{es.forEach(en=>{if(en.isIntersecting){
   an.forEach(a=>a.classList.toggle('on',a.dataset.anchor===en.target.id))}})},{rootMargin:'-150px 0px -65% 0px'});
  an.forEach(a=>{const t=document.getElementById(a.dataset.anchor);if(t)io.observe(t)})}
})();

// ---- 欢迎弹窗 / 版本更新弹窗（G1、G2）：本地存储记住看过哪一版；存储不可用就一律不弹
(function(){
 const meta=document.getElementById('ucg-meta');if(!meta)return;let M;try{M=JSON.parse(meta.textContent)}catch(e){return}
 const CUR=M.cur;let st=null;try{st=window.localStorage;st.getItem('_t')}catch(e){st=null}
 const get=k=>{try{return st?st.getItem(k):null}catch(e){return null}},set=(k,v)=>{try{st&&st.setItem(k,v)}catch(e){}};
 if(/\/changelog\/?$/.test(location.pathname))set('uo_log_seen',CUR);
 function dot(){const show=!!st&&!!get('uo_welcome_seen')&&get('uo_log_seen')!==CUR;document.querySelectorAll('.rdot').forEach(d=>d.hidden=!show)}
 dot();
 let open=null,back=null;
 function close(){if(!open)return;const o=open;open=null;o.remove();document.documentElement.classList.remove('ucg-on');if(o._done)o._done();if(back&&back.focus)back.focus();dot()}
 function show(id,done,filter){if(open)return;const tpl=document.getElementById(id);if(!tpl)return;back=document.activeElement;
  const wrap=document.createElement('div');wrap.className='ucg';wrap.setAttribute('role','dialog');wrap.setAttribute('aria-modal','true');wrap.setAttribute('aria-labelledby','ucg-t');
  const box=document.createElement('div');box.className='ucg-box';box.appendChild(tpl.content.cloneNode(true));
  if(filter){box.querySelectorAll('.ucg-v').forEach(v=>{if(!filter(v.dataset.v))v.remove()});const h=box.querySelector('.ucg-v h3');if(h)h.id='ucg-t'}
  const x=document.createElement('button');x.type='button';x.className='ucg-x';x.setAttribute('aria-label',document.documentElement.lang.startsWith('zh')?'关闭':'Close');x.textContent='×';box.prepend(x);
  wrap.appendChild(box);document.body.appendChild(wrap);document.documentElement.classList.add('ucg-on');open=wrap;wrap._done=done;
  wrap.addEventListener('click',e=>{if(e.target===wrap)close()});box.querySelectorAll('.ucg-ok,.ucg-x').forEach(b=>b.addEventListener('click',close));
  wrap.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();close();return}
   if(e.key==='Tab'){const f=[...box.querySelectorAll('a[href],button')];if(!f.length)return;const a=f[0],z=f[f.length-1];
    if(e.shiftKey&&document.activeElement===a){e.preventDefault();z.focus()}else if(!e.shiftKey&&document.activeElement===z){e.preventDefault();a.focus()}}});
  setTimeout(()=>{const b=box.querySelector('.ucg-ok')||x;b.focus()},30)}
 document.querySelectorAll('[data-guide]').forEach(b=>b.addEventListener('click',()=>{const n=document.getElementById('navtg');if(n)n.checked=false;
  show('ucg-welcome',()=>{set('uo_welcome_seen','1');if(!get('uo_last_seen_version'))set('uo_last_seen_version',CUR)})}));
 window.ucGuide=()=>show('ucg-welcome');
 const supp=/[?&](noguide=1|sharepreview)/.test(location.search)||window.self!==window.top||navigator.webdriver||
  /bot|crawl|spider|slurp|bingpreview|headless|lighthouse|facebookexternalhit|twitterbot|telegrambot|whatsapp/i.test(navigator.userAgent);
 if(!st||supp)return;
 function auto(){if(document.querySelector('.sc'))return;
  const welcomed=get('uo_welcome_seen'),last=get('uo_last_seen_version');
  if(!welcomed){show('ucg-welcome',()=>{set('uo_welcome_seen','1');set('uo_last_seen_version',CUR);set('uo_log_seen',CUR)});return}
  if(last!==CUR){const unseen=M.vers.filter(v=>v.n&&(!last||v.v>last)).map(v=>v.v).slice(0,3);
   if(unseen.length)show('ucg-update',()=>set('uo_last_seen_version',CUR),v=>unseen.includes(v));else set('uo_last_seen_version',CUR)}}
 if(document.readyState==='complete')setTimeout(auto,400);else window.addEventListener('load',()=>setTimeout(auto,400));
})();
// ---- 反馈 / 纠错（G10）：一键在 X 上 @ 站长，带上当前页面标题和链接
document.querySelectorAll('[data-feedback]').forEach(a=>{const zh=document.documentElement.lang.startsWith('zh');
 a.href='https://x.com/intent/post?text='+encodeURIComponent((zh?'@Uncle_Onchain 反馈：':'@Uncle_Onchain Feedback: ')+document.title.split(' · ')[0]+' ')+'&url='+encodeURIComponent(location.href.split('#')[0]);
 a.target='_blank';a.rel='noopener'});
// ---- 访问统计（Umami，无 cookie）：页面浏览自动记，这里只补几个动作；统计脚本被拦截时什么都不做
(function(){
 const tk=(n,d)=>{try{if(window.umami)window.umami.track(n,d)}catch(e){}};window.ucTrack=tk;const pg=location.pathname;
 document.addEventListener('click',e=>{const t=e.target.closest&&e.target.closest('a,button');if(!t)return;
  if(t.matches('[data-guide]'))tk('guide_open');
  else if(t.matches('[data-feedback],a.fb'))tk('feedback',{page:pg});
  else if(t.closest('.lang')){if(!t.classList.contains('on'))tk('lang_switch',{to:t.getAttribute('hreflang')||''})}
  else if(t.matches('.btn-dl'))tk('pdf_download',{page:pg});
  else if(/^share\w*\(/.test(t.getAttribute('onclick')||''))tk('share_image',{page:pg});
  else if(t.tagName==='A'&&/^https:\/\/(x|twitter)\.com\/Uncle_Onchain\/?$/i.test(t.href))tk('x_click',{page:pg})},true);
 // 报告 / 日志 / 文章读到底（滚到 90%）记一次
 if(/\/(reports|journal|macro|rotation|narrative)\/[^/]+\/$/.test(pg)&&document.querySelector('#rf,#rbody,.article')){let done=false;
  const chk=()=>{if(done)return;const h=document.documentElement.scrollHeight;if(h<innerHeight*1.5)return;
   if(scrollY+innerHeight>=h*0.9){done=true;tk('read_end',{page:pg})}};
  window.addEventListener('scroll',chk,{passive:true})}
 // 核心选币页签走 #hash，不算页面浏览，单独记
 if(/\/core\/$/.test(pg))window.addEventListener('hashchange',()=>tk('core_tab',{tab:location.hash.slice(1)||'home'}));
 // 全站通用点击：链接 / 按钮 / [data-track] 每次点击都记。area = 导航 / 正文 / 其它；to = 站内目标板块（第一段路径）或外链域名；text = 文字前 40 字
 document.addEventListener('click',e=>{const t=e.target.closest&&e.target.closest('a,button,[data-track]');if(!t||t.matches('[data-no-track]'))return;
  let to='',href='';
  if(t.tagName==='A'&&t.href){try{const u=new URL(t.href,location.href);
   if(u.origin===location.origin){href=u.pathname;to=u.pathname.split('/')[1]||'home'}else{href=u.hostname.replace(/^www\./,'');to='external'}}catch(x){}}
  const txt=(t.innerText||t.getAttribute('aria-label')||t.getAttribute('title')||'').replace(/\s+/g,' ').trim().slice(0,40);
  const area=t.closest('nav,aside,.side')?'nav':t.closest('main,article,.main')?'content':'other';
  tk('click',{page:pg,area:area,to:to,text:txt,href:href.slice(0,80)})},true);
 // 滚动深度：25 / 50 / 75 / 100% 各记一次
 const dm={};window.addEventListener('scroll',()=>{const h=document.documentElement.scrollHeight-innerHeight;if(h<=0)return;const p=Math.round(scrollY/h*100);
  [25,50,75,100].forEach(m=>{if(p>=m&&!dm[m]){dm[m]=1;tk('scroll_depth',{page:pg,depth:m})}})},{passive:true});
 // 模块曝光：带 id 的分区、卡片、标了 data-module 的元素进入视口一半时记一次；模块名 = id 或其标题（前 40 字），同页同名只记一次
 if('IntersectionObserver' in window){const seen={};
  const io=new IntersectionObserver(es=>es.forEach(en=>{if(!en.isIntersecting)return;const el=en.target;
   const key=(el.id||el.getAttribute('data-module')||((el.querySelector('h2,h3')||{}).textContent||'')).replace(/\s+/g,' ').trim().slice(0,40);
   if(!key||seen[key])return;seen[key]=1;tk('module_view',{page:pg,module:key});io.unobserve(el)}),{threshold:0.5});
  document.querySelectorAll('section[id],.card,[data-module]').forEach(el=>io.observe(el))}
})();
// ---- 术语与标签解释（G7）：术语第一次出现加虚下划线；悬停（桌面）/ 点按（手机）显示一句话
(function(){
 const g=document.getElementById('uc-gloss');if(!g)return;let G;try{G=JSON.parse(g.textContent)}catch(e){return}
 const pop=document.createElement('div');pop.className='uc-pop';pop.hidden=true;pop.setAttribute('role','tooltip');document.body.appendChild(pop);
 function place(el,title,def){pop.innerHTML='';const b=document.createElement('b');b.textContent=title;const p=document.createElement('div');p.textContent=def;pop.append(b,p);pop.hidden=false;
  const r=el.getBoundingClientRect();const w=Math.min(300,innerWidth-16);pop.style.maxWidth=w+'px';let x=r.left+scrollX;if(x+w>scrollX+innerWidth-8)x=scrollX+innerWidth-8-w;
  pop.style.left=Math.max(scrollX+8,x)+'px';pop.style.top=(r.bottom+scrollY+6)+'px'}
 const hide=()=>{pop.hidden=true};
 const words=[];(G.terms||[]).forEach(t=>t.w.forEach(w=>words.push({w:w,d:t.d,k:t.w[0]})));words.sort((a,b)=>b.w.length-a.w.length);
 const root=document.querySelector('.mi');
 if(root&&words.length){const used=new Set();const skip='A,BUTTON,SCRIPT,STYLE,CODE,H1,TEXTAREA,INPUT,SUMMARY,TEMPLATE,SVG,TEXT,LABEL,NAV';
  const esc=s=>s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');const re=new RegExp('('+words.map(x=>esc(x.w)).join('|')+')');
  const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,{acceptNode:n=>{let p=n.parentElement;while(p&&p!==root){if(skip.includes(p.tagName.toUpperCase())||p.classList.contains('term')||p.classList.contains('uc-chart')||p.classList.contains('chip')||p.classList.contains('grade'))return NodeFilter.FILTER_REJECT;p=p.parentElement}return re.test(n.nodeValue)?NodeFilter.FILTER_ACCEPT:NodeFilter.FILTER_SKIP}});
  const nodes=[];while(walker.nextNode())nodes.push(walker.currentNode);
  nodes.forEach(n=>{if(used.size>=words.length)return;const m=n.nodeValue.match(re);if(!m)return;const hit=words.find(x=>x.w===m[1]);if(!hit||used.has(hit.k))return;used.add(hit.k);
   const i=m.index,a=n.splitText(i);a.splitText(m[1].length);const sp=document.createElement('span');sp.className='term';sp.tabIndex=0;sp.dataset.def=hit.d;sp.dataset.t=m[1];
   a.parentNode.replaceChild(sp,a);sp.textContent=m[1]})}
 const tip=e=>{const t=e.target.closest&&e.target.closest('.term,[data-tag]');if(!t)return null;if(t.classList.contains('term'))return [t,t.dataset.t,t.dataset.def];
  const d=(G.tags||{})[t.dataset.tag];return d?[t,t.textContent,d]:null};
 document.addEventListener('mouseover',e=>{const x=tip(e);if(x)place(...x)},{passive:true});
 document.addEventListener('mouseout',e=>{if(tip(e))hide()},{passive:true});
 document.addEventListener('focusin',e=>{const x=tip(e);if(x)place(...x)});document.addEventListener('focusout',hide);
 document.addEventListener('click',e=>{const x=tip(e);if(x){if(x[0].closest('a'))e.preventDefault();place(...x)}else hide()});
})();
"""

CHART_JS = r"""
(function(){
const LANG=document.documentElement.lang.startsWith('zh')?'zh':'en';
const ZH=LANG==='zh';
function nfmt(v,dp){return v.toLocaleString('en-US',{minimumFractionDigits:dp,maximumFractionDigits:dp})}
const M=s=>String(s).replace(/^-/,'−');
function usd(v){const a=Math.abs(v),s=v<0?'−':'';return a>=1e12?s+'$'+(a/1e12).toFixed(2)+'T':a>=1e9?s+'$'+(a/1e9).toFixed(2)+'B':a>=1e6?s+'$'+(a/1e6).toFixed(2)+'M':a>=1e3?s+'$'+(a/1e3).toFixed(1)+'K':s+'$'+Math.round(a)}
const sg=v=>v>0?'+':'';
const F={usd:usd,usdp:v=>'$'+(Math.abs(v)<1?String(+v.toPrecision(4)):M(v.toFixed(2))),usds:v=>sg(v)+usd(v),pct:v=>M(v.toFixed(2))+'%',pct1:v=>M(v.toFixed(1))+'%',pct3:v=>M(v.toFixed(3))+'%',pcts:v=>sg(v)+M(v.toFixed(2))+'%',
 pp:v=>sg(v)+M(v.toFixed(2))+'pp',x:v=>M(v.toFixed(2)),xs:v=>sg(v)+M(v.toFixed(2)),x3:v=>M(v.toFixed(3)),int:v=>M(Math.round(v)+''),idx:v=>M(nfmt(v,2)),
 btc:v=>M(nfmt(Math.round(v),0))+' BTC',bnb:v=>(Math.abs(v)<1?String(+v.toFixed(6)):nfmt(v,2))+' BNB',btcs:v=>sg(v)+M(nfmt(Math.round(v),0))+' BTC',price:v=>'$'+nfmt(Math.round(v),0)};
function axfmt(f,v){if(f==='usd'||f==='usds'||f==='price'){return usd(v)}
 if(f==='usdp')return '$'+(Math.abs(v)<1?String(+v.toPrecision(3)):v.toFixed(2));
 if(f==='btc'||f==='btcs'){const a=Math.abs(v);return M(a>=1e6?(v/1e6).toFixed(2)+'M':a>=1e3?(v/1e3).toFixed(0)+'K':Math.round(v)+'')}
 if(f==='pct3')return M(v.toFixed(2))+'%';
 if(f.startsWith('pct')||f==='pp')return M(Math.abs(v)<10?v.toFixed(1):v.toFixed(0))+(f==='pp'?'':'%');
 return M(Math.abs(v)>=1000?nfmt(v,0):(Math.abs(v)<10?v.toFixed(2):v.toFixed(1)))}
function nice(lo,hi,n){const span=hi-lo||Math.abs(hi)||1,step0=span/n,mag=Math.pow(10,Math.floor(Math.log10(step0))),r=step0/mag;
 const step=(r<1.5?1:r<3?2:r<7?5:10)*mag;const a=Math.floor(lo/step)*step,out=[];for(let v=a;v<=hi+step*.5;v+=step)if(v>=lo-step*.01)out.push(+v.toPrecision(12));return out}
const T0=d=>Date.UTC(+d.slice(0,4),+d.slice(5,7)-1,+d.slice(8,10));
const D0=t=>new Date(t).toISOString().slice(0,10);
const RANGES={'7D':7,'1M':31,'3M':92,'6M':183,'1Y':366,'2Y':731,'3Y':1096,'5Y':1827,'ALL':0,'CYC':-1};
const RL={zh:{'7D':'近 7 天','1M':'1 月','3M':'3 月','6M':'6 月','1Y':'1 年','2Y':'2 年','3Y':'3 年','5Y':'5 年','ALL':'全部','CYC':'本轮'},en:{'7D':'7D','1M':'1M','3M':'3M','6M':'6M','1Y':'1Y','2Y':'2Y','3Y':'3Y','5Y':'5Y','ALL':'All','CYC':'This cycle'}};
const groups={},cache={};
// 数据：旧格式 {d,s}；新格式（附录 C）{start|dates, values, level, extra}，可以是「归档 + 本月」两份拼起来
function norm(j){if(j.d)return j;let d=j.dates;const n=(j.values||[]).length||Object.values(j.extra||{}).reduce((a,x)=>Math.max(a,x.length),0);
 if(!d){d=[];if(j.start){let t=T0(j.start);for(let i=0;i<n;i++){d.push(D0(t));t+=864e5}}}
 const s={};if(j.values)s.v=j.values;if(j.level&&j.level.values)s.level=j.level.values;for(const k in (j.extra||{}))s[k]=j.extra[k];return {d:d,s:s,meta:j}}
function merge(parts){const out={d:[],s:{},meta:Object.assign({},...parts.map(p=>p.meta||{}))};
 parts.forEach(p=>{const n=p.d.length,base=out.d.length;out.d.push(...p.d);const ks=new Set([...Object.keys(out.s),...Object.keys(p.s)]);
  ks.forEach(k=>{if(!out.s[k])out.s[k]=new Array(base).fill(null);const a=p.s[k]||new Array(n).fill(null);out.s[k].push(...a)})});return out}
function get(u){if(!cache[u])cache[u]=fetch(u).then(r=>{if(!r.ok)throw new Error(r.status);return r.json()}).catch(e=>{delete cache[u];throw e});return cache[u]}
function load(src){const us=Array.isArray(src)?src:[src];return Promise.all(us.map(u=>get(u).then(norm).catch(e=>{if(us.length>1&&u!==us[0])return {d:[],s:{}};throw e}))).then(merge)}
function mk(tag,attrs){const e=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const k in attrs)e.setAttribute(k,attrs[k]);return e}
function q(sorted,p){if(!sorted.length)return null;const k=(sorted.length-1)*p,lo=Math.floor(k),hi=Math.ceil(k);return sorted[lo]+(sorted[hi]-sorted[lo])*(k-lo)}
function evTxt(e){const a=Math.abs(e.bp);return ZH?e.d+' '+(e.bp>0?'加息':'降息')+a+'bp → '+e.to:e.d+' '+(e.bp>0?'hike':'cut')+' '+a+'bp → '+e.to}
const TONE={up:'up',dn:'dn',warn:'warn',neutral:'ink2',cool:'ink2'};

function Chart(el,cfg){if(!cfg.v2&&cfg.last===undefined)cfg.last=false;this.el=el;this.cfg=cfg;this.range=cfg.range||'ALL';this.mode=cfg.mode||'abs';this.off={};
 (cfg.series||[]).forEach(s=>{if(s.hidden)this.off[s.k]=1});this.init()}
Chart.prototype.init=function(){
 const c=this.cfg,el=this.el,self=this;el.classList.add('uc-chart');el.innerHTML='';
 const bar=document.createElement('div');bar.className='uc-bar';this.bar=bar;
 if(c.lanesToggle&&c.lanes&&c.lanes.length&&!c._lanes){c._lanes=c.lanes;c._events=c.events||[];c.lanes=[];c.events=[]}   // 泳道默认收起，按钮打开（大叔 11-30）
 if(c.stack){const g=document.createElement('div');g.className='fg';
  [['abs',ZH?'金额':'Amount'],['pct',ZH?'份额 %':'Share %']].forEach(([m,l])=>{const b=document.createElement('button');
   b.className='pill';b.textContent=l;b.dataset.m=m;b.onclick=()=>{self.mode=m;self.draw()};g.appendChild(b)});bar.appendChild(g)}
 if(c.logt){const g=document.createElement('div');g.className='fg';
  [[0,ZH?'线性':'Linear'],[1,ZH?'对数':'Log']].forEach(([m,l])=>{const b=document.createElement('button');b.className='pill';b.textContent=l;b.dataset.lg=m;
   b.onclick=()=>{c.log=!!m;self.draw()};g.appendChild(b)});bar.appendChild(g)}
 el.appendChild(bar);
 this.plot=document.createElement('div');this.plot.className='uc-plot';this.plot.style.minHeight=this.H()+'px';el.appendChild(this.plot);
 this.tip=document.createElement('div');this.tip.className='uc-tip';this.plot.appendChild(this.tip);
 if(c.zoom){const pl=this.plot,P=new Map();let g=null,pin=null;pl.style.cursor='grab';
  const gx=e=>{const r=pl.getBoundingClientRect();return (e.clientX-r.left)*self._geo.W/r.width};
  pl.addEventListener('pointerdown',e=>{const gg=self._geo;if(!gg||e.button>0)return;P.set(e.pointerId,e);
   if(P.size===2){const [a,b]=[...P.values()];pin={d:Math.abs(a.clientX-b.clientX)||1,w:self._pend||[gg.t0,gg.t1]};g=null}
   else if(P.size===1)g={x:gx(e),w:self._pend||[gg.t0,gg.t1],moved:false}});
  pl.addEventListener('pointermove',e=>{if(!P.has(e.pointerId))return;P.set(e.pointerId,e);const gg=self._geo;
   if(pin&&P.size===2){const [a,b]=[...P.values()],d=Math.abs(a.clientX-b.clientX)||1,r=pl.getBoundingClientRect(),mid=((a.clientX+b.clientX)/2-r.left)*gg.W/r.width,fr=Math.min(1,Math.max(0,(mid-gg.L)/gg.pw)),w=pin.w[1]-pin.w[0],nw=w*pin.d/d,c0=pin.w[0]+fr*w;
    self.setWin(c0-fr*nw,c0+(1-fr)*nw);return}
   if(!g)return;const dx=gx(e)-g.x;if(!g.moved&&Math.abs(dx)<6)return;
   if(!g.moved){g.moved=true;try{pl.setPointerCapture(e.pointerId)}catch(_){}pl.style.cursor='grabbing'}
   const dt=-dx/gg.pw*(g.w[1]-g.w[0]);self.setWin(g.w[0]+dt,g.w[1]+dt)});
  const up=e=>{P.delete(e.pointerId);if(P.size<2)pin=null;if(!P.size){g=null;pl.style.cursor='grab'}};
  pl.addEventListener('pointerup',up);pl.addEventListener('pointercancel',up);
  pl.addEventListener('wheel',e=>{const gg=self._geo;if(!gg)return;e.preventDefault();const r=pl.getBoundingClientRect(),fr=Math.min(1,Math.max(0,((e.clientX-r.left)*gg.W/r.width-gg.L)/gg.pw));
   if(Math.abs(e.deltaX)>Math.abs(e.deltaY)){const w=self._pend||[gg.t0,gg.t1],d=e.deltaX/gg.pw*(w[1]-w[0]);self.setWin(w[0]+d,w[1]+d);return}
   self.zoomAt(fr,Math.exp(e.deltaY*.0015))},{passive:false});
  pl.addEventListener('dblclick',()=>{self.win=null;self._pend=null;self.draw()})}

 this.leg=document.createElement('div');this.leg.className='legend';if(c.v2){if(!c.nolegend)el.appendChild(this.leg)}else bar.appendChild(this.leg);
 if(c.note){const n=document.createElement('button');n.type='button';n.className='info uc-info';n.textContent='i';n.setAttribute('aria-label',ZH?'图表说明':'Chart notes');n.dataset.tip=c.note;bar.appendChild(n)}
 if(c.group){(groups[c.group]=groups[c.group]||[]).push(this)}
 this.fetch();
 let t;new ResizeObserver(()=>{clearTimeout(t);t=setTimeout(()=>self.data&&self.draw(),80)}).observe(this.plot);
 window.addEventListener('uc-theme',()=>self.data&&self.draw());
};
Chart.prototype.H=function(){const w=this.plot?this.plot.clientWidth:this.el.clientWidth;return this.cfg.h||((w||800)<560?240:320)};
Chart.prototype.zoomBy=function(f){const sp=this._span;if(!sp)return;const [d0,d1,a,b]=sp,m=(a+b)/2;let h=Math.max(7*864e5,(b-a)/2*f);
 let na=m-h,nb=m+h;if(na<d0){nb+=d0-na;na=d0}if(nb>d1){na-=nb-d1;nb=d1}na=Math.max(d0,na);this.win=(na<=d0&&nb>=d1)?null:[na,nb];this.draw()};
Chart.prototype.panBy=function(f){const sp=this._span;if(!sp)return;const [d0,d1,a,b]=sp,w=b-a;let na=a+w*f,nb=b+w*f;if(na<d0){na=d0;nb=d0+w}if(nb>d1){nb=d1;na=d1-w}this.win=[na,nb];this.draw()};
Chart.prototype.setWin=function(a,b){const sp=this._span;if(!sp)return;const d0=sp[0],d1=sp[1],w=Math.min(d1-d0,Math.max(7*864e5,b-a));a=Math.max(d0,Math.min(a,d1-w));this._pend=[a,a+w];
 if(this._raf)return;const s=this;this._raf=requestAnimationFrame(()=>{s._raf=0;const p=s._pend;s._pend=null;if(p){s.win=p;s.draw()}})};
Chart.prototype.zoomAt=function(fr,f){const g=this._geo;if(!g)return;const w0=this._pend||[g.t0,g.t1],w=w0[1]-w0[0],nw=w*f,c0=w0[0]+fr*w;this.setWin(c0-fr*nw,c0+(1-fr)*nw)};
Chart.prototype.msg=function(text,retry){this.plot.querySelectorAll('svg,.uc-empty').forEach(x=>x.remove());const d=document.createElement('div');
 d.className='uc-empty';d.style.minHeight=this.H()+'px';d.textContent=text;if(retry){d.style.cursor='pointer';d.onclick=()=>this.fetch()}this.plot.insertBefore(d,this.tip)};
Chart.prototype.fetch=function(){const self=this,c=this.cfg;this.msg(ZH?'加载中…':'Loading…');
 const jobs=[load(c.src)];if(c.btc)jobs.push(load(c.btc).catch(()=>null));
 Promise.all(jobs).then(([j,b])=>{self.data=j;self.btc=b;self.buttons();self.draw()}).catch(()=>self.msg(ZH?'数据加载失败 · 点此重试':'Failed to load data · tap to retry',true))};
Chart.prototype.buttons=function(){const c=this.cfg,self=this,j=this.data;if(!c.ranges||!c.ranges.length||!j.d.length)return;
 const span=(T0(j.d[j.d.length-1])-T0(j.d[0]))/864e5;const g=document.createElement('div');g.className='fg';
 c.ranges.filter(r=>!c.v2||r==='ALL'||(r==='CYC'?!!c.cyc:span>RANGES[r]*1.02)).forEach(r=>{const b=document.createElement('button');b.className='pill';b.textContent=RL[LANG][r]||r;b.dataset.r=r;
  b.onclick=()=>{(c.group?groups[c.group]:[self]).forEach(x=>{if(x.data&&(r==='ALL'||x.bar.querySelector('[data-r="'+r+'"]'))){x.range=r;x.win=null;x.draw()}})};g.appendChild(b)});
 if(!g.querySelector('[data-r="'+this.range+'"]'))this.range='ALL';
 this.bar.insertBefore(g,this.bar.firstChild);
 if(c.zoom){const z=document.createElement('div');z.className='fg uc-zoom';const b=document.createElement('button');b.type='button';b.className='pill';b.textContent=ZH?'复位':'Reset';b.onclick=()=>{self.win=null;self._pend=null;self.draw()};z.appendChild(b);g.after(z);
  if(!c.nohint){const h=document.createElement('span');h.className='uc-hint';h.textContent=ZH?'滚轮缩放 · 拖动平移 · 双指捏合 · 双击复位':'Scroll to zoom · drag to pan · pinch · double-click to reset';this.bar.appendChild(h)}}
 if(c._lanes){const b=document.createElement('button');b.type='button';b.className='pill uc-tg';b.setAttribute('role','switch');b.setAttribute('aria-checked','false');const lb=document.createElement('span');lb.textContent=c.lanesToggle;const sv=document.createElement('span');sv.className='st';sv.textContent=ZH?'关':'off';b.append(lb,sv);
  b.onclick=()=>{const on=!c.lanes.length;c.lanes=on?c._lanes:[];c.events=on?c._events:[];b.setAttribute('aria-checked',on?'true':'false');sv.textContent=on?(ZH?'开':'on'):(ZH?'关':'off');b.classList.toggle('is-on',on);
   const pn=c.lanesPanel&&document.getElementById(c.lanesPanel);if(pn)pn.hidden=!on;self.draw()};this.bar.appendChild(b)}
 if(c.dlg){const b=document.createElement('button');b.type='button';b.className='pill uc-dlgb';b.dataset.dlg=c.dlg.id;b.textContent=c.dlg.t;this.bar.appendChild(b)}
 if(c.hint){const h=document.createElement('span');h.className='uc-hint';h.textContent=c.hint;this.bar.appendChild(h)}};
Chart.prototype.draw=function(){
 const c=this.cfg,j=this.data,self=this;
 this.plot.querySelectorAll('.uc-empty').forEach(x=>x.remove());
 this.bar.querySelectorAll('.pill[data-r]').forEach(b=>b.classList.toggle('on',b.dataset.r===this.range));
 this.bar.querySelectorAll('.pill[data-m]').forEach(b=>b.classList.toggle('on',b.dataset.m===this.mode));
 this.bar.querySelectorAll('.pill[data-lg]').forEach(b=>b.classList.toggle('on',(b.dataset.lg==='1')===!!c.log));
 const D=j.d,N=D.length;if(!N){this.msg(ZH?'暂无数据':'No data');return}
 const last=T0(D[N-1]);let lo0=0;
 if(this.range==='CYC'&&c.cyc)lo0=T0(c.cyc);else if(RANGES[this.range]>0)lo0=last-RANGES[this.range]*864e5;
 if(c.from&&T0(c.from)>lo0)lo0=T0(c.from);
 let i0=0;while(i0<N-1&&T0(D[i0])<lo0)i0++;
 const idx=[];for(let i=i0;i<N;i++)idx.push(i);
 if(this.win){idx.length=0;for(let i=0;i<N;i++){const t=T0(D[i]);if(t>=this.win[0]&&t<=this.win[1])idx.push(i)}if(idx.length<2){this.win=null;return this.draw()}}
 this._span=[T0(D[0]),last,T0(D[idx[0]]),T0(D[idx[idx.length-1]])];
 const ser=(c.series||[]).filter(s=>j.s[s.k]);const vis=ser.filter(s=>!self.off[s.k]);
 const pct=c.stack&&this.mode==='pct';
 let stk=null,tot=null;
 if(c.stack){tot=idx.map(i=>vis.reduce((a,s)=>a+(j.s[s.k][i]||0),0));stk=[];let base=idx.map(()=>0);
  const ord=vis.map((_,k)=>k);if(c.topFirst)ord.reverse();
  ord.forEach(k=>{const s=vis[k];const top=idx.map((i,n)=>{const v=j.s[s.k][i]||0;return base[n]+(pct?(tot[n]?v/tot[n]*100:0):v)});stk[k]={lo:base,hi:top};base=top})}
 let lo=Infinity,hi=-Infinity;const all=[];
 if(c.stack){stk.forEach(q=>q.hi.forEach(v=>{hi=Math.max(hi,v)}));lo=0;if(pct)hi=100}
 else{const cf=c.clipFrom?T0(c.clipFrom):null;vis.forEach(s=>idx.forEach(i=>{const v=j.s[s.k][i];if(v!=null&&isFinite(v)&&(!c.log||v>0)){all.push(v)}}));
  if(c.clip&&cf){const inw=[];vis.forEach(s=>idx.forEach(i=>{const v=j.s[s.k][i];if(T0(D[i])>=cf&&v!=null&&isFinite(v))inw.push(v)}));
   if(inw.length>200){inw.sort((a,b)=>a-b);c._lo=q(inw,.005);c._hi=q(inw,.995)}else{c._lo=c._hi=null}}}
 if(!c.stack&&all.length){all.sort((a,b)=>a-b);if(c.clip&&c._lo!=null&&c.clipFrom){lo=c._lo;hi=c._hi;const a0=j.s[vis[0].k];for(let k=idx.length-1;k>=0;k--){const v=a0[idx[k]];if(v!=null){lo=Math.min(lo,v);hi=Math.max(hi,v);break}}}
  else if(c.clip&&all.length>200){lo=q(all,.005);hi=q(all,.995)}else{lo=all[0];hi=all[all.length-1]}}
 if(!isFinite(lo)||!isFinite(hi)){this.plot.querySelectorAll('svg').forEach(x=>x.remove());return}
 const clipped=c.clip&&!c.stack&&all.length&&(all[0]<lo||all[all.length-1]>hi);
 (c.lines||[]).forEach(l=>{if(l.v>=lo-(hi-lo)*.25&&l.v<=hi+(hi-lo)*.25){lo=Math.min(lo,l.v);hi=Math.max(hi,l.v)}});
 if(c.band&&c.bandOn!==false){lo=Math.min(lo,c.band.p10);hi=Math.max(hi,c.band.p90)}
 if(c.zero&&!c.log){lo=Math.min(lo,0);hi=Math.max(hi,0)}
 const W=Math.max(300,this.plot.clientWidth),LG=10,LN=c.lanes||[],lh=l=>W<560?(l.hm||l.h):l.h,LAN=LN.reduce((a,l)=>a+lh(l)+LG,0),H=this.H()+LAN,L=W<560?44:58,R=LN.length?(W<560?34:46):(c.lines&&c.lines.length)?(W<560?8:96):(c.last!==false?(W<560?8:70):12),TP=12,B=26;
 this.plot.style.minHeight=H+'px';
 const pw=W-L-R,ph=H-LAN-TP-B,BOT=TP+ph+(LAN?LAN-LG:0);
 let yt,Y,ylo,yhi;
 if(c.log){const a=Math.log10(lo),b=Math.log10(hi);const pad=(b-a)*.05||.1;const A=a-pad,Bv=b+pad;ylo=Math.pow(10,A);yhi=Math.pow(10,Bv);
  Y=v=>TP+ph*(1-(Math.log10(v)-A)/(Bv-A));yt=[];for(let e=Math.floor(A);e<=Math.ceil(Bv);e++)[1,2,5].forEach(m=>{const v=m*Math.pow(10,e);if(Math.log10(v)>=A&&Math.log10(v)<=Bv)yt.push(v)});
  if(yt.length>7)yt=yt.filter((v,k)=>String(v).startsWith('1'))}
 else{const pad=(hi-lo)*.06||Math.abs(hi)*.1||1;let a=lo-(c.stack||c.zero&&lo>=0?0:pad),b=hi+pad;if(pct){a=0;b=100}
  yt=nice(a,b,W<560?4:5);a=Math.min(a,yt[0]);b=Math.max(b,yt[yt.length-1]);ylo=a;yhi=b;Y=v=>TP+ph*(1-(v-a)/(b-a))}
 const YC=v=>Math.max(TP,Math.min(TP+ph,Y(v)));
 const t0=T0(D[idx[0]]),t1=T0(D[idx[idx.length-1]])||t0+1,X=t=>L+pw*((t-t0)/((t1-t0)||1));
 this._geo={W:W,L:L,pw:pw,t0:t0,t1:t1};
 const svg=mk('svg',{viewBox:`0 0 ${W} ${H}`,height:H,role:'img','aria-label':c.title||''});
 // 区间背景带（颜色只按 bias）
 if(c.zone&&!c.stack&&!c.log){let prev=-Infinity;c.zone.forEach(z=>{const ub=z.ub==null?Infinity:z.ub,a=Math.max(prev,ylo),b=Math.min(ub,yhi);
  if(b>a&&TONE[z.t]&&z.t!=='neutral')svg.appendChild(mk('rect',{x:L,width:pw,y:Y(b),height:Math.max(0,Y(a)-Y(b)),style:`fill:var(--${TONE[z.t]});opacity:.06`}));prev=ub})}
 // 统计窗口外 / 历史回放区：浅灰底色
 (c.shade||[]).forEach(sh=>{const a=Math.max(t0,sh.from?T0(sh.from):t0),b=Math.min(t1,sh.to?T0(sh.to):t1);if(b<=a)return;
  svg.appendChild(mk('rect',{x:X(a),y:TP,width:X(b)-X(a),height:ph,style:'fill:var(--ink2);opacity:.07'}));
  if(sh.label&&X(b)-X(a)>90){const tx=mk('text',{x:X(a)+6,y:TP+12,class:'shl'});tx.textContent=sh.label;svg.appendChild(tx)}});
 // 状态背景色
 if(c.states&&c.stk&&j.s[c.stk]){const a=j.s[c.stk];let s0=0,prv=null;
  for(let n=1;n<=idx.length;n++){if(n===idx.length||a[idx[n]]!==a[idx[s0]]){const st=c.states[a[idx[s0]]];
   if(st){let xa=X(T0(D[idx[s0]]));const xb=n<idx.length?X(T0(D[idx[n]])):L+pw;
    if(n===idx.length&&prv&&xb-xa<12){xa=xb-12;prv.setAttribute('width',Math.max(0,xa-+prv.getAttribute('x')))}/* 最新一天刚换状态：至少留 12px，当天就看得见 */
    const rc=mk('rect',{x:xa,y:TP,width:Math.max(0,xb-xa),height:ph,style:`fill:var(--${st.c});opacity:.14`});svg.appendChild(rc);prv=rc;
    if(c.stateLabels){const tw=s=>[...s].reduce((a,ch)=>a+(ch.charCodeAt(0)>255?10.5:6),0)+8;const lab=(xb-xa)>=tw(st.n)?st.n:(st.s&&(xb-xa)>=tw(st.s)?st.s:null);
     if(lab){const tx=mk('text',{x:xa+4,y:TP+13,class:'stl',style:`fill:var(--${st.c})`});tx.textContent=lab;svg.appendChild(tx)}}}s0=n}}}
 yt.forEach(v=>{svg.appendChild(mk('line',{x1:L,x2:L+pw,y1:Y(v),y2:Y(v),class:'gl'}));
  const tx=mk('text',{x:L-8,y:Y(v)+3.5,'text-anchor':'end',class:'ax'});tx.textContent=pct?v+'%':axfmt(c.fmt,v);svg.appendChild(tx)});
 // x 轴：3 年以上只标年；1~3 年标年-月；1 年以内标月-日
 const spanD=(t1-t0)/864e5,xt=[];
 {const d0=new Date(t0);let y=d0.getUTCFullYear(),m=d0.getUTCMonth();
  const stepM=spanD>1096?(spanD>3000?24:12):spanD>366?(spanD>700?6:3):spanD>120?1:0;
  if(stepM){m=Math.ceil(m/stepM)*stepM;while(true){const t=Date.UTC(y+Math.floor(m/12),m%12,1);if(t>t1)break;if(t>=t0)xt.push(t);m+=stepM}}
  else{for(let t=t0;t<=t1;t+=864e5*Math.max(1,Math.round(spanD/6)))xt.push(t)}}
 let lastX=-99;xt.forEach(t=>{const x=X(t);if(x-lastX<54)return;lastX=x;const d=new Date(t);
  const tx=mk('text',{x:x,y:TP+ph+LAN+18,'text-anchor':'middle',class:'ax'});
  tx.textContent=spanD>1096?d.getUTCFullYear()+'':spanD>366?d.getUTCFullYear()+'-'+String(d.getUTCMonth()+1).padStart(2,'0'):(d.getUTCMonth()+1)+'-'+String(d.getUTCDate()).padStart(2,'0');svg.appendChild(tx)});
 if(c.band&&!c.stack){const bd=c.band;
  svg.appendChild(mk('rect',{x:L,width:pw,y:YC(bd.p90),height:Math.max(0,YC(bd.p10)-YC(bd.p90)),style:'fill:var(--cool);opacity:.07'}));
  svg.appendChild(mk('rect',{x:L,width:pw,y:YC(bd.p75),height:Math.max(0,YC(bd.p25)-YC(bd.p75)),style:'fill:var(--cool);opacity:.10'}));
  svg.appendChild(mk('line',{x1:L,x2:L+pw,y1:YC(bd.p50),y2:YC(bd.p50),style:'stroke:var(--cool);opacity:.5','stroke-dasharray':'2 3'}))}
 if(c.zero&&!c.log&&ylo<0&&yhi>0)svg.appendChild(mk('line',{x1:L,x2:L+pw,y1:Y(0),y2:Y(0),class:'zero'}));
 (c.lines||[]).forEach(l=>{const y=Y(l.v);if(y<TP-1||y>TP+ph+1)return;
  svg.appendChild(mk('line',{x1:L,x2:L+pw,y1:y,y2:y,class:'thr',style:`stroke:var(--${TONE[l.tone]||'ink2'})`}));
  if(R>40){const tx=mk('text',{x:L+pw+6,y:y+3.5,class:'thl',style:`fill:var(--${TONE[l.tone]||'ink2'})`});tx.textContent=l.label;svg.appendChild(tx)}});
 // 竖线标记：减半、实时记录起点等
 (c.markers||[]).forEach(mm=>{const t=T0(mm.date);if(t<t0||t>t1)return;const x=X(t);
  svg.appendChild(mk('line',{x1:x,x2:x,y1:TP,y2:TP+ph,class:mm.type==='live'?'mk live':'mk'}));
  const rt=x>L+pw-90,tx=mk('text',{x:rt?x-4:x+4,y:TP+ph-6,class:'mkl','text-anchor':rt?'end':'start'});tx.textContent=mm.label||'';svg.appendChild(tx)});
 const col=s=>`var(--${s.c||'s1'})`;
 // 折线：点数远多于像素时按像素列取最小 / 最大值，形状不变
 function path(arr,clip){let p='',pen=false,n=0;const step=idx.length>pw*2?Math.ceil(idx.length/(pw*2)):1;
  for(let a=0;a<idx.length;a+=step){let bmin=null,bmax=null,imin=0,imax=0;for(let b=a;b<Math.min(idx.length,a+step);b++){const v=arr[idx[b]];
    if(v==null||!isFinite(v)||(c.log&&v<=0))continue;if(bmin==null||v<bmin){bmin=v;imin=b}if(bmax==null||v>bmax){bmax=v;imax=b}}
   if(bmin==null){if(c.gaps)pen=false;continue}
   const pts=imin<=imax?[[imin,bmin],[imax,bmax]]:[[imax,bmax],[imin,bmin]];
   pts.forEach(([b,v])=>{const yy=clip?YC(v):Y(v);p+=(pen?'L':'M')+X(T0(D[idx[b]])).toFixed(1)+','+yy.toFixed(1);pen=true;n++})}
  return p}
 if(c.stack){stk.forEach((st,k)=>{const s=vis[k];let p='';idx.forEach((i,n)=>{p+=(n?'L':'M')+X(T0(D[i])).toFixed(1)+','+Y(st.hi[n]).toFixed(1)});
   for(let n=idx.length-1;n>=0;n--)p+='L'+X(T0(D[idx[n]])).toFixed(1)+','+Y(st.lo[n]).toFixed(1);
   svg.appendChild(mk('path',{d:p+'Z',style:`fill:${col(s)};stroke:var(--card);stroke-width:${idx.length>200?0.5:1}`}))})}
 else vis.forEach(s=>{const arr=j.s[s.k];const p=path(arr,clipped);if(!p)return;
   if(s.area&&!c.log){const base=Y(Math.max(Math.min(0,yhi),ylo));svg.appendChild(mk('path',{d:p+`L${(L+pw).toFixed(1)},${base}L${L},${base}Z`,style:`fill:${col(s)};opacity:.10`}))}
   svg.appendChild(mk('path',{d:p,style:`fill:none;stroke:${col(s)};stroke-width:${s.w||1.8};stroke-linejoin:round;stroke-linecap:round`}))});
 // 分段标注：每段连续的数据写两行——名字 + 整段涨跌幅（按整条腿算：起点从数据里往前找到这一段真正的开头，不受当前显示范围影响）
 if(c.segLabels&&!c.stack)vis.forEach(s=>{if(!s.lab)return;const arr=j.s[s.k];let a=-1;
  const flush=(a,b)=>{if(a<0||b<a)return;const xa=X(T0(D[idx[a]])),xb=X(T0(D[idx[b]]));if(xb-xa<22)return;
   let i0=idx[a];while(i0>0&&arr[i0-1]!=null)i0--;let i1=idx[b];while(i1<N-1&&arr[i1+1]!=null)i1++;
   const v0=arr[i0];let ex=v0,ei=i0;for(let i=i0;i<=i1;i++){const v=arr[i];if(v==null)continue;if(s.up?v>ex:v<ex){ex=v;ei=i}}
   const pc=(i1===N-1&&s.lastPct!=null)?s.lastPct:(s.segPct&&s.segPct[D[i0]]!=null)?s.segPct[D[i0]]:(v0>0?(ex/v0-1)*100:null);   // segPct = 数据里每条腿自己的涨跌幅（按起点日期）   // 最后一段 = 当前这一腿：用涨跌腿数据（币安收盘），和读数卡同一个数
   let vk=-1,vv=null;for(let k=a;k<=b;k++){const v=arr[idx[k]];if(v==null)continue;if(vv==null||(s.up?v>vv:v<vv)){vv=v;vk=k}}
   const x=Math.min(Math.max((xa+xb)/2,L+20),L+pw-20),yv=YC(vv);
   const y1=s.up?Math.max(TP+30,yv-20):Math.min(TP+ph-18,yv+15);
   const tx=mk('text',{x:x,y:y1,'text-anchor':'middle',class:'sgl',style:`fill:${col(s)}`});
   const t1=mk('tspan',{x:x});t1.textContent=s.lab;tx.appendChild(t1);
   if(pc!=null&&Math.abs(pc)>=0.5){const t2=mk('tspan',{x:x,dy:12,class:'sgp'});t2.textContent=(pc>=0?'+':'−')+Math.abs(pc).toFixed(0)+'%';tx.appendChild(t2)}
   svg.appendChild(tx)};
  for(let k=0;k<idx.length;k++){const v=arr[idx[k]];if(v!=null&&a<0)a=k;if((v==null||k===idx.length-1)&&a>=0){flush(a,v==null?k-1:k);a=-1}}});
 // 被截掉的异常值：边缘画小三角，悬停看真实值
 if(clipped){const arr=j.s[vis[0].k];let lastx=-9;idx.forEach(i=>{const v=arr[i];if(v==null)return;const x=X(T0(D[i]));if(x-lastx<4)return;
   if(v>hi){svg.appendChild(mk('path',{d:`M${x-3},${TP+5}L${x+3},${TP+5}L${x},${TP}Z`,class:'clipm'}));lastx=x}
   else if(v<lo){svg.appendChild(mk('path',{d:`M${x-3},${TP+ph-5}L${x+3},${TP+ph-5}L${x},${TP+ph}Z`,class:'clipm'}));lastx=x}})}
 // 最新一个点：实心圆 + 当前值
 if(!c.stack&&c.last!==false&&vis.length){const s=vis[0],arr=j.s[s.k];let li=idx.length-1;while(li>=0&&(arr[idx[li]]==null))li--;
  if(li>=0){const v=arr[idx[li]],x=X(T0(D[idx[li]])),y=YC(v);svg.appendChild(mk('circle',{cx:x,cy:y,r:3.5,style:`fill:${col(s)};stroke:var(--card);stroke-width:1.5`}));
   if(R>40&&!(c.lines&&c.lines.length)){const tx=mk('text',{x:x+7,y:y+3.5,class:'lastv',style:`fill:${col(s)}`});tx.textContent=F[c.fmt](v);svg.appendChild(tx)}}}

 // 宏观泳道（美联储 / 实际利率 / 纳指）：画进同一个 SVG，横轴和主图一致；只用灰度
 const laneY=[];{let y=TP+ph+LG;LN.forEach(l=>{laneY.push(y);y+=lh(l)+LG})}
 if(LN.length){const uid='u'+Math.random().toString(36).slice(2,7),df=mk('defs',{});
  const ph1=mk('pattern',{id:uid+'h',width:6,height:6,patternUnits:'userSpaceOnUse',patternTransform:'rotate(45)'});ph1.appendChild(mk('line',{x1:0,y1:0,x2:0,y2:6,style:'stroke:var(--ink2);stroke-width:1.3;opacity:.55'}));df.appendChild(ph1);
  const ph2=mk('pattern',{id:uid+'d',width:5,height:5,patternUnits:'userSpaceOnUse'});ph2.appendChild(mk('circle',{cx:2.5,cy:2.5,r:.9,style:'fill:var(--ink2);opacity:.5'}));df.appendChild(ph2);svg.appendChild(df);
  const tw2=s=>[...s].reduce((a,ch)=>a+(ch.charCodeAt(0)>255?11:6.2),0)+10;
  LN.forEach((l,li)=>{const y0=laneY[li],hh=lh(l);
   if(l.t==='fed'){(l.segs||[]).forEach(sg=>{const a=Math.max(t0,T0(sg.a)),b=Math.min(t1,T0(sg.b));if(b<=a)return;const xa=X(a),xb=X(b);
     const st={hike:'fill:var(--ink2);fill-opacity:.45',cut:`fill:url(#${uid}h)`,zero:`fill:url(#${uid}d)`,hold:'fill:var(--ink2);fill-opacity:.07'}[sg.k]||'fill:none';
     svg.appendChild(mk('rect',{x:xa,y:y0,width:Math.max(0,xb-xa),height:hh,style:st+';stroke:var(--card);stroke-width:1'}));
     if(sg.k==='cut')svg.appendChild(mk('rect',{x:xa,y:y0,width:Math.max(0,xb-xa),height:hh,style:'fill:none;stroke:var(--ink2);stroke-width:.8;opacity:.45'}));
     const nm=(l.names||{})[sg.k]||'';if(nm&&xb-xa>=tw2(nm)){const tx=mk('text',{x:(xa+xb)/2,y:y0+hh/2+3.8,'text-anchor':'middle',class:'lnf'});tx.textContent=nm;svg.appendChild(tx)}});
    const lb=mk('text',{x:L-8,y:y0+hh/2+3.5,'text-anchor':'end',class:'ax'});if(ZH&&l.label.length>3){lb.setAttribute('y',y0+hh/2-2);[l.label.slice(0,3),l.label.slice(3)].forEach((t,k)=>{const ts=mk('tspan',{x:L-8,dy:k?12:0});ts.textContent=t;lb.appendChild(ts)})}else lb.textContent=l.label;svg.appendChild(lb);return}
   const arr=j.s[l.k],ma=l.ma?j.s[l.ma]:null;if(!arr)return;
   let a=Infinity,b=-Infinity;idx.forEach(i=>{[arr[i],ma?ma[i]:null].forEach(v=>{if(v!=null&&isFinite(v)&&(!l.log||v>0)){const w=l.log?Math.log10(v):v;a=Math.min(a,w);b=Math.max(b,w)}})});
   if(!isFinite(a))return;const pd=(b-a)*.08||.1;a-=pd;b+=pd;
   const LY=v=>y0+hh*(1-((l.log?Math.log10(v):v)-a)/(b-a));
   let tk=[];if(l.log){for(let e=Math.floor(a);e<=Math.ceil(b);e++)[1,2,5].forEach(m=>{const v=m*Math.pow(10,e);if(Math.log10(v)>=a&&Math.log10(v)<=b)tk.push(v)});if(tk.length>3)tk=tk.filter(v=>String(v).startsWith('1')||String(v).startsWith('2')).slice(0,4);if(tk.length>3)tk=tk.filter(v=>String(v).startsWith('1'))}
   else tk=nice(a,b,hh>60?3:2).filter(v=>v>=a&&v<=b);
   svg.appendChild(mk('rect',{x:L,y:y0,width:pw,height:hh,style:'fill:none;stroke:var(--grid);stroke-width:1'}));
   tk.forEach(v=>{svg.appendChild(mk('line',{x1:L,x2:L+pw,y1:LY(v),y2:LY(v),class:l.k==='rr'&&v===0?'zero':'gl'}));
    const tx=mk('text',{x:L-8,y:LY(v)+3.5,'text-anchor':'end',class:'ax'});tx.textContent=l.log?(v>=1000?(v/1000)+'k':v+''):M(Math.abs(v)<10?(+v.toFixed(1))+'':Math.round(v)+'');svg.appendChild(tx)});
   if(l.chg&&j.s[l.chg]){const cg=j.s[l.chg];let s0=-1;const fl=(k0,k1)=>{const xa=X(T0(D[idx[k0]])),xb=X(T0(D[idx[k1]]))+(pw/Math.max(1,idx.length-1));
      svg.appendChild(mk('rect',{x:xa,y:y0,width:Math.max(1,Math.min(L+pw,xb)-xa),height:hh,style:'fill:var(--ink2);opacity:.10'}))};
    for(let k=0;k<idx.length;k++){const on=cg[idx[k]]!=null&&cg[idx[k]]>=l.min;if(on&&s0<0)s0=k;if((!on||k===idx.length-1)&&s0>=0){fl(s0,on?k:k-1);s0=-1}}}
   if(l.below&&ma){let s0=-1;const on=k=>{const v=arr[idx[k]],m=ma[idx[k]];return v!=null&&m!=null&&v<m},w=pw/Math.max(1,idx.length-1);
    for(let k=0;k<idx.length;k++){const o=on(k);if(o&&s0<0)s0=k;if((!o||k===idx.length-1)&&s0>=0){const e=o?k:k-1,xa=X(T0(D[idx[s0]])),xb=Math.min(L+pw,X(T0(D[idx[e]]))+w);
      svg.appendChild(mk('rect',{x:xa,y:y0,width:Math.max(1,xb-xa),height:hh,style:'fill:var(--ink2);opacity:.10'}));s0=-1}}}
   const ln=(av,sty)=>{const st=idx.length>pw*1.5?Math.ceil(idx.length/(pw*1.5)):1;let p='',pen=false;for(let k=0;k<idx.length;k+=st){const kk=Math.min(idx.length-1,k+(st>1?st-1:0)),v=av[idx[kk]];
     if(v==null||!isFinite(v)||(l.log&&v<=0)){pen=false;continue}p+=(pen?'L':'M')+X(T0(D[idx[kk]])).toFixed(1)+','+LY(v).toFixed(1);pen=true}
     if(p)svg.appendChild(mk('path',{d:p,style:'fill:none;stroke-linejoin:round;'+sty}))};
   if(ma)ln(ma,'stroke:var(--muted);stroke-width:1;stroke-dasharray:3 3');
   ln(arr,'stroke:var(--ink2);stroke-width:1.3');
   if(l.last){let k=idx.length-1;while(k>=0&&arr[idx[k]]==null)k--;if(k>=0){const v=arr[idx[k]],x=X(T0(D[idx[k]])),y=LY(v);svg.appendChild(mk('circle',{cx:x,cy:y,r:2.6,style:'fill:var(--ink2);stroke:var(--card);stroke-width:1.2'}));
     const tx=mk('text',{x:x+6,y:y+3.5,class:'lastv',style:'fill:var(--ink)'});tx.textContent=M(v.toFixed(2))+(l.unit||'');svg.appendChild(tx)}}
   const nt=mk('text',{x:L+5,y:y0+11,class:'lnl'});nt.textContent=l.n+(l.chg?(ZH?' · 灰底 = 13 周急升':' · grey = sharp 13-wk rise'):'')+(ma?(ZH?' · 虚线 = '+l.man+(l.below?' · 灰底 = 跌破均线':''):' · dashed = '+l.man+(l.below?' · grey = below it':'')):'');svg.appendChild(nt)});
 }
 const xh=mk('line',{y1:TP,y2:BOT,class:'xh',visibility:'hidden'});svg.appendChild(xh);
 const dots=vis.map(s=>{const d=mk('circle',{r:4,style:`fill:${col(s)};stroke:var(--card);stroke-width:2`,visibility:'hidden'});svg.appendChild(d);return d});
 const hit=mk('rect',{x:L,y:TP,width:pw,height:BOT-TP,fill:'transparent'});svg.appendChild(hit);
 this.plot.querySelectorAll('svg').forEach(x=>x.remove());this.plot.insertBefore(svg,this.tip);
 // 图例（在图下方）：值跟最新一天；可开关的线点一下切换
 this.leg.innerHTML='';const li=idx[idx.length-1];
 const legItems=[];
 if(ser.length>1||c.stack)ser.forEach(s=>{const sp=document.createElement(c.toggle?'button':'span'),i=document.createElement('i');i.className=c.stack?'box':'';i.style.background=col(s);
  if(c.toggle){sp.type='button';sp.className='lg'+(self.off[s.k]?' off':'');sp.setAttribute('aria-pressed',self.off[s.k]?'false':'true');sp.onclick=()=>{self.off[s.k]=self.off[s.k]?0:1;self.draw()}}
  sp.appendChild(i);sp.appendChild(document.createTextNode(s.n+' '));if(c.novals){this.leg.appendChild(sp);return}const b=document.createElement('b');let v=null;for(let k=idx.length-1;k>=0&&v==null;k--)v=j.s[s.k][idx[k]];
  b.textContent=v==null?'—':(c.stack&&pct?((tot[tot.length-1]?v/tot[tot.length-1]*100:0).toFixed(1)+'%'):F[c.fmt](v));sp.appendChild(b);if(c.sort)legItems.push({sp:sp,v:v});else this.leg.appendChild(sp)});
 if(c.sort){legItems.sort((a,b)=>(b.v==null?-Infinity:b.v)-(a.v==null?-Infinity:a.v));legItems.forEach(x=>this.leg.appendChild(x.sp))}
 const tsv=idx.map(i=>T0(D[i]));
 const bd=this.btc;let bts=null;if(bd&&bd.s.v)bts=bd.d.map(T0);
 function btcAt(t){if(!bts)return null;let a=0,b=bts.length-1;if(t<bts[0])return null;while(b-a>1){const m=(a+b)>>1;if(bts[m]<=t)a=m;else b=m}const k=bts[b]<=t?b:a;return bd.s.v[k]}
 function at(px){let a=0,b=tsv.length-1;const t=t0+(px-L)/pw*(t1-t0);while(b-a>1){const m=(a+b)>>1;if(tsv[m]<t)a=m;else b=m}return Math.abs(tsv[a]-t)<Math.abs(tsv[b]-t)?a:b}
 this.show=n=>{if(n==null||n<0){xh.setAttribute('visibility','hidden');dots.forEach(d=>d.setAttribute('visibility','hidden'));self.tip.style.display='none';return}
  const i=idx[n],x=X(tsv[n]);xh.setAttribute('x1',x);xh.setAttribute('x2',x);xh.setAttribute('visibility','visible');
  self.tip.innerHTML='';const hd=document.createElement('div');hd.className='td';hd.textContent=D[i]+' UTC'+(c.weekly?(ZH?' · 本周五读数':' · Friday reading'):'');self.tip.appendChild(hd);
  const tipRows=[];
  vis.forEach((s,k)=>{const v=j.s[s.k][i];const yv=c.stack?stk[k].hi[n]:v;
   if(yv!=null&&isFinite(yv)&&(!c.log||yv>0)){dots[k].setAttribute('cx',x);dots[k].setAttribute('cy',c.stack?Y(yv):YC(yv));dots[k].setAttribute('visibility','visible')}else dots[k].setAttribute('visibility','hidden');
   const r=document.createElement('div');r.className='tr';const ii=document.createElement('i');ii.style.background=col(s);const sp=document.createElement('span');sp.textContent=s.n;
   const b=document.createElement('b');b.textContent=v==null?'—':F[c.fmt](v)+(c.stack&&tot[n]?'  '+(v/tot[n]*100).toFixed(1)+'%':'');r.append(ii,sp,b);tipRows.push({r:r,v:v})});
  if(c.sort)tipRows.sort((a,b)=>(b.v==null?-Infinity:b.v)-(a.v==null?-Infinity:a.v));
  tipRows.forEach(x=>self.tip.appendChild(x.r));
  if(c.stack){const r=document.createElement('div');r.className='tr';const sp=document.createElement('span');sp.textContent=ZH?'合计':'Total';
   const b=document.createElement('b');b.textContent=usd(tot[n]);r.append(document.createElement('i'),sp,b);self.tip.appendChild(r)}
  if(c.zone&&vis.length){const v=j.s[vis[0].k][i];if(v!=null){const z=c.zone.find(q=>q.ub==null||v<q.ub);if(z){const r=document.createElement('div');r.className='tr';
   const sp=document.createElement('span');sp.textContent=(ZH?'区间：':'Zone: ')+z.n;sp.style.color=`var(--${TONE[z.t]||'ink2'})`;r.append(sp);self.tip.appendChild(r)}}}
  if(c.states&&c.stk&&j.s[c.stk]){const st=c.states[j.s[c.stk][i]];if(st){const r=document.createElement('div');r.className='tr';
   const sp=document.createElement('span');sp.textContent=st.n;sp.style.color=`var(--${st.c})`;r.append(sp);self.tip.appendChild(r)}}

  if(c.lanes&&c.lanes.length){const day=D[i],tt=tsv[n],fl=c.lanes.find(q=>q.t==='fed'),row=(a,b)=>{const r=document.createElement('div');r.className='tr';const sp=document.createElement('span');sp.textContent=a;const bb=document.createElement('b');bb.textContent=b;r.append(document.createElement('i'),sp,bb);self.tip.appendChild(r)};
   if(fl){const sf=(fl.segs||[]).find(q=>day>=q.a&&day<q.b)||(fl.segs||[]).filter(q=>day>=q.a).pop();
    if(sf)row(ZH?'美联储利率':'Fed rate',((fl.names||{})[sf.k]||'')+(ZH?' · 第 '+(Math.round((tt-T0(sf.a0))/864e5)+1)+' 天':' · day '+(Math.round((tt-T0(sf.a0))/864e5)+1)));
    let rg=fl.init||'';(c.events||[]).forEach(e=>{if(e.d<=day)rg=e.to});row(ZH?'联邦基金区间':'Fed funds range',rg)}
   c.lanes.forEach(l=>{if(l.t!=='line')return;const v=j.s[l.k]&&j.s[l.k][i];
    if(l.chg){const g=j.s[l.chg][i];row(ZH?'10 年实际利率':'10y real yield',v==null?'—':M(v.toFixed(2))+'%'+(g==null?'':(ZH?'（13 周 ':' (13w ')+sg(g)+M(g.toFixed(2))+'pp）'))}
    else if(l.ma){const m=j.s[l.ma][i];row(ZH?'纳指 vs 200 日均线':'Nasdaq vs 200-day avg',(v==null||m==null)?'—':sg(v/m-1)+M(((v/m-1)*100).toFixed(1))+'%')}});
   (c.events||[]).forEach(e=>{if(Math.abs(X(T0(e.d))-x)<=4)row(ZH?'议息':'FOMC',evTxt(e))})}
  if(bts){const bv=btcAt(tsv[n]);if(bv!=null){const r=document.createElement('div');r.className='tr';const sp=document.createElement('span');sp.textContent=ZH?'当天 BTC':'BTC that day';
   const b=document.createElement('b');b.textContent=F.price(bv);r.append(document.createElement('i'),sp,b);self.tip.appendChild(r)}}
  self.tip.style.display='block';const tw=self.tip.offsetWidth;let lx=x+14;if(lx+tw>W)lx=x-tw-14;self.tip.style.left=Math.max(0,lx)+'px';self.tip.style.top=(TP+4)+'px'};
 const move=e=>{const r=svg.getBoundingClientRect(),px=(e.clientX-r.left)*W/r.width;const n=at(px);const day=D[idx[n]];
  (c.group?groups[c.group]:[self]).forEach(g=>g.showDate?g.showDate(day):0)};
 const leave=e=>{if(e.pointerType==='touch')return;(c.group?groups[c.group]:[self]).forEach(g=>g.show&&g.show(null))};
 hit.addEventListener('pointermove',e=>{if(e.pointerType!=='touch')move(e)});hit.addEventListener('pointerdown',move);hit.addEventListener('pointerleave',leave);

 if((c.events||[]).length){const gy=TP+ph-3;(c.events||[]).forEach(e=>{const t=T0(e.d);if(t<t0||t>t1)return;const x=X(t),big=Math.abs(e.bp)>=50,sz=big?6.5:4,up=e.bp>0;
   const tri=mk('path',{d:up?`M${x-sz},${gy}L${x+sz},${gy}L${x},${gy-sz*1.5}Z`:`M${x-sz},${gy-sz*1.5}L${x+sz},${gy-sz*1.5}L${x},${gy}Z`,style:'fill:var(--ink2);opacity:.9;cursor:default'});
   const tt=mk('title',{});tt.textContent=evTxt(e);tri.appendChild(tt);tri.addEventListener('pointermove',e2=>{if(e2.pointerType!=='touch')move(e2)});tri.addEventListener('pointerdown',move);tri.addEventListener('pointerleave',leave);svg.appendChild(tri)})}

 this.showDate=day=>{if(!self.show)return;const tt=T0(day);let best=-1,bd=Infinity;for(let n=0;n<tsv.length;n++){const d=Math.abs(tsv[n]-tt);if(d<bd){bd=d;best=n}}
  self.show(bd<=8*864e5?best:null)};
};
// 手机：点按图表显示读数，再点空白处关闭
document.addEventListener('pointerdown',e=>{if(e.target.closest&&e.target.closest('.uc-plot'))return;Object.values(groups).flat().forEach(g=>g.show&&g.show(null));
 document.querySelectorAll('.uc-chart').forEach(el=>{const t=el.querySelector('.uc-tip');if(t)t.style.display='none'})},{passive:true});
window.ucChart=function(el,cfg){return new Chart(el,cfg)};
// 进入视口才初始化（Tab 里隐藏的图不抢首屏）
function boot(el){if(el._uc)return;el._uc=1;try{window.ucChart(el,JSON.parse(el.getAttribute('data-chart')))}catch(e){console.error(e)}}
const io='IntersectionObserver' in window?new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){io.unobserve(e.target);boot(e.target)}}),{rootMargin:'200px'}):null;
document.querySelectorAll('[data-chart]').forEach(el=>{if(io)io.observe(el);else boot(el)});
window.ucBootCharts=root=>(root||document).querySelectorAll('[data-chart]').forEach(el=>{if(el.offsetParent!==null)boot(el)});
})();
"""

SHARE_JS = r"""
(function(){
const H2C=['/assets/vendor/html2canvas.min.js','https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js','https://cdn.jsdelivr.net/npm/html2canvas@1.4.1/dist/html2canvas.min.js'];
const ZH=document.documentElement.lang.startsWith('zh');
function toast(t){let e=document.querySelector('.toast');if(!e){e=document.createElement('div');e.className='toast';document.body.appendChild(e)}
 e.textContent=t;e.classList.add('on');clearTimeout(e._t);e._t=setTimeout(()=>e.classList.remove('on'),2600)}
function one(u){return new Promise((ok,no)=>{const s=document.createElement('script');s.src=u;s.onload=ok;s.onerror=()=>{s.remove();no()};document.head.appendChild(s)})}
async function lib(){if(window.html2canvas)return;for(const u of H2C){try{await one(u);if(window.html2canvas)return}catch(e){}}throw new Error(ZH?'截图库加载失败，请检查网络':'Could not load the screenshot library')}
window.ucShare=async function(o){
 toast(ZH?'正在生成长图…':'Rendering image…');
 const st=document.createElement('div');st.className='sc';
 st.innerHTML='<div class="sc-hd"><img src="/assets/avatar-96.png" alt=""><div><b>'+(ZH?'链上大叔研究台':'Uncle Onchain')+'</b><i>uncleonchain.com · @Uncle_Onchain</i></div>'+
  '<div class="sc-date">'+(o.date||'')+'</div></div><div class="sc-title">'+o.title+'</div>'+(o.sub?'<div class="sc-sub">'+o.sub+'</div>':'')+o.html+
  '<div class="sc-ft"><b>uncleonchain.com</b><span>@Uncle_Onchain</span><span style="margin-left:auto">'+(o.src||(ZH?'只给数据 · 不构成投资建议':'Data only · not investment advice'))+'</span></div>';
 document.body.appendChild(st);
 if(location.search.includes('sharepreview')){st.style.left='0';st.style.zIndex='999';return}
 try{await lib();await new Promise(r=>setTimeout(r,120));
  const c=await html2canvas(st,{scale:2,backgroundColor:'#05070c',useCORS:true,logging:false});
  const a=document.createElement('a');a.download=o.file||'uncleonchain.png';a.href=c.toDataURL('image/png');document.body.appendChild(a);a.click();a.remove();
  toast(ZH?'长图已下载 ✓ 直接发推':'Image downloaded ✓');
 }catch(e){toast((ZH?'生成失败：':'Failed: ')+e.message)}finally{st.remove()}
};
window.ucToast=toast;
})();
"""

# 出看板.py 的叙事报告嵌入：它自带一套 CSS 变量，这里在同一选择器上按主题覆盖
REPORT_OVERRIDE = r"""
:root,:root[data-theme="dark"]{--bg:#05070c;--panel:#0b0e17;--ink:#e8ecf3;--ink2:#a7afc0;--muted:#6b7488;--rule:rgba(255,255,255,.07);
--rule2:rgba(255,255,255,.12);--grid:rgba(255,255,255,.06);--accent:#a3e635;--accent-soft:rgba(163,230,53,.07);--up:#12e5b8;--dn:#ff456e;
--s1:#12e5b8;--s2:#ff7a45;--s3:#5b8cff;--s4:#ffb020;--s7:#c084fc;--sk:#6b7488;--good:#12e5b8;--warn:#ffb020;color-scheme:dark}
:root[data-theme="light"]{--bg:#f5f7fa;--panel:#ffffff;--ink:#0f172a;--ink2:#475569;--muted:#64748b;--rule:rgba(15,23,42,.08);
--rule2:rgba(15,23,42,.15);--grid:rgba(15,23,42,.07);--accent:#4d7c0f;--accent-soft:rgba(132,204,22,.12);--up:#007864;--dn:#c2183f;
--s1:#0d9488;--s2:#ea580c;--s3:#2563eb;--s4:#b45309;--s7:#9333ea;--sk:#94a3b8;--good:#007864;--warn:#b45309;color-scheme:light}
.rpt body,.rpt{font-family:Inter,"Noto Sans SC",-apple-system,"PingFang SC",sans-serif}
.rpt h1{font:700 26px/1.25 Inter,"Noto Sans SC",sans-serif}.rpt h2{font:600 18px/1.35 Inter,"Noto Sans SC",sans-serif}
figure.chart{margin:0;min-width:0}.rpt .plot{position:relative;overflow-x:auto}.rpt .plot svg{display:block;width:100%;min-width:520px;height:auto}
"""
