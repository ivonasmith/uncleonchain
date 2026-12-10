# -*- coding: utf-8 -*-
"""发射台「平台币回购对比」模块（ivona 设计稿 V2.0，替换原「回购对比」）。

三块：趋势总览一张卡（三指标 + 日化 / 年化 + 趋势 / 四象限）→ 核心指标对比矩阵表 → 点行展开的单币 30D 双柱图（默认折叠）。
公式规则收进 ⓘ 弹窗。标的由 出网站.bb_compare_section 动态取（趋势图前 N 名里 kind=own 的平台币），这里只管算和出 HTML。

铁律（规格书）：rule（官方规则理论值）和 executed（可核验实付）严格分开；缺数一律 None，页面写「待接入」，不当 0。
读数口径与规格书一一对应，改阈值只改本文件 RULES / evaluate_status。
"""
import json

# 捕获率规则（规格书 §一）。base = 理论回购的基数：fee = 日总手续费；rev = 协议收入（DefiLlama dailyRevenue）。
# 没有规则的币（如 GP）：capture = None，理论回购类读数全部「待接入」。
RULES = {
    "pons-v2": {"base": "rev", "base_alt": "fee", "rev_cap": 0.80, "fee_cap": 0.24, "quality": "unknown",
                "zh": "V2 协议留存 30%（创作者 70%）× 协议净收入 80% 回购销毁 = 总手续费的 24%（用协议收入时直接 × 80%）",
                "en": "V2 keeps 30% of fees (creators 70%) × 80% of protocol net revenue bought back and burned = 24% of total fees (80% when using protocol revenue)",
                "mode_zh": "4 个 EOA 手动批次执行", "mode_en": "Manual batches by 4 EOAs",
                "q_zh": "V2 合约没有自动买 PONS 的路径，逐笔归因补齐前实付兑现率不算", "q_en": "V2 has no automatic buy path; fulfillment is not computed until per-tx attribution is done",
                "cap_zh": "24%（按总手续费）/ 80%（按协议收入）", "cap_en": "24% of fees / 80% of protocol revenue"},
    "stonkfun": {"base": "fee", "fee_cap": 0.60, "quality": "executed",
                 "zh": "交易费率 1%，约 60% 用于公开市场回购销毁", "en": "1% trading fee; about 60% buys back and burns in the open market",
                 "mode_zh": "公开市场高频回购销毁", "mode_en": "High-frequency open-market buyback and burn",
                 "q_zh": "透明度高，用 30 日均值平滑，防单日脉冲", "q_en": "Transparent; smoothed with 30-day averages to avoid single-day spikes",
                 "cap_zh": "60%（按总手续费）", "cap_en": "60% of fees"},
    "pump.fun": {"base": "rev", "rev_cap": 0.50, "quality": "executed",
                 "zh": "协议收入的 50% 由合约自动公开市场回购销毁", "en": "50% of protocol revenue is bought back and burned automatically by contract",
                 "mode_zh": "合约自动回购销毁", "mode_en": "Automatic on-contract buyback and burn",
                 "q_zh": "全网基准锚，兑现率约 99%–100%", "q_en": "Sector benchmark; fulfillment about 99–100%",
                 "cap_zh": "50%（按协议收入）", "cap_en": "50% of protocol revenue"},
    "montra": {"base": "fee", "fee_cap": 0.40, "quality": "estimated",
               "zh": "Uniswap v4 流动池协议费用于回购销毁，捕获率暂按 40% 占位", "en": "Uniswap v4 pool protocol fee funds buyback and burn; capture rate is a 40% placeholder",
               "mode_zh": "协议费回购销毁（待核验合约源码）", "mode_en": "Protocol-fee buyback and burn (contract source pending verification)",
               "q_zh": "估算值，待核验合约源码与销毁地址流水后换成精确常数", "q_en": "Estimate; to be replaced once source and burn flows are verified",
               "cap_zh": "40%（暂估占位）", "cap_en": "40% (placeholder)"},
}
Q_LABEL = {"executed": ("可核验", "Verified"), "estimated": ("估算", "Estimated"), "unknown": ("未知", "Unknown")}
NO_PERP = {"montra"}            # 还没上永续合约 → OI/MC 写「无合约」

# 状态判定输出：(code, 标签 zh, en, 色类)。色类对应 --status-*：alert / warn / info / neutral（不用涨跌色）
ST_NA = ("P0", "资料不足", "Not enough data", "neutral")
ST_P1 = ("P1", "空拉盘预警", "Price-led pump alert", "alert")
ST_P2 = ("P2", "兑现率缺口", "Fulfillment gap", "warn")
ST_P3 = ("P3", "基本面先行", "Fundamentals first", "info")
ST_P4 = ("P4", "趋势共振", "Trend and fundamentals aligned", "info")
ST_P5 = ("P5", "稳健基准", "Steady benchmark", "info")
ST_P6 = ("P6", "震荡 / 冰点", "Range-bound / quiet", "neutral")


def _avg(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def evaluate_status(m):
    """规格书 §三：按优先级自上而下短路。返回 (状态, 附加提示 [(zh, en)])。"""
    p, M, c7, E = m["price7d"], m["M"], m["rule7chg"], m["E"]
    if p is None or M is None or c7 is None:
        return ST_NA, []
    extra = []
    if p >= 15 and (M < 0.95 or c7 <= 0):
        if E is not None and E < 0.50:
            extra.append(("兑现缺口", "fulfillment gap"))
        if m["oimc"] is not None and m["oimc"] >= 60:
            extra.append(("高杠杆", "high leverage"))
        return ST_P1, extra
    if m["quality"] == "executed" and E is not None and E < 0.40:
        return ST_P2, extra
    if M >= 1.10 and c7 >= 10 and p <= 5:
        return ST_P3, extra
    if M >= 1.15 and p >= 10:
        if m["holders"] is not None and m["holders"] < 20000:
            extra.append(("筹码偏集中", "concentrated holders"))
        if m["ma20dev"] is not None and m["ma20dev"] > 25:
            extra.append(("短线乖离大", "stretched above 20d MA"))
        return ST_P4, extra
    if m["annual_exec"] is not None and m["annual_exec"] >= 15 and E is not None and E >= 0.85 and 0.90 <= M <= 1.15:
        return ST_P5, extra
    return ST_P6, extra


def compute(slug, fee, rev, bbs, closes, mc, liq, quality_override=None):
    """单币读数。fee / rev / bbs / closes = {YYYY-MM-DD: 值}（美元；收盘价）；mc = 当前流通市值；liq = 主池流动性。
    返回 dict（缺数为 None）；序列部分 d / px / rule / exe / mom 长度 30，缺的日子是 None。"""
    rule = RULES.get(slug)
    ds_all = sorted(fee)
    if len(ds_all) < 30:
        return None
    ds = ds_all[-30:]
    # 日理论应回购额（美元）
    def rule_usd(d):
        if not rule:
            return None
        if rule["base"] == "rev":
            if d in rev:
                return rev[d] * rule["rev_cap"]
            return fee[d] * rule["fee_cap"] if (rule.get("base_alt") == "fee" and d in fee) else None
        return fee[d] * rule["fee_cap"] if d in fee else None
    ru = {d: rule_usd(d) for d in ds_all[-42:]}
    rule_pct = {d: (v / mc * 100 if (v is not None and mc) else None) for d, v in ru.items()}
    exe_pct = {d: (bbs[d] / mc * 100 if (d in bbs and mc) else None) for d in ds}
    # 动量 F7 / F28
    def mom(d):
        i = ds_all.index(d)
        if i < 27:
            return None
        f7 = _avg([fee.get(x) for x in ds_all[i - 6:i + 1]])
        f28 = _avg([fee.get(x) for x in ds_all[i - 27:i + 1]])
        return f7 / f28 if (f7 and f28) else None
    m = {"slug": slug, "quality": (quality_override or (rule or {}).get("quality")), "mc": mc, "liq": liq}
    m["d"] = ds
    m["mom"] = [mom(d) for d in ds]
    m["M"] = m["mom"][-1]
    m["rule"] = [rule_pct.get(d) for d in ds]
    m["exe"] = [exe_pct.get(d) for d in ds]
    # 币价指数（30 日窗口首个有价的日子 = 100）
    pxs = [closes.get(d) for d in ds]
    base = next((x for x in pxs if x), None)
    m["px"] = [(x / base * 100 if (x and base) else None) for x in pxs]
    # 单位市值日理论回购：近 7 日均、环比、30 日年化
    r7 = [rule_pct.get(d) for d in ds_all[-7:]]
    r7p = [rule_pct.get(d) for d in ds_all[-14:-7]]
    a7, a7p = (_avg(r7) if len([x for x in r7 if x is not None]) >= 5 else None), (_avg(r7p) if len([x for x in r7p if x is not None]) >= 5 else None)
    m["rule7"] = a7
    m["rule7chg"] = ((a7 / a7p - 1) * 100) if (a7 is not None and a7p) else None
    r30 = [x for x in m["rule"] if x is not None]
    m["rule_annual"] = (_avg(r30) * 365) if len(r30) >= 20 else None
    e30 = [x for x in m["exe"] if x is not None]
    m["exec_days"] = len(e30)
    m["annual_exec"] = (_avg(e30) * 365) if len(e30) >= 3 else None
    if not rule and not any(e30):          # 没有规则、披露的回购也全是 0：当没有数据，不当 0
        m["annual_exec"] = None
    # 兑现率 E：同一批两边都有数的日子，30 日链上 / 披露实付 ÷ 理论
    both = [(m["exe"][i], m["rule"][i]) for i in range(30) if m["exe"][i] is not None and m["rule"][i] is not None]
    if m["quality"] == "unknown" or len(both) < 10 or not sum(b for _, b in both):
        m["E"] = None
    else:
        m["E"] = sum(a for a, _ in both) / sum(b for _, b in both)
    # 价格：近 7 日涨跌、20 日乖离、距站内日线最高回撤
    cds = sorted(closes)
    last_px = closes.get(cds[-1]) if cds else None
    fresh = bool(cds) and cds[-1] >= ds[-3]          # 收盘价最后一天不能比手续费窗口末端落后超过 2 天
    m["price7d"] = m["ma20dev"] = m["ath_dd"] = None
    if fresh and len(cds) >= 9:
        p0 = closes.get(cds[-8])
        m["price7d"] = (last_px / p0 - 1) * 100 if p0 else None
        if len(cds) >= 20:
            m["ma20dev"] = (last_px / _avg([closes[x] for x in cds[-20:]]) - 1) * 100
        m["ath_dd"] = (last_px / max(closes.values()) - 1) * 100
        m["ath_days"] = len(cds)
    m["lpmc"] = (liq / mc * 100) if (liq and mc) else None
    m["holders"] = None                         # 持币人数：待接入（规格书 §二）
    m["oimc"] = None                            # 永续 OI/MC：待接入；无合约的币在页面写「无合约」
    m["perp"] = "none" if slug in NO_PERP else "pending"
    m["capture"] = ((rule["rev_cap"], "rev") if rule and rule["base"] == "rev" else ((rule["fee_cap"], "fee") if rule else None))
    m["status"], m["extra"] = evaluate_status(m)
    return m


# ------------------------------------------------------------------ 渲染
CSS = """<style>
.pcmp .pc-na{color:var(--text-muted);font-size:12px}
.pcmp .pc-bar{display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;margin-bottom:10px}
.pcmp .pc-seg{display:inline-flex;gap:4px;flex-wrap:wrap}
.pcmp .pc-lg{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:12.5px;color:var(--text-secondary);margin:6px 0 4px}
.pcmp .pc-lg i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px;vertical-align:-1px}
.pcmp .pc-rd{font:500 12.5px var(--mono);color:var(--text-secondary);min-height:20px;margin-bottom:2px}
.pcmp svg{display:block;width:100%;overflow:visible}
.pcmp .pc-chart{position:relative;touch-action:pan-y}
.pcmp .g{stroke:var(--chart-grid);stroke-width:1}.pcmp .ax{stroke:var(--chart-axis);stroke-width:1}
.pcmp .tk{fill:var(--text-muted);font:11px var(--mono)}.pcmp .tt{fill:var(--text-muted);font:11.5px var(--sans)}
.pcmp .q-lb{fill:var(--text-secondary);font:600 11.5px var(--mono)}.pcmp .q-bub{cursor:pointer}
.pcmp .pc-st{display:inline-block;font-size:11.5px;font-weight:600;padding:2px 9px;border-radius:999px;border:1px solid;white-space:nowrap}
.pcmp .st-alert{color:var(--status-alert);border-color:var(--status-alert-border);background:var(--status-alert-bg)}
.pcmp .st-warn{color:var(--status-warn);border-color:var(--status-warn-border);background:var(--status-warn-bg)}
.pcmp .st-info{color:var(--status-info);border-color:var(--status-info-border);background:var(--status-info-bg)}
.pcmp .st-neutral{color:var(--status-neutral);border-color:var(--status-neutral-border);background:var(--status-neutral-bg)}
.pcmp .pc-ex{display:block;font-size:11px;color:var(--text-muted);margin-top:3px;white-space:normal}
.pcmp table.pct th button{all:unset;cursor:pointer;font:inherit;color:inherit;display:inline-flex;gap:3px;align-items:center}
.pcmp table.pct th button:focus-visible{outline:2px solid var(--focus-ring);outline-offset:2px}
.pcmp tr.pcr{cursor:pointer}.pcmp tr.pcr:focus-visible{outline:2px solid var(--focus-ring);outline-offset:-2px}
.pcmp tr.pcr td.l b{font-size:14px}.pcmp .pc-chain{display:block;font-size:11px;color:var(--text-muted)}
.pcmp .pc-car{display:inline-block;width:10px;color:var(--text-muted);transition:transform .15s}.pcmp tr.pcr[aria-expanded=true] .pc-car{transform:rotate(90deg)}
.pcmp tr.pcd>td{background:var(--bg-surface-sunken);padding:14px 16px;white-space:normal;text-align:left;font-family:var(--sans);font-variant-numeric:normal}.pcmp tr.pcd .pc-c .r b,.pcmp tr.pcd .pc-rd{font-family:var(--mono)}.pcmp tr.pcd .pc-lg,.pcmp tr.pcd .tnote{text-align:left}
.pcmp .pc-dh{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center;margin-bottom:6px}
.pcmp .pc-ins{font-size:13.5px;color:var(--text-primary);margin:6px 0 10px}
.pcmp .pc-g4{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:12px}
.pcmp .pc-c{border:1px solid var(--border-subtle);border-radius:8px;background:var(--bg-surface);padding:10px 12px}
.pcmp .pc-c h4{margin:0 0 6px;font-size:12px;font-weight:600;color:var(--text-secondary)}
.pcmp .pc-c .r{display:flex;justify-content:space-between;gap:8px;font-size:12.5px;padding:2px 0}.pcmp .pc-c .r span{color:var(--text-muted)}
.pcmp .pc-c .r b{font-family:var(--mono);font-variant-numeric:tabular-nums;text-align:right}
.pcmp .pc-note{font-size:12px;color:var(--text-muted);margin-top:8px}
@media(max-width:900px){.pcmp .pc-g4{grid-template-columns:1fr 1fr}}
@media(max-width:767px){.pcmp .lo,.pcmp .lom{display:none}.pcmp .pc-g4{grid-template-columns:1fr}.pcmp .pill{min-height:40px}.pcmp table.pct th,.pcmp table.pct td{padding:8px 6px;font-size:12.5px}.pcmp table.pct th{white-space:normal;line-height:1.25}.pcmp table.pct th button{text-align:left}.pcmp .pc-st{white-space:normal}.pcmp .pc-chain{white-space:normal}}
</style>"""

JS = r"""<script>(function(){
const root=document.getElementById('pcmp');if(!root)return;
const D=JSON.parse(document.getElementById('pcmp-data').textContent),I=D.i,TK=D.toks;
const NS='http://www.w3.org/2000/svg',COL=i=>'var(--chart-'+((i%6)+1)+')';
const st={tab:'buy',scale:'d',view:'line'};
function el(n,a,p){const e=document.createElementNS(NS,n);for(const k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e}
function nf(v,dp){return v==null?'—':(+v).toFixed(dp)}
function sg(v,dp){return v==null?'—':((v>0?'+':v<0?'−':'')+Math.abs(v).toFixed(dp))}
function niceTicks(lo,hi,n){if(hi-lo<1e-12){hi=lo+1}const s=(hi-lo)/n,p=Math.pow(10,Math.floor(Math.log10(s))),f=s/p,m=f>=5?10:f>=2?5:f>=1?2:1,u=m*p,a=Math.floor(lo/u)*u,t=[];for(let v=a;v<=hi+u*.5;v+=u)t.push(+v.toFixed(10));return t}
function dlab(d){return d.slice(5)}
/* ---------- 折线（总览三指标） ---------- */
function lineChart(host,spec){
 host.innerHTML='';const W=host.clientWidth||600,H=W<560?240:300,pad={l:8,r:46,t:8,b:22};
 const ds=spec.dates,all=[];spec.series.forEach(s=>s.v.forEach(x=>{if(x!=null)all.push(x)}));
 if(spec.ref!=null)all.push(spec.ref);
 const rd=document.createElement('div');rd.className='pc-rd';rd.textContent=I.hover;host.appendChild(rd);
 const lg=document.createElement('div');lg.className='pc-lg';spec.series.forEach(s=>{const x=document.createElement('span');x.innerHTML='<i style="background:'+s.c+'"></i>'+s.n;lg.appendChild(x)});host.appendChild(lg);
 const box=document.createElement('div');box.className='pc-chart';host.appendChild(box);
 let lo=Math.min(...all),hi=Math.max(...all);if(spec.zero)lo=Math.min(0,lo);const pd=(hi-lo)*.08||1;hi+=pd;if(!spec.zero)lo-=pd;
 const ty=niceTicks(lo,hi,4);lo=Math.min(lo,ty[0]);hi=Math.max(hi,ty[ty.length-1]);
 const svg=el('svg',{viewBox:'0 0 '+W+' '+H,height:H},null);box.appendChild(svg);
 const X=i=>pad.l+(W-pad.l-pad.r)*i/(ds.length-1),Y=v=>pad.t+(H-pad.t-pad.b)*(1-(v-lo)/(hi-lo));
 ty.forEach(v=>{el('line',{class:v===0?'ax':'g',x1:pad.l,x2:W-pad.r,y1:Y(v),y2:Y(v)},svg);const t=el('text',{class:'tk',x:W-pad.r+6,y:Y(v)+4},svg);t.textContent=spec.fy(v)});
 [0,Math.floor((ds.length-1)/2),ds.length-1].forEach((i,k)=>{const t=el('text',{class:'tk',x:X(i),y:H-4,'text-anchor':k===0?'start':k===2?'end':'middle'},svg);t.textContent=dlab(ds[i])});
 if(spec.ref!=null){el('line',{x1:pad.l,x2:W-pad.r,y1:Y(spec.ref),y2:Y(spec.ref),stroke:'var(--chart-axis)','stroke-dasharray':'5 4'},svg);const t=el('text',{class:'tt',x:pad.l+4,y:Y(spec.ref)-4},svg);t.textContent=spec.refLabel}
 spec.series.forEach(s=>{let d='',on=false;s.v.forEach((x,i)=>{if(x==null){on=false;return}d+=(on?'L':'M')+X(i).toFixed(1)+' '+Y(x).toFixed(1);on=true});el('path',{d:d,fill:'none',stroke:s.c,'stroke-width':s.w||2,'stroke-linejoin':'round'},svg)});
 const cx=el('line',{y1:pad.t,y2:H-pad.b,stroke:'var(--chart-axis)',visibility:'hidden'},svg),dots=spec.series.map(s=>el('circle',{r:3.5,fill:s.c,visibility:'hidden'},svg));
 function at(e){const r=svg.getBoundingClientRect(),x=(e.clientX-r.left)/r.width*W;let i=Math.round((x-pad.l)/(W-pad.l-pad.r)*(ds.length-1));i=Math.max(0,Math.min(ds.length-1,i));
  cx.setAttribute('x1',X(i));cx.setAttribute('x2',X(i));cx.setAttribute('visibility','visible');
  const parts=[dlab(ds[i])];spec.series.forEach((s,k)=>{const v=s.v[i];if(v==null){dots[k].setAttribute('visibility','hidden');return}dots[k].setAttribute('cx',X(i));dots[k].setAttribute('cy',Y(v));dots[k].setAttribute('visibility','visible');parts.push(s.n+' '+spec.fr(v))});rd.textContent=parts.join('  ·  ')}
 svg.addEventListener('pointermove',at);svg.addEventListener('pointerdown',at);
}
/* ---------- 四象限 ---------- */
function quad(host){
 host.innerHTML='';const W=host.clientWidth||600,H=W<560?300:380,pad={l:8,r:12,t:10,b:34};
 const pts=TK.filter(t=>t.q);const miss=TK.filter(t=>!t.q);
 const lg=document.createElement('div');lg.className='pc-lg';lg.innerHTML=I.qlegend;host.appendChild(lg);
 if(!pts.length){const p=document.createElement('p');p.className='tnote';p.textContent=I.qnone;host.appendChild(p);return}
 const xs=pts.map(t=>t.q.x),ys=pts.map(t=>t.q.y);
 let xm=Math.max(10,...xs.map(Math.abs))*1.25,ym=Math.max(8,...ys.map(Math.abs))*1.25;
 const svg=el('svg',{viewBox:'0 0 '+W+' '+H,height:H},null);host.appendChild(svg);
 const X=v=>pad.l+(W-pad.l-pad.r)*(v+xm)/(2*xm),Y=v=>pad.t+(H-pad.t-pad.b)*(1-(v+ym)/(2*ym));
 niceTicks(-ym,ym,4).forEach(v=>{if(Math.abs(v)>ym)return;el('line',{class:v===0?'ax':'g',x1:pad.l,x2:W-pad.r,y1:Y(v),y2:Y(v)},svg)});
 el('line',{class:'ax',x1:X(0),x2:X(0),y1:pad.t,y2:H-pad.b},svg);
 const lab=(x,y,t,a)=>{const e=el('text',{class:'tt',x:x,y:y,'text-anchor':a},svg);e.textContent=t};
 lab(W-pad.r-4,pad.t+12,I.q1,'end');lab(pad.l+4,pad.t+12,I.q2,'start');lab(pad.l+4,H-pad.b-6,I.q3,'start');lab(W-pad.r-4,H-pad.b-6,I.q4,'end');
 const xt=el('text',{class:'tt',x:(W)/2,y:H-6,'text-anchor':'middle'},svg);xt.textContent=I.qx;
 const rd=document.createElement('div');rd.className='pc-rd';rd.textContent=I.qhint;host.insertBefore(rd,svg);
 pts.forEach(t=>{const r=Math.max(11,Math.min(26,(t.q.r==null?0:t.q.r)*0.42+9));
  const g=el('g',{class:'q-bub',tabindex:0,role:'button','aria-label':t.sym},svg);
  el('circle',{cx:X(t.q.x),cy:Y(t.q.y),r:r,fill:'var(--status-'+t.sc+')','fill-opacity':.28,stroke:'var(--status-'+t.sc+')','stroke-width':2},g);
  const tx=el('text',{class:'q-lb',x:X(t.q.x),y:Y(t.q.y)+4,'text-anchor':'middle'},g);tx.textContent=t.sym;
  const show=()=>{rd.textContent=t.sym+' · '+I.qx+' '+sg(t.q.x,1)+'% · '+I.qy+' '+sg(t.q.y,1)+'% · '+I.qr+' '+(t.q.r==null?I.na:nf(t.q.r,1)+'%')+' · '+t.sl};
  g.addEventListener('pointerenter',show);g.addEventListener('focus',show);
  const go=()=>{show();openRow(t.sym,true)};g.addEventListener('click',go);g.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();go()}})});
 if(miss.length){const p=document.createElement('p');p.className='tnote';p.textContent=I.qmiss+miss.map(t=>t.sym).join('、');host.appendChild(p)}
}
/* ---------- 总览渲染 ---------- */
function paint(){
 const host=document.getElementById('pc-main');
 root.querySelectorAll('[data-pc-tab]').forEach(b=>b.classList.toggle('on',b.dataset.pcTab===st.tab));
 root.querySelectorAll('[data-pc-scale]').forEach(b=>b.classList.toggle('on',b.dataset.pcScale===st.scale));
 root.querySelectorAll('[data-pc-view]').forEach(b=>b.classList.toggle('on',b.dataset.pcView===st.view));
 document.getElementById('pc-scalewrap').hidden=!(st.view==='line'&&st.tab==='buy');
 document.getElementById('pc-tabwrap').hidden=st.view!=='line';
 if(st.view==='quad'){quad(host);return}
 if(st.tab==='lau'){host.innerHTML='<p class="tnote" style="margin:14px 0">'+I.lau+'</p>';return}
 const ss=[],miss=[];
 TK.forEach((t,i)=>{let v=st.tab==='mom'?t.mom:(t.rule&&t.rule.some(x=>x!=null)?(st.scale==='a'?t.rule.map(x=>x==null?null:x*365):t.rule):null);
  if(!v||!v.some(x=>x!=null)){miss.push(t.sym);return}ss.push({n:t.sym,c:COL(i),v:v,w:2})});
 const spec=st.tab==='mom'?{dates:D.dates,series:ss,ref:1,refLabel:I.ref,fy:v=>v.toFixed(2)+'x',fr:v=>v.toFixed(2)+'x'}
  :{dates:D.dates,series:ss,zero:true,fy:v=>v.toFixed(st.scale==='a'?0:3)+'%',fr:v=>v.toFixed(st.scale==='a'?1:3)+'%'};
 lineChart(host,spec);
 if(miss.length){const p=document.createElement('p');p.className='tnote';p.textContent=I.miss+miss.join('、');host.appendChild(p)}
}
root.addEventListener('click',e=>{const b=e.target.closest('[data-pc-tab],[data-pc-scale],[data-pc-view]');if(!b||!root.contains(b))return;
 if(b.dataset.pcTab)st.tab=b.dataset.pcTab;if(b.dataset.pcScale)st.scale=b.dataset.pcScale;if(b.dataset.pcView)st.view=b.dataset.pcView;paint()});
/* ---------- 矩阵表：排序 + 展开 ---------- */
const tb=root.querySelector('table.pct tbody');
function pair(r){return r.nextElementSibling&&r.nextElementSibling.classList.contains('pcd')?r.nextElementSibling:null}
let sc={col:'rule7',dir:1};
root.querySelectorAll('th [data-pc-sort]').forEach(b=>b.addEventListener('click',()=>{const c=b.dataset.pcSort;sc=sc.col===c?{col:c,dir:-sc.dir}:{col:c,dir:1};
 const rows=[...tb.querySelectorAll('tr.pcr')];rows.sort((a,b)=>{const x=a.dataset['s'+c],y=b.dataset['s'+c];const xn=x===''||x==null,yn=y===''||y==null;if(xn&&yn)return 0;if(xn)return 1;if(yn)return -1;
  return c==='sym'?sc.dir*-1*String(x).localeCompare(String(y)):sc.dir*(parseFloat(y)-parseFloat(x))});
 rows.forEach(r=>{tb.appendChild(r);const p=pair(r);if(p)tb.appendChild(p)});
 root.querySelectorAll('th [data-pc-sort] .ar').forEach(a=>a.textContent='');b.querySelector('.ar').textContent=sc.dir===1?'↓':'↑';
 document.getElementById('pc-sortnow').textContent=b.dataset.lab+' '+(sc.dir===1?'↓':'↑')}));
function bars(host,t){
 host.innerHTML='';const W=host.clientWidth||600,H=W<560?250:300,pad={l:42,r:48,t:8,b:22},n=t.d.length;
 const lg=document.createElement('div');lg.className='pc-lg';lg.innerHTML='<span><i style="background:var(--chart-3)"></i>'+I.bpx+'</span><span><i style="background:transparent;border:1.5px solid var(--chart-1)"></i>'+I.brule+'</span><span><i style="background:var(--chart-2)"></i>'+I.bexe+'</span>';host.appendChild(lg);
 const rd=document.createElement('div');rd.className='pc-rd';rd.textContent=I.hover;host.appendChild(rd);
 const svg=el('svg',{viewBox:'0 0 '+W+' '+H,height:H},null);host.appendChild(svg);
 const pv=t.px.filter(x=>x!=null),plo=Math.min(...pv,100)*.98,phi=Math.max(...pv,100)*1.02;
 const bv=t.rule.concat(t.exe).filter(x=>x!=null),bhi=(bv.length?Math.max(...bv):1)*1.15||1;
 const X=i=>pad.l+(W-pad.l-pad.r)*(i+.5)/n,YL=v=>pad.t+(H-pad.t-pad.b)*(1-(v-plo)/(phi-plo)),YR=v=>pad.t+(H-pad.t-pad.b)*(1-v/bhi);
 niceTicks(plo,phi,4).forEach(v=>{if(v<plo||v>phi)return;el('line',{class:'g',x1:pad.l,x2:W-pad.r,y1:YL(v),y2:YL(v)},svg);const e=el('text',{class:'tk',x:pad.l-6,y:YL(v)+4,'text-anchor':'end'},svg);e.textContent=Math.round(v)});
 niceTicks(0,bhi,4).forEach(v=>{if(v>bhi)return;const e=el('text',{class:'tk',x:W-pad.r+6,y:YR(v)+4},svg);e.textContent=v.toFixed(bhi<.5?3:2)+'%'});
 if(t.zone){const a=n-7;el('rect',{x:pad.l+(W-pad.l-pad.r)*a/n,y:pad.t,width:(W-pad.l-pad.r)*7/n,height:H-pad.t-pad.b,fill:'var(--status-alert-bg)'},svg);const z=el('text',{class:'tt',x:pad.l+(W-pad.l-pad.r)*a/n+4,y:pad.t+12},svg);z.textContent=I.zone}
 const bw=(W-pad.l-pad.r)/n*.62;
 t.rule.forEach((v,i)=>{if(v==null)return;el('rect',{x:X(i)-bw/2,y:YR(v),width:bw,height:Math.max(0,YR(0)-YR(v)),fill:'var(--chart-1)','fill-opacity':.14,stroke:'var(--chart-1)','stroke-width':1.2},svg)});
 t.exe.forEach((v,i)=>{if(v==null)return;el('rect',{x:X(i)-bw/2+bw*.18,y:YR(v),width:bw*.64,height:Math.max(0,YR(0)-YR(v)),fill:'var(--chart-2)'},svg)});
 let d='',on=false;t.px.forEach((v,i)=>{if(v==null){on=false;return}d+=(on?'L':'M')+X(i).toFixed(1)+' '+YL(v).toFixed(1);on=true});el('path',{d:d,fill:'none',stroke:'var(--chart-3)','stroke-width':2.4,'stroke-linejoin':'round'},svg);
 [0,Math.floor((n-1)/2),n-1].forEach((i,k)=>{const e=el('text',{class:'tk',x:X(i),y:H-4,'text-anchor':k===0?'start':k===2?'end':'middle'},svg);e.textContent=dlab(t.d[i])});
 const cx=el('line',{y1:pad.t,y2:H-pad.b,stroke:'var(--chart-axis)',visibility:'hidden'},svg);
 function at(e){const r=svg.getBoundingClientRect(),x=(e.clientX-r.left)/r.width*W;let i=Math.round((x-pad.l)/(W-pad.l-pad.r)*n-.5);i=Math.max(0,Math.min(n-1,i));cx.setAttribute('x1',X(i));cx.setAttribute('x2',X(i));cx.setAttribute('visibility','visible');
  rd.textContent=dlab(t.d[i])+'  ·  '+I.bpx+' '+nf(t.px[i],1)+'  ·  '+I.brule+' '+(t.rule[i]==null?I.na:t.rule[i].toFixed(4)+'%')+'  ·  '+I.bexe+' '+(t.exe[i]==null?I.na:t.exe[i].toFixed(4)+'%')}
 svg.addEventListener('pointermove',at);svg.addEventListener('pointerdown',at);
}
function openRow(sym,scroll){const r=tb.querySelector('tr.pcr[data-sym="'+sym+'"]');if(!r)return;toggle(r,true);if(scroll)r.scrollIntoView({behavior:'smooth',block:'center'})}
function toggle(r,force){const p=pair(r),open=force!=null?force:r.getAttribute('aria-expanded')!=='true';r.setAttribute('aria-expanded',open);if(!p)return;p.hidden=!open;
 if(open){const t=TK.find(x=>x.sym===r.dataset.sym);const h=p.querySelector('.pc-bars');if(t&&h&&!h.dataset.done){h.dataset.done=1;bars(h,t)}}}
tb.querySelectorAll('tr.pcr').forEach(r=>{r.addEventListener('click',e=>{if(e.target.closest('a'))return;toggle(r)});r.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();toggle(r)}})});
let rt;window.addEventListener('resize',()=>{clearTimeout(rt);rt=setTimeout(()=>{paint();tb.querySelectorAll('tr.pcd:not([hidden]) .pc-bars').forEach(h=>{const t=TK.find(x=>x.sym===h.closest('tr').previousElementSibling.dataset.sym);if(t)bars(h,t)})},150)});
paint();
})();</script>"""


def _fmt(v, dp=2, sign=False, suf=""):
    if v is None:
        return None
    s = f"{v:+.{dp}f}" if sign else f"{v:.{dp}f}"
    return s + suf


def render(rows, T, esc, f_usd, info_btn, date_str, lang):
    """rows = [{"slug","sym","name","chain","m":compute(...),"mc","px","bsrc"}]，已按默认排序。返回整段 HTML（h2 + 总览卡 + 矩阵表 + 弹窗 + 脚本）。"""
    if not rows:
        return ""
    NA = f'<span class="pc-na">{T("待接入", "Pending")}</span>'
    ds = rows[0]["m"]["d"]
    toks, trs = [], []
    for k, r in enumerate(rows):
        m = r["m"]
        stc, szh, sen, scol = m["status"]
        sl = T(szh, sen)
        ex = "".join(f" + {T(a, b)}" for a, b in m["extra"])
        sl_full = sl + ex
        # 单币 JSON
        q = None
        if m["price7d"] is not None and m["M"] is not None:
            q = {"x": round((m["M"] - 1) * 100, 2), "y": round(m["price7d"], 2), "r": (round(m["annual_exec"], 2) if m["annual_exec"] is not None else None)}
        rr = lambda xs, dp: [None if x is None else round(x, dp) for x in xs]  # noqa: E731
        toks.append({"sym": r["sym"], "sc": scol, "sl": sl_full, "q": q, "rule": rr(m["rule"], 5), "exe": rr(m["exe"], 5), "mom": rr(m["mom"], 3),
                     "px": rr(m["px"], 2), "d": m["d"], "zone": stc == "P1"})
        # 主行
        cap = m["capture"]
        cap_txt = (f'{cap[0] * 100:.0f}%<span class="pc-chain">{T("按协议收入", "of protocol revenue") if cap[1] == "rev" else T("按总手续费", "of total fees")}</span>' if cap else NA)
        if r["slug"] == "pons-v2":
            cap_txt = f'24%<span class="pc-chain">{T("按总手续费 · 80% 按协议收入", "of fees · 80% of protocol revenue")}</span>'
        rule7 = _fmt(m["rule7"], 3, suf="%")
        ar = _fmt(m["rule_annual"], 1, suf="%")
        ae = _fmt(m["annual_exec"], 1, suf="%")
        yld = (f'{ar or NA} / <b>{ae or NA}</b>')
        E = (f'<b>{m["E"] * 100:.0f}%</b>' if m["E"] is not None else NA)
        if m["E"] is None and m["quality"] == "unknown" and m["annual_exec"] is not None:
            E = f'<span class="pc-na">{T("未知", "unknown")}</span>'
        mom = (f'<b>{m["M"]:.2f}</b>' if m["M"] is not None else NA)
        lp = _fmt(m["lpmc"], 1, suf="%") or NA
        oi = T("无合约", "no perp") if m["perp"] == "none" else NA
        status = f'<span class="pc-st st-{scol}">{esc(sl)}</span>' + (f'<span class="pc-ex">{esc(ex[3:].replace(" + ", " · "))}</span>' if ex else "")
        sk = lambda v: "" if v is None else f"{v:.6g}"  # noqa: E731
        trs.append(
            f'<tr class="pcr" tabindex="0" role="button" aria-expanded="false" data-sym="{esc(r["sym"])}" data-ssym="{esc(r["sym"])}" data-srule7="{sk(m["rule7"])}" data-scap="{sk(cap[0] if cap else None)}" '
            f'data-sexec="{sk(m["annual_exec"])}" data-sefr="{sk(m["E"])}" data-smom="{sk(m["M"])}" data-slp="{sk(m["lpmc"])}">'
            f'<td class="l"><span class="pc-car">▸</span> <b>{esc(r["sym"])}</b><span class="pc-chain">{esc(r["chain"])}</span></td>'
            f'<td class="lo">{cap_txt}</td><td><b>{rule7 or NA}</b></td><td class="lo">{yld}</td><td>{E}</td><td class="lom">{mom}</td>'
            f'<td class="lo">{lp}<span class="pc-chain">{T("持币人", "holders")} {NA}</span></td><td class="l">{status}</td></tr>')
        # 展开行
        rl = RULES.get(r["slug"]) or {}
        ql = Q_LABEL.get(m["quality"] or "", ("—", "—"))
        banner = f'<span class="pc-st st-{scol}">{esc(sl_full)}</span>'
        qchip = f'<span class="pc-st st-neutral">{T("数据口径", "Basis")}：{T(*ql)}</span>' if m["quality"] else ""
        ins = insight(r, m, T)
        e_txt = (f'{m["E"] * 100:.0f}%' if m["E"] is not None else (T("未知", "unknown") if m["quality"] == "unknown" else T("待接入", "pending")))
        c1 = (f'<div class="r"><span>{T("30 日理论年化", "30d rule annualized")}</span><b>{ar or T("待接入", "pending")}</b></div>'
              f'<div class="r"><span>{T("30 日实付年化", "30d executed annualized")}</span><b>{ae or T("待接入", "pending")}</b></div>'
              f'<div class="r"><span>{T("兑现率 E", "Fulfillment E")}</span><b>{e_txt}</b></div>')
        c2 = (f'<div class="r"><span>{T("业务动量 F7 / F28", "Momentum F7 / F28")}</span><b>{f"{m["M"]:.2f}" if m["M"] is not None else T("待接入", "pending")}</b></div>'
              f'<div class="r"><span>{T("理论回购 7 日环比", "Rule buyback 7d chg")}</span><b>{_fmt(m["rule7chg"], 1, True, "%") or T("待接入", "pending")}</b></div>'
              f'<div class="r"><span>{T("持币人捕获率", "Holder capture")}</span><b>{f"{cap[0] * 100:.0f}%" if cap else T("待接入", "pending")}</b></div>')
        c3 = (f'<div class="r"><span>{T("近 7 日币价", "Price 7d")}</span><b>{_fmt(m["price7d"], 1, True, "%") or T("待接入", "pending")}</b></div>'
              f'<div class="r"><span>{T("距 20 日均线", "vs 20d MA")}</span><b>{_fmt(m["ma20dev"], 1, True, "%") or T("待接入", "pending")}</b></div>'
              f'<div class="r"><span>{T(f"距站内日线最高（{m.get("ath_days", 0)} 天）", f"vs high in daily bars ({m.get("ath_days", 0)}d)")}</span><b>{_fmt(m["ath_dd"], 1, True, "%") or T("待接入", "pending")}</b></div>')
        c4 = (f'<div class="r"><span>LP / MC</span><b>{lp}</b></div>'
              f'<div class="r"><span>{T("永续 OI / MC", "Perp OI / MC")}</span><b>{oi}</b></div>'
              f'<div class="r"><span>{T("持币人数", "Holders")}</span><b>{T("待接入", "pending")}</b></div>'
              f'<div class="r"><span>{T("执行机制", "Execution")}</span><b style="font-family:var(--sans);font-size:12px">{esc(T(rl.get("mode_zh", "待接入"), rl.get("mode_en", "Pending")))}</b></div>')
        trs.append(
            f'<tr class="pcd" hidden><td colspan="8"><div class="pc-dh"><b>{esc(r["sym"])}</b><span class="pc-chain" style="display:inline">{esc(r["name"])} · {esc(r["chain"])}</span>{banner}{qchip}</div>'
            f'<p class="pc-ins">{esc(ins)}</p><div class="pc-bars"></div>'
            f'<div class="pc-g4"><div class="pc-c"><h4>{T("理论 vs 实付", "Rule vs executed")}</h4>{c1}</div><div class="pc-c"><h4>{T("动量与捕获率", "Momentum & capture")}</h4>{c2}</div>'
            f'<div class="pc-c"><h4>{T("盘面位置", "Price position")}</h4>{c3}</div><div class="pc-c"><h4>{T("风险底线", "Risk floor")}</h4>{c4}</div></div>'
            f'<p class="pc-note">{T("规则：", "Rule: ")}{esc(T(rl.get("zh", "该币还没有回购规则，理论回购待接入"), rl.get("en", "No buyback rule on file yet; rule-based readings are pending")))} '
            f'{esc(T(rl.get("q_zh", ""), rl.get("q_en", "")))} · {T("实付来源", "Executed source")}：{esc(r["bsrc"] or T("待接入", "pending"))}'
            f' · <a href="{"/en" if lang == "en" else ""}/launchpad/platforms/{esc(r["slug"])}/">{T("平台页 →", "platform page →")}</a></p></td></tr>')
    I = {"hover": T("悬停 / 点按看读数", "Hover or tap for values"), "na": T("待接入", "pending"), "ref": T("动量 1.0 = 近 7 日和近 28 日一样热", "1.0 = last 7d as busy as last 28d"),
         "miss": T("待接入：", "Pending: "), "lau": T("单位市值日有效发币数：站内目前只有当日 / 7 日毛发币数（还没过滤有效发币），没有逐日序列，待接入。", "Valid launches per $M market cap: only gross 1d / 7d launch counts exist on the site (no validity filter, no daily series) — pending."),
         "qx": T("动量（近 7 日 vs 28 日手续费）", "Momentum (7d vs 28d fees)"), "qy": T("近 7 日币价", "7d price"), "qr": T("30 日实付年化", "30d executed yield"),
         "q1": T("基本面和币价都在走强", "Both strengthening"), "q2": T("币价涨、基本面没跟", "Price up, fundamentals not"), "q3": T("两边都在走弱", "Both weakening"), "q4": T("基本面走强、币价没动", "Fundamentals up, price flat"),
         "qlegend": T('颜色 = 状态标签 · 气泡大小 = 30 日实付回购年化 · 横轴 = (动量 − 1) × 100% · 纵轴 = 近 7 日币价涨跌', 'Color = status · size = 30d executed yield · x = (momentum − 1) × 100% · y = 7d price change'),
         "qnone": T("四个象限需要同时有币价和手续费动量，目前没有可画的币。", "Quadrants need both price and fee momentum; nothing to plot yet."), "qhint": T("点任意气泡，在下方矩阵表里展开该币", "Click a bubble to expand that token in the table below"),
         "qmiss": T("没画出来（缺币价或动量，待接入）：", "Not plotted (missing price or momentum): "),
         "bpx": T("币价指数（窗口首日 = 100）", "Price index (first day = 100)"), "brule": T("理论应回购 / 市值 %（日）", "Rule buyback / mkt cap %/day"), "bexe": T("实付回购 / 市值 %（日）", "Executed buyback / mkt cap %/day"),
         "zone": T("近 7 日 · 币价窗口", "Last 7d · price window")}
    payload = {"dates": ds, "toks": toks, "i": I}
    jd = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    sort_cols = [("sym", T("代币 / 公链", "Token / chain"), ""), ("cap", T("持币人捕获率", "Holder capture"), "lo"), ("rule7", T("单位市值日理论回购", "Rule buyback / mkt cap (day)"), ""),
                 ("exec", T("30 日 理论 / 实付年化", "30d rule / executed annualized"), "lo"), ("efr", T("兑现率 E", "Fulfillment E"), ""), ("mom", T("动量 F7/F28", "Momentum F7/F28"), "lom"),
                 ("lp", T("LP/MC · 持币人", "LP/MC · holders"), "lo")]
    ths = "".join(f'<th class="{"l " if i == 0 else ""}{c}"><button type="button" data-pc-sort="{k}" data-lab="{esc(lb)}">{lb}<span class="ar">{"↓" if k == "rule7" else ""}</span></button></th>' for i, (k, lb, c) in enumerate(sort_cols))
    ths += f'<th class="l">{T("综合状态", "Status")}</th>'
    names = "、".join(r["sym"] for r in rows)
    rule_rows = "".join(
        f'<tr><td class="l"><b>{esc(r["sym"])}</b></td><td class="l">{esc(T(RULES[r["slug"]]["zh"], RULES[r["slug"]]["en"]))}</td><td>{esc(T(RULES[r["slug"]]["cap_zh"], RULES[r["slug"]]["cap_en"]))}</td>'
        f'<td class="l">{esc(T(RULES[r["slug"]]["mode_zh"], RULES[r["slug"]]["mode_en"]))}<br><span class="muted">{esc(T(RULES[r["slug"]]["q_zh"], RULES[r["slug"]]["q_en"]))}</span></td><td>{T(*Q_LABEL[RULES[r["slug"]]["quality"]])}</td></tr>'
        if r["slug"] in RULES else f'<tr><td class="l"><b>{esc(r["sym"])}</b></td><td class="l muted" colspan="4">{T("还没有回购规则，理论回购类读数待接入", "No buyback rule on file; rule-based readings pending")}</td></tr>' for r in rows)
    dlg = (f'<dialog class="uc-dlg" id="dlg-pcmp" aria-labelledby="dlg-pcmp-t"><div class="dh"><h3 id="dlg-pcmp-t">{T("公式、规则与数据口径", "Formulas, rules and data basis")}</h3><button type="button" data-close aria-label="{T("关闭", "Close")}">×</button></div><div class="db">'
           f'<p><b>{T("理论 vs 实付", "Rule vs executed")}</b>：{T("理论应回购（rule）= 官方规则算出的应该回购多少；实付（executed）= 链上销毁或平台披露的实际回购。两者分开，缺数写「待接入」，不当 0。", "Rule = what the published rules say should be bought back; executed = actual on-chain burns or platform-disclosed buybacks. Kept apart; missing data shows Pending, never 0.")}</p>'
           f'<ul style="line-height:1.8;padding-left:18px"><li>{T("日理论应回购额 = 日总手续费（或协议收入）× 持币人捕获率", "Daily rule buyback = daily fees (or protocol revenue) × holder capture rate")}</li>'
           f'<li>{T("单位市值日理论回购 % = 日理论应回购额 ÷ 当前流通市值 × 100%（分母用当前市值，币价涨跌不稀释手续费这条线）", "Rule buyback % per day = daily rule buyback ÷ current circulating market cap × 100% (current cap as denominator, so price moves do not dilute the fee line)")}</li>'
           f'<li>{T("理论年化 % = 日值 × 365；实付年化只用有数的日子平均后 × 365", "Annualized % = daily × 365; executed uses only days with data")}</li>'
           f'<li>{T("兑现率 E = 30 日实付 ÷ 30 日理论（两边都有数的日子，至少 10 天；口径未知的币不算）", "E = 30d executed ÷ 30d rule (days with both; at least 10; not computed when basis is unknown)")}</li>'
           f'<li>{T("动量 F7/F28 = 近 7 日日均手续费 ÷ 近 28 日日均手续费；1.0 = 一样热", "Momentum = 7d avg fees ÷ 28d avg fees; 1.0 = same pace")}</li></ul>'
           f'<div class="tw"><table><thead><tr><th class="l">{T("代币", "Token")}</th><th class="l">{T("官方回购规则", "Rule")}</th><th>{T("捕获率", "Capture")}</th><th class="l">{T("执行与口径", "Execution & basis")}</th><th>{T("口径等级", "Basis")}</th></tr></thead><tbody>{rule_rows}</tbody></table></div>'
           f'<p style="margin-top:12px"><b>{T("缺数怎么处理", "Missing data")}</b>：{T("持币人数、永续 OI/MC 还没接数据源，显示「待接入」，不参与排序和状态判定；还没上永续合约的币写「无合约」。LP/MC = DexScreener 最深池流动性 ÷ 市值。", "Holder count and perp OI/MC have no source yet: shown as Pending, left out of sorting and status. Tokens with no perp show “no perp”. LP/MC = DexScreener deepest pool liquidity ÷ market cap.")}</p>'
           f'<p><b>{T("综合状态（按优先级，先中先停）", "Status (by priority, first match wins)")}</b></p><ol style="line-height:1.8;padding-left:18px">'
           f'<li>{T("资料不足：缺近 7 日币价、动量或理论回购环比", "Not enough data: missing 7d price, momentum or rule-buyback change")}</li>'
           f'<li>{T("空拉盘预警：近 7 日币价 ≥ +15%，且动量 < 0.95 或理论回购环比 ≤ 0；兑现率 < 50% 追加「兑现缺口」，OI/MC ≥ 60% 追加「高杠杆」", "Price-led pump: 7d price ≥ +15% and (momentum < 0.95 or rule-buyback change ≤ 0); + fulfillment gap if E < 50%, + high leverage if OI/MC ≥ 60%")}</li>'
           f'<li>{T("兑现率缺口：口径可核验且 E < 40%", "Fulfillment gap: verified basis and E < 40%")}</li>'
           f'<li>{T("基本面先行：动量 ≥ 1.10、理论回购环比 ≥ +10%、近 7 日币价 ≤ +5%", "Fundamentals first: momentum ≥ 1.10, rule-buyback change ≥ +10%, 7d price ≤ +5%")}</li>'
           f'<li>{T("趋势共振：动量 ≥ 1.15 且近 7 日币价 ≥ +10%；持币人 < 2 万追加「筹码偏集中」，乖离 > +25% 追加「短线乖离大」", "Trend aligned: momentum ≥ 1.15 and 7d price ≥ +10%; + concentrated holders if < 20k, + stretched if > +25% vs 20d MA")}</li>'
           f'<li>{T("稳健基准：30 日实付年化 ≥ 15%、E ≥ 85%、动量 0.90–1.15", "Steady benchmark: 30d executed yield ≥ 15%, E ≥ 85%, momentum 0.90–1.15")}</li>'
           f'<li>{T("震荡 / 冰点：以上都不满足", "Range-bound / quiet: none of the above")}</li></ol>'
           f'<p class="tnote">{T("只描述位置和状态，不是买卖建议。阈值是初值，没做过回测。", "A description of position and state, not advice. Thresholds are initial values, not backtested.")}</p></div></dialog>')
    head = (f'<h2 id="buyback">{T("平台币回购对比", "Platform-token buyback comparison")} <span class="sub">{T(f"趋势图前 12 名里自家有币的 {len(rows)} 个：{names}", f"own-token platforms among the top 12 in the trend chart: {len(rows)} — {names}")}</span> '
            f'<button type="button" class="info" data-dlg="dlg-pcmp" aria-label="{T("公式与规则", "Formulas and rules")}">i</button></h2>')
    tabs = "".join(f'<button type="button" class="pill{" on" if i == 0 else ""}" data-pc-tab="{k}">{lb}</button>' for i, (k, lb) in enumerate(
        [("buy", T("单位市值日理论回购", "Rule buyback / mkt cap")), ("mom", T("业务动量 F7/F28", "Momentum F7/F28")), ("lau", T("日有效发币数 / 市值", "Valid launches / mkt cap"))]))
    card = (f'<div class="card" style="padding:14px 18px"><div class="pc-bar"><span class="pc-seg" id="pc-tabwrap">{tabs}</span>'
            f'<span class="pc-seg" id="pc-scalewrap"><button type="button" class="pill on" data-pc-scale="d">{T("日化 %", "Daily %")}</button><button type="button" class="pill" data-pc-scale="a">{T("年化 %", "Annualized %")}</button></span>'
            f'<span class="pc-seg" style="margin-left:auto"><button type="button" class="pill on" data-pc-view="line">{T("30 日趋势", "30d trend")}</button><button type="button" class="pill" data-pc-view="quad">{T("四象限", "Quadrants")}</button></span></div>'
            f'<div id="pc-main"></div></div>')
    tbl = (f'<div class="tw" style="margin-top:12px"><table class="pct"><thead><tr>{ths}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>'
           f'<p class="tnote">{T("点列头排序（当前：", "Click a header to sort (now: ")}<span id="pc-sortnow">{T("单位市值日理论回购", "Rule buyback / mkt cap")} ↓</span>{T("）· 点任意一行展开该币 30 日对照图。理论回购用近 7 日均，实付来自链上销毁或平台披露（DefiLlama），口径见 ⓘ。数据截至 ", ") · click a row to expand its 30-day chart. Rule buyback is a 7-day average; executed comes from on-chain burns or platform disclosure (DefiLlama), see ⓘ. Data as of ")}{date_str}{T("（UTC 完整日）。只描述，不是买卖建议。", " (UTC). Description only, not advice.")}</p>')
    return (f'<div class="pcmp" id="pcmp">{CSS}{head}{card}{tbl}{dlg}<script type="application/json" id="pcmp-data">{jd}</script>{JS}</div>')


def insight(r, m, T):
    """一句话解读：只描述读数，不给建议。"""
    sym = r["sym"]
    p, M, c7, E = m["price7d"], m["M"], m["rule7chg"], m["E"]
    code = m["status"][0]
    if code == "P0":
        return T(f"{sym} 缺近 7 日币价、手续费动量或理论回购环比中的至少一项，暂不给状态判断。", f"{sym} lacks at least one of 7d price, fee momentum or rule-buyback change, so no status is given.")
    base = T(f"近 7 日币价 {p:+.1f}%，手续费动量 {M:.2f}，理论回购近 7 日环比 {c7:+.1f}%。", f"7d price {p:+.1f}%, fee momentum {M:.2f}, rule buyback 7d change {c7:+.1f}%.")
    tail = {
        "P1": T("币价在涨，但手续费和理论回购没有同步走强：价格走在基本面前面。", "Price is rising while fees and rule buyback are not keeping up: price is ahead of fundamentals."),
        "P2": T(f"平台有收入，但 30 日实付只有理论回购的 {E * 100:.0f}%。" if E is not None else "", f"The platform earns fees but executed buyback is only {E * 100:.0f}% of the rule amount." if E is not None else ""),
        "P3": T("手续费和理论回购在升温，币价还没动。", "Fees and rule buyback are heating up while price has not moved."),
        "P4": T("手续费动量和币价同步走强。", "Fee momentum and price are strengthening together."),
        "P5": T("实付回购年化高、兑现率高、动量平稳：现金流型的基准。", "High executed yield, high fulfillment, steady momentum: a cash-flow benchmark."),
        "P6": T("没有触发任何一档状态，动量在 1.0 附近或更低。", "No status condition is met; momentum is around or below 1.0."),
    }[code]
    est = T("（捕获率为估算占位）", " (capture rate is a placeholder)") if m["quality"] == "estimated" else ""
    return base + tail + est
