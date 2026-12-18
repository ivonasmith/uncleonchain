/* HYPE 单币监控页（/core/hype/，V2.2）：读 /data/leaders/hype/page.json（core/leaders/hype/hype_daily.py 产出）。
   公开研究页：只给模型状态、读数和过程记录，不含操作指令（部署包合规清单 + docs/表达规范.md）。
   下沿硬约束：gate.floor_render === false 时，任何位置都不把 $13.09 画成地板线，只在 ⓘ 里说明「待审计」。 */
(function(){
'use strict';
const root=document.getElementById('hype'); if(!root)return;
const EN=(document.documentElement.lang||'').startsWith('en'), L=(zh,en)=>EN?en:zh, U=p=>(EN?'/en':'')+p;
const TZ=EN?'America/New_York':'Asia/Singapore', TZN=EN?'ET':'新加坡时间';
const esc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const nz=x=>x!==null&&x!==undefined&&!Number.isNaN(x);
const f2=(x,d=2)=>nz(x)?Number(x).toFixed(d):'—';
const fpx=x=>nz(x)?'$'+Number(x).toFixed(2):'—';
const fpc=(x,d=2)=>nz(x)?(x>0?'+':'')+Number(x).toFixed(d)+'%':'—';
const fm=x=>nz(x)?'$'+(Math.abs(x)>=1e9?(x/1e9).toFixed(2)+'B':Math.abs(x)>=1e6?(x/1e6).toFixed(2)+'M':Math.abs(x)>=1e3?(x/1e3).toFixed(1)+'K':x.toFixed(0)):'—';
const tfmt=iso=>{try{return new Intl.DateTimeFormat(EN?'en-US':'zh-CN',{timeZone:TZ,month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}).format(new Date(iso))+' '+TZN}catch(e){return iso||'—'}};
const info=(t,l)=>`<button type="button" class="info" data-tip="${esc(t)}" aria-label="${esc(l||L('白话说明','Plain-language note'))}">!</button>`;
const tag=(t,c)=>`<span class="hy-tag ${c||''}">${esc(t)}</span>`;
const staleTag=(s,asof)=>s?tag(L('沿用 ','As of ')+(asof?String(asof).slice(5,10):'—'),'stale'):'';
let P=null, VIEW='price', WIN='90', FXK='hype_btc', SLP=null, OPEN=null, SHOW={ath:1,track_a:1,cf_bull:1,dd_band:1,cf_base:1};

/* ---------- 文案 ---------- */
const RZ={R1:['份额与费率','Share & fees'],R2:['AF 与 AQAv2','AF & AQAv2'],R3:['桥 / HLP / 治理','Bridge / HLP / governance'],R4:['解锁与非日历转移','Unlocks & off-calendar moves'],R5:['美国监管与合规','US regulation']};
const RSUM={
 R1:['HIP-3 Growth Mode 造成 29.65pp 量价剪刀差；A1/A2 逐笔分桶待补','HIP-3 Growth Mode creates a 29.65pp volume-vs-fee gap; A1/A2 per-trade split pending'],
 R2:['已归档 4,971 条账本 0 外流，AQAv2 连 3 期实到账','4,971 archived ledger entries with zero outflows; AQAv2 received three periods in a row'],
 R3:['Foundation 5 节点占 47.80% > 33.3%；桥暂停位与分轨负债待补','Foundation’s 5 nodes hold 47.80% > 33.3%; bridge pause flag and per-asset liabilities pending'],
 R4:['11/12 月实领极低（18万/6万），但 10 月出现 3.75M 非日历解质押且性质 unknown','Nov/Dec actual claims very low (180k/60k), but a 3.75M off-calendar unstake in October is unclassified'],
 R5:['Fidelity FHYP S-1（12-04）未生效；ICE × trade[XYZ] 审批待定且费流回流 unknown','Fidelity FHYP S-1 (Dec 4) not effective; ICE × trade[XYZ] pending, fee flow to AF unknown']};
const LIGHT={GREEN:[L('绿','Green'),'GREEN'],YELLOW:[L('黄','Yellow'),'YELLOW'],YELLOW_UNVERIFIED:[L('黄 · 证据不足','Yellow · thin evidence'),'YELLOW'],RED:[L('红','Red'),'RED']};
const STATE={CONTRACTION:L('收缩','Contraction'),NEUTRAL:L('中性','Neutral'),EXPANSION:L('扩张','Expansion')};
const MSTATE={ABOVE_BULL_SCENARIO:L('高于牛档情景','Above the bull case'),BETWEEN_BASE_AND_BULL:L('介于基档与牛档之间','Between base and bull'),BETWEEN_BEAR_AND_BASE:L('介于熊档与基档之间','Between bear and base'),AT_OR_BELOW_BEAR_SCENARIO:L('处在熊档情景或以下','At or below the bear case')};
const SRC=[['Hyperliquid Docs · Bridge2','https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/bridge2'],['Hyperliquid Docs · Fees','https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees'],['Bridge2.sol','https://github.com/hyperliquid-dex/contracts/blob/master/Bridge2.sol'],['L2BEAT · Hyperliquid','https://l2beat.com/bridges/projects/hyperliquid'],['SEC · Fidelity FHYP S-1','https://www.sec.gov/Archives/edgar/data/0002166612/000119312526488243/d158538ds1.htm'],['ICE × trade[XYZ]','https://ir.theice.com/press/news-details/2026/Intercontinental-Exchange-and-TradeXYZ-to-Bring-Hyperliquid-Based-Perpetual-Markets-Onshore/default.aspx'],['The Block · ETFs','https://www.theblock.co/etfs/hyperliquid']];

const price=()=>P.live.price_usd;
const lvl=id=>P.ruler.find(r=>r.id===id);

/* ---------- 顶部：切换胶囊 + 上游宏观 ---------- */
function head(){
  const u=P.upstream||{};
  const macro=u.stale?`<b>${L('上游 BTC 宏观数据过期，待同步','Upstream BTC macro data stale — awaiting sync')}</b>${u.as_of?` <span class="hy-sub">${L('读数日 ','as of ')}${esc(u.as_of)}</span>`:''}`:`<b>${esc(u.label||'—')}</b>${u.btc_proxy_state?tag(L('代理状态 ','Proxy ')+STATE[u.btc_proxy_state]):''}${u.as_of?` <span class="hy-sub">${L('BTC 日线 ','BTC daily ')}${esc(u.as_of)}</span>`:''}`;
  return `<a class="hy-back" href="${U('/core/')}#leaders">← ${L('核心标的','Core assets')}</a><nav class="hy-chips" aria-label="${L('单币切换','Asset switcher')}"><a class="hy-chip" href="${U('/core/')}#leaders/SOL">SOL</a><a class="hy-chip" href="${U('/core/near/')}">NEAR</a><span class="hy-chip on" aria-current="page">HYPE</span></nav>
  <div class="hy-macro"><span class="hy-sub">${L('上游 BTC 宏观（只读）','Upstream BTC macro (read-only)')}</span>${macro}<a class="hy-sub" href="${U('/macro/')}">${L('宏观仪表盘 →','Macro →')}</a></div>`}

/* ---------- 价格位置一句话 ---------- */
function posSentence(p){
  const items=[];
  P.ruler.forEach(r=>{if(r.kind==='line')items.push([r.usd,r.usd,r]);else items.push([r.usd[0],r.usd[1],r])});
  const inside=items.find(i=>p>=i[0]&&p<=i[1]);
  const below=items.filter(i=>i[1]<p).sort((a,b)=>b[1]-a[1])[0], above=items.filter(i=>i[0]>p).sort((a,b)=>a[0]-b[0])[0];
  const nm=r=>L(r.zh,r.en).split(/[（(]/)[0].trim(), rg=i=>i[0]===i[1]?fpx(i[0]):fpx(i[0])+'–'+fpx(i[1]);
  if(inside)return L(`现价 ${fpx(p)} 落在「${nm(inside[2])}」${rg(inside)} 之内`,`Price ${fpx(p)} sits inside “${nm(inside[2])}” ${rg(inside)}`);
  const a=below?L(`高于「${nm(below[2])}」${rg(below)}`,`above “${nm(below[2])}” ${rg(below)}`):'', b=above?L(`低于「${nm(above[2])}」${rg(above)}`,`below “${nm(above[2])}” ${rg(above)}`):'';
  return L(`现价 ${fpx(p)}：`,`Price ${fpx(p)}: `)+[a,b].filter(Boolean).join(L('，但','; but '))}

/* ---------- 模块 1：首屏状态双卡 + R1–R5 ---------- */
function mod1(){
  const lv=P.live, ev=P.eval, g=P.gate, b=P.base, mb=b.model_cards.model_b, u=P.upstream||{}, lights=b.r_lights;
  const bull=lvl('cf_bull').usd, dev=(lv.price_usd/bull-1)*100;
  const floorTip=L(`条件情景下沿 $${f2(P.conditional_floor.circ_usd)} 尚待桥负债审计确认，暂不作为硬地板展示。`,`The conditional-scenario lower bound ($${f2(P.conditional_floor.circ_usd)}) awaits a bridge-liability audit and is not shown as a hard floor.`);
  const hero=`<section class="hy-hero"><div class="hy-sub">${L('价格水位','Price level')} · ${esc(MSTATE[lv.model_a_state]||lv.model_a_state)} · gate_status: <b>${esc(g.gate_status)}</b>${staleTag(lv.stale,lv.observed_at_utc)}</div>
   <h2>${esc(posSentence(lv.price_usd))}</h2>
   <p>${L('相对牛档','vs bull case')} <b class="num">${fpc(dev,1)}</b> · ${L('30 日年化持有人收益率 H','30d annualised holder yield H')} <b class="num">${f2(lv.holder_yield_h_30d_ann_pct)}%</b> · R1–R5 ${lights.map(r=>(LIGHT[r.state]||[r.state])[0]).join(' / ')}</p></section>`;
  const cardA=`<section class="hy-card"><h3>${L('模型 A：估值与价格水位','Model A: valuation & price level')} ${info(L('把一年期现金流估值、供给打平价和历史回撤放在同一把价格尺子上看，只做结构定位，不是价格预测。经济流通口径 = 300.53M 枚，是本站按解锁与质押状态估算的代理值，第三方口径从 237.5M 到 454.25M 不等，见证据台账。','Puts the 1-year cash-flow valuation, supply break-even prices and past drawdowns on one price ruler. Structure only, not a forecast. Economic float = 300.53M, this site’s proxy; third-party figures range 237.5M–454.25M (see ledger).'))}</h3>
   <div class="hy-kpis"><div><div class="hy-sub">${L('现价','Price')}</div><div class="hy-big num">${fpx(lv.price_usd)}</div></div><div><div class="hy-sub">${L('距历史最高','From ATH')}</div><div class="hy-big num">${fpc(lv.drawdown_from_ath_pct,1)}</div></div>
   <div><div class="hy-sub">H ${info(L('持有人收益率：过去一年协议回购金额 ÷ 经济流通市值。回购额沿用 12-17 快照（$1,008.44M），现价实时，所以 H 会随价格上下动。','Holder yield: past-year buyback ÷ economic-float market cap. Buyback is the Dec-17 snapshot ($1,008.44M); price is live, so H moves with price.'))}</div><div class="hy-big num">${f2(lv.holder_yield_h_30d_ann_pct)}%</div></div>
   <div><div class="hy-sub">${L('门禁','Gate')}</div><div class="hy-big">${tag(g.gate_status+' · '+g.covered+'/'+g.total,'warn')}</div></div></div>
   <p class="hy-note">${esc(g.label_zh&&!EN?g.label_zh:'Limited · survival-layer evidence 3/7')} · ${L('下沿','Lower bound')}：${esc(EN?'pending audit, not drawn as a floor':g.floor_display_zh)} ${info(floorTip)}</p></section>`;
  const cardB=`<section class="hy-card"><h3>${L('模型 B：趋势、动量与抗跌结构观测','Model B: trend, momentum & drawdown structure')} ${info(L('β = 近 90 日 HYPE 日涨跌对 BTC 日涨跌的敏感度；上行 β 大于下行 β 说明涨得比跌得更跟 BTC。超额收益、β 是部署包 12-17 的计算值，页面标注日期，不每小时重算；200 日均线偏离用实时日线自算。','β = how much HYPE’s daily move follows BTC over 90 days; up-β above down-β means it follows rallies more than falls. β and excess returns are the Dec-17 package values (dated, not recomputed hourly); the 200D MA gap is recomputed from live daily closes.'))}</h3>
   <div class="hy-kpis"><div><div class="hy-sub">${L('90 日上行 / 下行 β','90d up / down β')}</div><div class="hy-big num">${f2(mb.beta_90d_up,3)} / ${f2(mb.beta_90d_down,3)}</div></div><div><div class="hy-sub">${L('相对 BTC / SOL 90 日超额','90d excess vs BTC / SOL')}</div><div class="hy-big num">${fpc(mb.rel_btc_90d_pct)} / ${fpc(mb.rel_sol_90d_pct)}</div></div>
   <div><div class="hy-sub">${L('距 200 日均线','vs 200D MA')}</div><div class="hy-big num">${fpc(lv.ma200_deviation_pct)}</div></div><div><div class="hy-sub">${L('过热信号','Overheat signals')}</div><div class="hy-big num">${L(`已测 ${mb.overheat_triggered}/${mb.overheat_tested}，待测 ${mb.overheat_total-mb.overheat_tested}`,`${mb.overheat_triggered}/${mb.overheat_tested} tested, ${mb.overheat_total-mb.overheat_tested} pending`)}</div></div></div>
   <p class="hy-note">${L('β 与超额收益：部署包 12-17 · ','β & excess: package value, Dec 17 · ')}${L('宏观开关：','macro switch: ')}${u.stale?L('待同步（上游过期，不显示信号）','pending (upstream stale, no signal shown)'):esc(u.label||'—')}</p></section>`;
  const strip=lights.map(r=>{const l=LIGHT[r.state]||[r.state,'YELLOW'];return `<button type="button" class="hy-r ${l[1]}" data-r="${r.id}" aria-expanded="${OPEN===r.id}"><i>●</i>${r.id} ${l[0]}</button>`}).join('');
  const det=lights.filter(r=>r.id===OPEN).map(r=>{const l=LIGHT[r.state]||[r.state];return `<div class="hy-rdet"><b>${r.id} ${esc(EN?RZ[r.id][1]:RZ[r.id][0])}</b> ${tag(l[0])} ${tag(L('证据覆盖 ','coverage ')+r.coverage)}<p>${esc(RSUM[r.id]?RSUM[r.id][EN?1:0]:r.summary)}</p><p class="hy-note">${L('触发线与解除条件按部署包 V2.2 冻结；灯色只在新证据出现时改，改动写更正记录。','Triggers and clear conditions are frozen from package V2.2; a light only changes on new evidence, with a correction note.')}</p></div>`}).join('');
  return `${hero}<div class="hy-g2">${cardA}${cardB}</div><section class="hy-card" style="margin-bottom:14px"><h3>${L('红队五灯 R1–R5','Red-team lights R1–R5')} ${info(L('五个独立的风险检查：份额与费率、AF 回购闭环、桥与治理、解锁、监管。点灯看这盏灯在查什么、现在证据到哪一步。','Five independent risk checks. Tap a light to see what it checks and how far the evidence goes.'))}</h3><div class="hy-strip">${strip}</div>${det}</section>`}

/* ---------- SVG 折线图（右侧 Y 轴；价位线可开关；桌面悬停 / 手机点按读数） ---------- */
const CH={};
function lineChart(id,o){
  const W=760,H=o.h||(innerWidth<600?420:300),pl=8,pr=62,pt=10,pb=22, all=o.series.flatMap(s=>s.pts);
  if(!all.length)return `<div class="hy-sub">${L('暂无数据','No data')}</div>`;
  const xs=all.map(p=>Date.parse(p[0])), x0=Math.min(...xs), x1=Math.max(...xs);
  let ys=all.map(p=>p[1]).filter(v=>nz(v)&&(!o.log||v>0));
  let y0=Math.min(...ys), y1=Math.max(...ys);
  (o.refs||[]).forEach(r=>{if(r.v<y0*0.55||r.v>y1*1.7)r.out=true;else{y0=Math.min(y0,r.v);y1=Math.max(y1,r.v)}});
  (o.bands||[]).forEach(b=>{y0=Math.min(y0,b.lo);y1=Math.max(y1,b.hi)});
  if(!o.log){const pad=(y1-y0)*0.06||1;y0-=pad;y1+=pad}else{y0*=0.94;y1*=1.06}
  const tY=v=>o.log?Math.log(v):v, X=t=>pl+(t-x0)/((x1-x0)||1)*(W-pl-pr), Y=v=>pt+(1-(tY(v)-tY(y0))/((tY(y1)-tY(y0))||1))*(H-pt-pb);
  const ticks=[];for(let i=0;i<=4;i++)ticks.push(o.log?Math.exp(tY(y0)+(tY(y1)-tY(y0))*i/4):y0+(y1-y0)*i/4);
  const fmtY=o.fmt||(v=>v>=1000?v.toFixed(0):v>=10?v.toFixed(1):v>=0.1?v.toFixed(2):v.toPrecision(2));
  let g=ticks.map(v=>`<line class="grid" x1="${pl}" x2="${W-pr}" y1="${Y(v).toFixed(1)}" y2="${Y(v).toFixed(1)}"/><text class="ax" x="${W-pr+6}" y="${(Y(v)+3).toFixed(1)}">${fmtY(v)}</text>`).join('');
  const short=(x1-x0)<400*864e5, yrs=[];for(let y=new Date(x0).getUTCFullYear();y<=new Date(x1).getUTCFullYear();y++){const t=Date.UTC(y,0,1);if(t>=x0&&t<=x1)yrs.push(t)}
  g+=(short?[x0,(x0+x1)/2,x1]:yrs).map(t=>`<text class="ax" x="${X(t).toFixed(1)}" y="${H-6}" text-anchor="middle">${new Date(t).toISOString().slice(0,short?10:4)}</text>`).join('');
  const bands=(o.bands||[]).map(b=>`<rect x="${pl}" y="${Y(b.hi).toFixed(1)}" width="${W-pl-pr}" height="${Math.max(2,Y(b.lo)-Y(b.hi)).toFixed(1)}" fill="${b.color}" opacity=".13"/><text class="rl" x="${pl+4}" y="${(Y(b.hi)+11).toFixed(1)}" fill="${b.color}">${esc(b.label)}</text>`).join('');
  const path=pts=>pts.map((p,i)=>(i?'L':'M')+X(Date.parse(p[0])).toFixed(1)+','+Y(p[1]).toFixed(1)).join('');
  const lines=o.series.map(s=>`<path d="${path(s.pts)}" fill="none" stroke="${s.color}" stroke-width="${s.w||1.6}"${s.dash?' stroke-dasharray="5 4"':''}/>`).join('');
  const refs=(o.refs||[]).filter(r=>!r.out).map(r=>`<line class="ref" x1="${pl}" x2="${W-pr}" y1="${Y(r.v).toFixed(1)}" y2="${Y(r.v).toFixed(1)}" stroke="${r.color}"/><text class="rl" x="${W-pr-4}" y="${(Y(r.v)-3).toFixed(1)}" text-anchor="end" fill="${r.color}">${esc(r.label)}</text>`).join('');
  CH[id]={o,X,Y,x0,x1,W,H,pl,pr,pt,pb};
  return `<div class="hy-read" id="rd-${id}">${esc(o.hint||L('悬停 / 点按图表看读数','Hover / tap for values'))}</div><svg class="hy-svg" id="sv-${id}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.aria||'')}"><defs><pattern id="hy-hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="var(--signal-down)" opacity=".55"/><line x1="0" y1="0" x2="0" y2="6" stroke="var(--bg-surface)" stroke-width="2"/></pattern></defs>${g}${bands}${refs}${lines}<line id="cx-${id}" x1="0" x2="0" y1="${pt}" y2="${H-pb}" stroke="var(--text-muted)" stroke-dasharray="3 3" visibility="hidden"/></svg>`}
function hover(e){
  const sv=e.target.closest&&e.target.closest('svg.hy-svg'); if(!sv||!sv.id)return;
  const id=sv.id.slice(3), c=CH[id]; if(!c)return;
  const r=sv.getBoundingClientRect(), px=(e.clientX-r.left)/r.width*c.W, t=c.x0+(px-c.pl)/(c.W-c.pl-c.pr)*(c.x1-c.x0);
  const s0=c.o.series[0].pts; if(!s0.length)return;
  let best=s0[0]; for(const p of s0){if(Math.abs(Date.parse(p[0])-t)<Math.abs(Date.parse(best[0])-t))best=p}
  const d=best[0], F=c.o.fmt||(v=>v>=10?v.toFixed(2):v.toPrecision(4)), vals=c.o.series.map(s=>{const q=s.pts.find(p=>p[0]===d);return q?`${s.name} ${F(q[1])}`:''}).filter(Boolean).join(' · ');
  const cx=document.getElementById('cx-'+id); cx.setAttribute('x1',c.X(Date.parse(d)));cx.setAttribute('x2',c.X(Date.parse(d)));cx.setAttribute('visibility','visible');
  document.getElementById('rd-'+id).textContent=d+' · '+vals}
function ma(pts,n){const o=[];let s=0;for(let i=0;i<pts.length;i++){s+=pts[i][1];if(i>=n)s-=pts[i-n][1];if(i>=n-1)o.push([pts[i][0],s/n])}return o}
const ratio=(a,b)=>{const m=new Map(b.map(p=>[p[0],p[1]]));return a.filter(p=>m.has(p[0])&&m.get(p[0])).map(p=>[p[0],p[1]/m.get(p[0])])};

/* 价格水位标尺（对数轴）：五组价位 + 现价；手机上收成纵向列表 */
function rulerSVG(){
  const p=price(), vals=P.ruler.flatMap(r=>r.kind==='line'?[r.usd]:r.usd).concat(p), lo=Math.min(...vals)*0.85, hi=Math.max(...vals)*1.06;
  const W=760,H=150,pl=14,pr=14,ax=70,X=v=>pl+(Math.log(v)-Math.log(lo))/(Math.log(hi)-Math.log(lo))*(W-pl-pr);
  const col={ath:'var(--status-alert)',track_a:'var(--chart-4)',cf_bull:'var(--chart-1)',dd_band:'var(--chart-3)',cf_base:'var(--chart-2)'};
  let g='',rows=[[ax-34,-1e9],[ax+30,-1e9],[ax-58,-1e9],[ax+54,-1e9]];
  P.ruler.slice().sort((a,b)=>(a.kind==='line'?a.usd:a.usd[0])-(b.kind==='line'?b.usd:b.usd[0])).forEach(r=>{
    const c=col[r.id], a=r.kind==='line'?r.usd:r.usd[0], z=r.kind==='line'?r.usd:r.usd[1], x1=X(a), x2=X(z), mid=(x1+x2)/2;
    g+=r.kind==='line'?`<line x1="${x1.toFixed(1)}" x2="${x1.toFixed(1)}" y1="${ax-14}" y2="${ax+14}" stroke="${c}" stroke-width="2.5"/>`:`<rect x="${x1.toFixed(1)}" y="${ax-10}" width="${Math.max(3,x2-x1).toFixed(1)}" height="20" fill="${c}" opacity=".3" stroke="${c}"/>`;
    const lab=r.kind==='line'?fpx(a):fpx(a)+'–'+fpx(z), w=lab.length*6.4+8, row=rows.find(q=>mid-w/2>q[1])||rows.reduce((u,v)=>u[1]<v[1]?u:v); row[1]=mid+w/2;
    g+=`<line x1="${mid.toFixed(1)}" x2="${mid.toFixed(1)}" y1="${row[0]<ax?row[0]+6:row[0]-8}" y2="${row[0]<ax?ax-10:ax+10}" stroke="${c}" stroke-width=".8" opacity=".6"/><text class="rl" x="${mid.toFixed(1)}" y="${row[0]}" text-anchor="middle" fill="${c}">${lab}</text>`});
  const px=X(p);
  g+=`<line x1="${px.toFixed(1)}" x2="${px.toFixed(1)}" y1="${ax-22}" y2="${ax+22}" stroke="var(--text-primary)" stroke-width="2"/><text class="rl" x="${px.toFixed(1)}" y="${ax+40}" text-anchor="middle" fill="var(--text-primary)" font-weight="700">${L('现价 ','Now ')}${fpx(p)}</text>`;
  return `<svg class="hy-svg hy-ruler" viewBox="0 0 ${W} ${H}" role="img" aria-label="${L('价格水位标尺','Price level ruler')}"><line x1="${pl}" x2="${W-pr}" y1="${ax}" y2="${ax}" stroke="var(--border-strong)"/>${g}</svg>`}
function levelList(){
  const p=price(), rows=P.ruler.map(r=>({r,k:r.kind==='line'?r.usd:r.usd[1],t:r.kind==='line'?fpx(r.usd):fpx(r.usd[0])+' – '+fpx(r.usd[1])})).concat([{now:1,k:p}]).sort((a,b)=>b.k-a.k);
  return `<ul class="hy-lv">${rows.map(x=>x.now?`<li class="cur"><span>${L('现价','Now')}</span><b class="num">${fpx(p)}</b></li>`:`<li><span>${esc(L(x.r.zh,x.r.en))}</span><b class="num">${x.t}</b></li>`).join('')}</ul>`}

/* ---------- 模块 2：三视图联动主图 ---------- */
function mod2(){
  const S=P.series, hype=S.hype||[];
  const tabs=[['price',L('价格水位标尺','Price ruler')],['norm',L('HYPE vs BTC vs SOL（基期 = 100）','HYPE vs BTC vs SOL (=100)')],['fx',L('相对汇率','Relative FX')]].map(([k,t])=>`<button type="button" data-view="${k}" class="${VIEW===k?'on':''}">${t}</button>`).join('');
  let body='';
  const col={ath:'var(--status-alert)',track_a:'var(--chart-4)',cf_bull:'var(--chart-1)',dd_band:'var(--chart-3)',cf_base:'var(--chart-2)'};
  if(VIEW==='price'){
    const pts=hype.filter(p=>p[0]>='2025-06-01'), refs=[], bands=[];
    P.ruler.forEach(r=>{if(!SHOW[r.id])return;const nm=L(r.zh,r.en).split('（')[0];
      if(r.kind==='line')refs.push({v:r.usd,label:fpx(r.usd)+' '+nm,color:col[r.id]});else bands.push({lo:r.usd[0],hi:r.usd[1],label:fpx(r.usd[0])+'–'+fpx(r.usd[1])+' '+nm,color:col[r.id]})});
    refs.push({v:price(),label:L('现价 ','Now ')+fpx(price()),color:'var(--text-primary)'});
    const tg=P.ruler.map(r=>`<label class="hy-tg"><input type="checkbox" data-lv="${r.id}"${SHOW[r.id]?' checked':''}><span style="border-color:${col[r.id]}">${esc(L(r.zh,r.en).split('（')[0])}</span></label>`).join('');
    body=`<div class="hy-legend"><span><i style="border-color:var(--chart-1)"></i>HYPE</span><span><i class="dash" style="border-color:var(--chart-2)"></i>${L('200 日均线','200D MA')}</span></div><div class="hy-tgs">${tg}</div>`+
     lineChart('main',{log:true,series:[{name:'HYPE',pts,color:'var(--text-primary)'},{name:'MA200',pts:ma(hype,200).filter(p=>p[0]>='2025-06-01'),color:'var(--chart-2)',dash:true,w:1.2}],refs,bands,aria:'HYPE price ruler',fmt:v=>'$'+v.toFixed(2)})+
     `<div class="hy-rulerbox">${rulerSVG()}${levelList()}</div><p class="hy-note">${L('条件情景下沿不画线：桥负债覆盖率还是 unknown，门禁 LIMITED（证据 3/7）。','The conditional lower bound is not drawn: bridge-liability coverage is unknown, gate LIMITED (evidence 3/7).')} ${info(L(`条件情景下沿 $${f2(P.conditional_floor.circ_usd)} 尚待桥负债审计确认，暂不作为硬地板展示。`,`The conditional-scenario lower bound ($${f2(P.conditional_floor.circ_usd)}) awaits a bridge-liability audit and is not shown as a hard floor.`))}</p>`}
  else if(VIEW==='norm'){
    const st={'90':new Date(Date.now()-90*864e5).toISOString().slice(0,10),'ytd':new Date().getUTCFullYear()+'-01-01','all':'2000-01-01'}[WIN];
    const nb=arr=>{const a=arr.filter(p=>p[0]>=st);const b0=a.length?a[0][1]:1;return a.map(p=>[p[0],p[1]/b0*100])};
    body=`<div class="hy-seg">${[['90','90D'],['ytd','YTD'],['all',L('全历史（2024-12 起）','Full history (since 2024-12)')]].map(([k,t])=>`<button type="button" data-win="${k}" class="${WIN===k?'on':''}">${t}</button>`).join('')}</div>
     <div class="hy-legend"><span><i style="border-color:var(--chart-1)"></i>HYPE</span><span><i style="border-color:var(--chart-4)"></i>BTC</span><span><i style="border-color:var(--chart-3)"></i>SOL</span></div>`+
     lineChart('main',{log:WIN==='all',series:[{name:'HYPE',pts:nb(hype),color:'var(--chart-1)'},{name:'BTC',pts:nb(S.btc||[]),color:'var(--chart-4)'},{name:'SOL',pts:nb(S.sol||[]),color:'var(--chart-3)'}],refs:[{v:100,label:'100',color:'var(--chart-axis)'}],aria:'HYPE vs BTC vs SOL',fmt:x=>x.toFixed(1)})}
  else{
    const s=FXK==='hype_btc'?ratio(hype,S.btc||[]):ratio(hype,S.sol||[]), m=ma(s,200), last=s.length?s[s.length-1][1]:null, m2=m.length?m[m.length-1][1]:null;
    body=`<div class="hy-seg">${[['hype_btc','HYPE/BTC'],['hype_sol','HYPE/SOL']].map(([k,t])=>`<button type="button" data-fx="${k}" class="${FXK===k?'on':''}">${t}</button>`).join('')}</div>
     <div class="hy-legend"><span><i style="border-color:var(--chart-1)"></i>${FXK==='hype_btc'?'HYPE/BTC':'HYPE/SOL'}</span><span><i class="dash" style="border-color:var(--chart-2)"></i>${L('200 日均线','200D MA')}</span></div>`+
     lineChart('main',{log:true,series:[{name:FXK==='hype_btc'?'HYPE/BTC':'HYPE/SOL',pts:s,color:'var(--chart-1)'},{name:'MA200',pts:m,color:'var(--chart-2)',dash:true,w:1.2}],aria:'relative FX',fmt:v=>v.toPrecision(4)})+
     `<p class="hy-note">${L(`较 200 日均线 ${fpc(last&&m2?(last/m2-1)*100:null)}。汇率 = 两币已收盘 UTC 日线之比。`,`${fpc(last&&m2?(last/m2-1)*100:null)} vs 200D MA. Ratio of the two coins’ closed UTC daily closes.`)}</p>`}
  return `<div class="hy-layer"><b>${L('主图','Main chart')}</b><span class="hy-sub">${L('HYPE 日线 = Hyperliquid；BTC / SOL = 币安现货','HYPE = Hyperliquid daily; BTC / SOL = Binance spot')} · ${esc(S.asof?S.asof.slice(0,10):'—')} ${staleTag(S.stale,S.asof)}</span></div>
  <section class="hy-card" style="margin-bottom:14px"><div class="hy-tabs" role="tablist">${tabs}</div>${body}</section>`}

/* ---------- 模块 3：HYPE 专属 4 卡 ---------- */
function bars(items,o){
  const W=360,H=o.h||170,pl=8,pr=8,pt=22,pb=34, mx=Math.max(...items.map(i=>i.v))*1.15||1;
  const Y=v=>pt+(1-v/mx)*(H-pt-pb), bw=(W-pl-pr)/items.length;
  const b=items.map((it,i)=>`<rect class="hy-bar" x="${(pl+i*bw+bw*0.2).toFixed(1)}" y="${Y(it.v).toFixed(1)}" width="${(bw*0.6).toFixed(1)}" height="${(Y(0)-Y(it.v)).toFixed(1)}" style="fill:${it.c||'var(--chart-1)'}"/><text class="ax" x="${(pl+i*bw+bw/2).toFixed(1)}" y="${H-18}" text-anchor="middle">${esc(it.k)}</text>${it.k2?`<text class="ax" x="${(pl+i*bw+bw/2).toFixed(1)}" y="${H-6}" text-anchor="middle">${esc(it.k2)}</text>`:''}<text class="rl" x="${(pl+i*bw+bw/2).toFixed(1)}" y="${(Y(it.v)-5).toFixed(1)}" text-anchor="middle" fill="var(--text-primary)">${esc(it.t)}</text>`).join('');
  return `<svg class="hy-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.aria||'')}"><line class="grid" x1="${pl}" x2="${W-pr}" y1="${Y(0).toFixed(1)}" y2="${Y(0).toFixed(1)}"/>${b}</svg>`}
function hbars(items,o){ // 横向条：items [{k,v(正数)，t，c}]
  const mx=Math.max(...items.map(i=>i.v))||1;
  return `<div class="hy-hb">${items.map(i=>`<div class="hy-hbr"><span class="hy-sub">${esc(i.k)}</span><div class="hy-hbt"><i style="width:${(i.v/mx*100).toFixed(1)}%;background:${i.c||'var(--chart-1)'}"></i></div><b class="num">${esc(i.t)}</b></div>`).join('')}</div>`}
function mod3(){
  const ev=P.eval, b=P.base, te=b.three_engines_and_af, tr=ev.supply_tracks, p=price();
  const rep=[['A',L('A 低速实领（6万/月）','A · low pace (60k/mo)'),'track_a_low'],['B',L('B 非日历转移（3 月摊销）','B · off-calendar (3mo)'),'track_b_3m_high'],['C',L('C 回归名义额度 50%','C · 50% of nominal'),'track_c'],['D',L('D 满额含社区（已含质押排放）','D · full incl. community'),'track_d_total']];
  const trow=ids=>ids.map(([g,lab,k])=>{const t=tr[k];return `<tr><td>${esc(lab)}</td><td class="num">$${f2(t.p_star_annual_usd)}</td><td class="num">${f2(t.rsr_annual,3)}</td><td class="num">${fpc(t.nby_annual_pct)}</td></tr>`}).join('');
  const allT=Object.keys(tr).map(k=>[k.slice(6,7).toUpperCase(),tr[k].label,k]);
  const c1=`<section class="hy-card"><h3>${L('双轨解锁与非日历解质押监控','Dual-track unlocks & off-calendar unstake')} ${info(L('为什么现价这个位置还没破？因为团队近两月只领了名义额度的不到 2%（18万、6万枚，对比每月 9.92M 枚的上限），回购还盖得住新增供给。如果团队恢复到名义额度的一半（轨道 C），打平价会掉到约 $14.33。「打平价」= 回购金额刚好吃掉新增供给时的币价。','Why hasn’t the price given way? The team claimed under 2% of the nominal allowance in the last two months (180k and 60k vs a 9.92M monthly cap), so buybacks still cover new supply. If claims returned to half of nominal (track C), the break-even price drops to about $14.33. Break-even = the price at which buyback just absorbs new supply.'))}</h3>
   ${bars([{k:L('名义月上限','Nominal cap'),v:9.92,t:'9.92M',c:'var(--chart-4)'},{k:L('11 月实领','Nov claimed'),v:0.18,t:'0.18M',c:'var(--chart-1)'},{k:L('12 月实领','Dec claimed'),v:0.06,t:'0.06M',c:'var(--chart-1)'},{k:L('10 月非日历','Oct off-cal.'),k2:L('转移','transfer'),v:3.75,t:'3.75M',c:'var(--chart-3)'}],{aria:'unlock'})}
   <div class="hy-nr">${L('单位：百万枚 HYPE。10 月非日历转移性质 unknown。','Unit: million HYPE. Nature of the October off-calendar transfer: unknown.')}</div>
   <div class="hy-scroll"><table class="hy-t"><thead><tr><th>${L('四轨打平价 P*（年化）','Four-track break-even P* (annualised)')}</th><th class="num">P*</th><th class="num">${info(L('RSR = 打平价 ÷ 现价。大于 1 表示现价下回购超过新增供给。','RSR = break-even ÷ price. Above 1 means buybacks exceed new supply at today’s price.'))} RSR</th><th class="num">NBY ${info(L('净回购收益率 = (年回购枚数 − 年新增枚数) ÷ 流通枚数。','Net buyback yield = (buyback tokens − new tokens) ÷ float.'))}</th></tr></thead><tbody>${trow(rep)}</tbody></table></div>
   <details class="hy-fold"><summary>${L('九条供给轨迹明细','All nine supply tracks')}</summary><div class="hy-scroll"><table class="hy-t"><thead><tr><th>${L('轨迹','Track')}</th><th class="num">${L('月新增(M)','M/mo')}</th><th class="num">P*</th><th class="num">RSR</th></tr></thead><tbody>${allT.map(([g,l,k])=>`<tr><td>${esc(tr[k].label)}</td><td class="num">${f2(tr[k].monthly_add_m)}</td><td class="num">$${f2(tr[k].p_star_annual_usd)}</td><td class="num">${f2(tr[k].rsr_annual,3)}</td></tr>`).join('')}</tbody></table></div></details></section>`;
  const af=P.af_and_hlp, pv=af.perps_24h||{}, live=pv.hip3_volume_share_pct_live;
  const c2=`<section class="hy-card"><h3>${L('HIP-3 成交额 vs 协议净费剪刀差','HIP-3 volume vs protocol net fees')} ${info(L('HIP-3 是第三方部署的永续市场。它占了三分之一以上的成交额，但对 Hyperliquid 协议净手续费的贡献只有约 6%，因为 trade[XYZ] 在 Growth Mode 下费率很低。两根柱子差得越大，成交额越不能直接当成协议收入。','HIP-3 markets are deployed by third parties. They are over a third of volume but only ~6% of the protocol’s net fees, because trade[XYZ] runs in Growth Mode with very low fees. The bigger the gap, the less volume can be read as protocol revenue.'))}</h3>
   ${bars([{k:L('成交额占比','Volume share'),v:te.hip3_volume_share_pct,t:te.hip3_volume_share_pct.toFixed(2)+'%',c:'var(--chart-1)'},{k:L('净费贡献代理','Net-fee proxy'),v:te.hip3_af_net_contribution_proxy_pct,t:te.hip3_af_net_contribution_proxy_pct.toFixed(2)+'%',c:'var(--chart-2)'}],{aria:'hip3'})}
   <div class="hy-kpis"><div><div class="hy-sub">${L('剪刀差','Gap')}</div><div class="hy-big num">${f2(te.hip3_scissors_gap_pp)}pp</div></div><div><div class="hy-sub">Growth Mode ${L('占 trade[XYZ] 成交额','of trade[XYZ] volume')}</div><div class="hy-big num">${f2(te.trade_xyz_growth_mode_volume_pct)}%</div></div></div>
   <p class="hy-note">${L('部署包 12-17 口径。','Package values, Dec 17. ')}${nz(live)?L(`实时 24h 成交额口径下 HIP-3 占 ${f2(live)}%（所有 HIP-3 市场合计，每小时更新）；净费代理为人工口径，不随小时刷新。`,`Live 24h volume: HIP-3 is ${f2(live)}% (all HIP-3 markets, hourly). The net-fee proxy is a manual figure and is not refreshed hourly.`)+staleTag(af.stale,af.as_of_utc):''}</p></section>`;
  const aq=te.aqav2_receipts, nx=new Date('2027-01-01T00:00:00Z'), dl=Math.ceil((nx-Date.now())/864e5), rs=te.aqav2_rate_stress;
  const c3=`<section class="hy-card"><h3>${L('AF 回购闭环 + AQAv2 储备息压测','AF buyback loop + AQAv2 reserve-yield stress')} ${info(L('AF（援助基金）是协议回购 HYPE 的账户：只进不出才算回购闭环。AQAv2 是稳定币储备的利息分成，每月到账一次；利率下降会直接压低这一块收入。','The Assistance Fund (AF) is the account that buys back HYPE; money in with no money out is a closed loop. AQAv2 is the interest share on stablecoin reserves, paid monthly; lower rates reduce it directly.'))}</h3>
   <div class="hy-kpis"><div><div class="hy-sub">${L('AF 累计持有','AF holdings')}</div><div class="hy-big num">${f2(te.af_hype_balance/1e6)}M HYPE</div></div><div><div class="hy-sub">${L('归档账本 / 外流','Archived entries / outflows')}</div><div class="hy-big num">${te.af_archived_ledger_entries.toLocaleString()} / ${te.af_archived_outflows}</div></div><div><div class="hy-sub">${L('近 30 日日均回购','30d avg daily buyback')}</div><div class="hy-big num">${fm(te.af_30d_daily_usd)}</div></div><div><div class="hy-sub">${L('下一期 AQAv2','Next AQAv2')}</div><div class="hy-big">${esc(te.aqav2_next_expected)}</div><div class="hy-sub">${dl>0?L(`距 2027-01-01 还有 ${dl} 天`,`${dl} days to 2027-01-01`):L('已到预计窗口','window reached')}</div></div></div>
   ${bars(aq.map((r,i)=>({k:r.date_utc.slice(2,7),v:r.usdc/1e6,t:'$'+(r.usdc/1e6).toFixed(2)+'M',c:'var(--chart-1)'})),{aria:'AQAv2',h:150})}
   ${hbars([{k:L('降息 100bp','−100bp'),v:Math.abs(rs.minus_100bp_usd_m),t:`${f2(rs.minus_100bp_usd_m)}M · ${fpc(rs.minus_100bp_pct)}`,c:'var(--chart-3)'},{k:L('降息 150bp','−150bp'),v:Math.abs(rs.minus_150bp_usd_m),t:`${f2(rs.minus_150bp_usd_m)}M · ${fpc(rs.minus_150bp_pct)}`,c:'var(--chart-3)'}])}
   <p class="hy-note">${L(`AQAv2 年化约 $${f2(te.aqav2_annualized_usd_m)}M（三期均值外推）；压测 = 利率下降对年化到账的直接影响。AF 账本为部署包 12-17 归档快照。`,`AQAv2 annualised ≈ $${f2(te.aqav2_annualized_usd_m)}M (3-period mean). Stress = direct effect of lower rates on annualised receipts. AF ledger is the Dec-17 archive snapshot.`)}</p></section>`;
  const c4=`<section class="hy-card"><h3>${L('假设价格偏离度与历史回撤模拟器','Hypothetical-price deviation & drawdown simulator')} ${info(L('拖动滑块设一个假设价格，看它相对三套估值口径（经济流通 / 概率加权年末供给 / 调整后 FDV）的偏离，对应的持有人收益率 H，以及和历史 7 次 ≥30% 回撤相比的位置。公式与部署包校验脚本完全同源，只是模型读数，不是预测。','Drag the slider to set a hypothetical price and see its deviation from three valuation bases (economic float / probability-weighted year-end supply / adjusted FDV), the implied holder yield H, and where it sits among the seven ≥30% historical drawdowns. Same formulas as the package’s validation script; a model reading, not a forecast.'))}</h3>
   <input type="range" id="hy-sl" class="hy-sl" min="10" max="110" step="0.5" value="${(SLP!=null?SLP:Math.round(price()*2)/2)}" aria-label="${L('假设价格','Hypothetical price')}"><div id="hy-sim">${sim(SLP!=null?SLP:Math.round(price()*2)/2)}</div></section>`;
  return `<div class="hy-layer"><b>${L('HYPE 专属统计卡','HYPE-specific cards')}</b><span class="hy-sub">${L('每张卡右上角的 ! 有白话说明','Each card has a plain-language ! note')}</span></div><div class="hy-g4">${c1}${c2}${c3}${c4}</div>`}
/* 与 hype_v2.2_valuation_calc.evaluate 同公式（test_hype.py 用 node 对账） */
function simCalc(p){
  const S=P.sim, out={};
  for(const k of ['circ','weighted_end','fdv']){
    const d=S.denoms_m[k]; let ev=0, lg=0;
    for(const n of ['bear','base','bull']){const q=S.scenarios[n].net_m/d; ev+=S.scenarios[n].w*q; lg+=S.scenarios[n].w*Math.log(q/p)}
    out[k]={ev:ev,arith:(ev/p-1)*100,geo:(Math.exp(lg)-1)*100}}
  out.h=S.buyback_365_m/(p*S.denoms_m.circ)*100; out.dd=(p/S.ath_usd-1)*100; return out}
function sim(p){
  const r=simCalc(p), dd=P.sim.drawdowns, deeper=dd.filter(x=>x<=r.dd).length, row=(k,l)=>`<tr><td>${l}</td><td class="num">${fpx(r[k].ev)}</td><td class="num ${r[k].arith>=0?'up':'dn'}">${fpc(r[k].arith)}</td><td class="num ${r[k].geo>=0?'up':'dn'}">${fpc(r[k].geo)}</td></tr>`;
  return `<div class="hy-kpis"><div><div class="hy-sub">${L('假设价格','Hypothetical price')}</div><div class="hy-big num">${fpx(p)}</div></div><div><div class="hy-sub">${L('相对现价','vs current price')}</div><div class="hy-big num">${fpc((p/price()-1)*100,1)}</div></div><div><div class="hy-sub">H</div><div class="hy-big num">${f2(r.h)}%</div></div><div><div class="hy-sub">${L('距历史最高','From ATH')}</div><div class="hy-big num">${fpc(r.dd,1)}</div></div></div>
   <div class="hy-scroll"><table class="hy-t"><thead><tr><th>${L('估值口径（情景加权）','Basis (scenario-weighted)')}</th><th class="num">${L('期望价','Expected')}</th><th class="num">${L('算术偏离','Arithmetic')}</th><th class="num">${L('几何偏离','Geometric')}</th></tr></thead><tbody>${row('circ',L('经济流通 300.53M','Economic float 300.53M'))}${row('weighted_end',L('加权年末供给 325.83M','Weighted year-end 325.83M'))}${row('fdv',L('调整后 FDV 949.64M','Adjusted FDV 949.64M'))}</tbody></table></div>
   <p class="hy-note">${r.dd<=-30?L(`这一幅度（${fpc(r.dd,1)}）在历史 7 次 ≥30% 回撤里，有 ${deeper} 次比它更深或相当、${dd.length-deeper} 次更浅（深度 ${Math.min(...dd).toFixed(1)}% ~ ${Math.max(...dd).toFixed(1)}%）。`,`A ${fpc(r.dd,1)} drop: ${deeper} of the 7 historical ≥30% drawdowns were as deep or deeper, ${dd.length-deeper} were shallower (range ${Math.min(...dd).toFixed(1)}% to ${Math.max(...dd).toFixed(1)}%).`):L('这个价位距历史最高不到 30%，还没到历史 ≥30% 回撤的最浅一档。','Less than 30% below the ATH, shallower than any of the seven historical ≥30% drawdowns.')}</p>`}

/* ---------- 模块 4：证据台账（默认折叠）+ 独立性声明（常驻） ---------- */
function mod4(){
  const b=P.base, sv=b.survival_layer_m3, te=b.three_engines_and_af, et=b.etf_and_compliance, bs=P.base_sotp, g=P.gate, af=P.af_and_hlp, v=af.validators||{}, h=af.hlp||{};
  const T3=rows=>`<div class="hy-scroll"><table class="hy-t"><thead><tr><th>${L('承诺 / 规则','Commitment / rule')}</th><th>${L('已执行','Executed')}</th><th>${L('未知 / 有争议','Unknown / contested')}</th></tr></thead><tbody>${rows}</tbody></table></div>`;
  const row=(a,c,d)=>`<tr><td>${a}</td><td>${c}</td><td>${d}</td></tr>`;
  const ledger=T3(
    row(L('协议费用进入 AF 回购，且不外流','Protocol fees go to AF buybacks, no outflows'),L(`AF 持有 ${f2(te.af_hype_balance/1e6)}M HYPE，归档 ${te.af_archived_ledger_entries.toLocaleString()} 条账本，外流 ${te.af_archived_outflows}`,`AF holds ${f2(te.af_hype_balance/1e6)}M HYPE; ${te.af_archived_ledger_entries.toLocaleString()} archived entries, ${te.af_archived_outflows} outflows`),L('HIP-3 费流回到 AF 的比例（trade[XYZ] × ICE）：unknown','Share of HIP-3 fees flowing to AF (trade[XYZ] × ICE): unknown'))+
    row(L('AQAv2 储备息每月到账','AQAv2 reserve yield paid monthly'),L(`${aq3()}`,aq3()),L('降息后的到账规模见统计卡 3','Receipts after rate cuts: see card 3'))+
    row(L('团队解锁按日历、有节奏','Team unlocks follow the calendar'),L('11 月实领 18 万枚、12 月 6 万枚（名义月上限 9.92M）','Nov claimed 180k, Dec 60k (nominal cap 9.92M/mo)'),L('10 月 3.75M 非日历转移：性质 unknown','Oct 3.75M off-calendar transfer: unknown'))+
    row(L('现货 ETF 与合规','Spot ETFs & compliance'),L(`${et.spot_etfs_live.map(x=>x.ticker).join(' / ')} 已上市；合计持币约 ${et.live_etf_total_hype_m_range[0]}–${et.live_etf_total_hype_m_range[1]}M HYPE`,`${et.spot_etfs_live.map(x=>x.ticker).join(' / ')} live; total holdings ≈ ${et.live_etf_total_hype_m_range[0]}–${et.live_etf_total_hype_m_range[1]}M HYPE`),L(`ETF 与验证者的对应关系：${et.live_etf_validator_mapping}；Fidelity FHYP S-1 未生效；ICE × trade[XYZ] 审批待定`,`ETF-to-validator mapping: ${et.live_etf_validator_mapping}; Fidelity FHYP S-1 not effective; ICE × trade[XYZ] pending`)));
  function aq3(){return L(`连 3 期实到账（${te.aqav2_receipts.map(r=>r.date_utc.slice(5)+' $'+(r.usdc/1e6).toFixed(2)+'M').join('、')}）`,`3 consecutive receipts (${te.aqav2_receipts.map(r=>r.date_utc.slice(5)+' $'+(r.usdc/1e6).toFixed(2)+'M').join(', ')})`)}
  const sd=bs.supply_denominators_m, tp=bs.third_party_float_contested;
  const bridge=`<div class="hy-scroll"><table class="hy-t"><thead><tr><th>${L('流通口径来源','Float source')}</th><th class="num">${L('流通(M)','Float (M)')}</th><th class="num">${L('基档价','Base price')}</th><th class="num">H</th></tr></thead><tbody>${tp.map(x=>`<tr${x.source.startsWith('Economic')?' class="hy-now"':''}><td>${esc(x.source.startsWith('Economic')?L('本站经济流通代理（模型）','This site: economic float proxy (model)'):x.source)}</td><td class="num">${f2(x.float_m)}</td><td class="num">${fpx(x.base_price_usd)}</td><td class="num">${f2(x.holder_yield_30d_pct)}%</td></tr>`).join('')}</tbody></table></div><p class="hy-note">${L(`分母：经济流通 ${f2(sd.economic_float_m)}M、概率加权年末 ${f2(sd.weighted_year_end_m)}M、调整后 FDV ${f2(sd.adjusted_fdv_m)}M（稀释倍数 ${f2(sd.dilution_multiple_g)}x）。第三方口径差异很大，所以三套分母并列展示。`,`Denominators: economic float ${f2(sd.economic_float_m)}M, weighted year-end ${f2(sd.weighted_year_end_m)}M, adjusted FDV ${f2(sd.adjusted_fdv_m)}M (${f2(sd.dilution_multiple_g)}x dilution). Third-party floats differ widely, so three bases are shown side by side.`)}</p>`;
  const wts=(v.foundation_weights||[]).map(x=>`${x.name.replace('Hyper Foundation ','F')} ${f2(x.pct)}%`).join(' · ');
  const surv=T3(
    row(L('Hyper Foundation 5 节点占活跃质押权重 ≤ 33.3%','Foundation’s 5 nodes ≤ 33.3% of active stake'),L(`${f2(v.foundation_stake_weight_pct)}%（${wts||'—'}；部署包 12-17：${f2(sv.foundation_stake_weight_pct)}%）${staleTag(v.stale,af.as_of_utc)}`,`${f2(v.foundation_stake_weight_pct)}% (${wts||'—'}; package Dec 17: ${f2(sv.foundation_stake_weight_pct)}%) ${staleTag(v.stale,af.as_of_utc)}`),L(`超过 33.3% 黄线；活跃验证者 ${v.validators_active||sv.validators_active}/${v.validators_total||sv.validators_total}`,`Above the 33.3% yellow line; active validators ${v.validators_active||sv.validators_active}/${v.validators_total||sv.validators_total}`))+
    row(L('Arbitrum Bridge2 USDC 余额与 HyperEVM 储备','Arbitrum Bridge2 USDC and HyperEVM reserves'),L(`Bridge2 ${fm(sv.arbitrum_bridge2_usdc)}（Arbitrum 区块 ${sv.arbitrum_block.toLocaleString()}）；HyperEVM Core Deposit 钱包 ${fm(sv.hyperevm_core_deposit_wallet_usdc)}、Coinbase 储备 ${fm(sv.hyperevm_coinbase_reserve_usdc)}`,`Bridge2 ${fm(sv.arbitrum_bridge2_usdc)} (Arbitrum block ${sv.arbitrum_block.toLocaleString()}); HyperEVM core deposit wallet ${fm(sv.hyperevm_core_deposit_wallet_usdc)}, Coinbase reserve ${fm(sv.hyperevm_coinbase_reserve_usdc)}`),L('Bridge2 暂停位、分轨 HyperCore 负债覆盖率、签名集成员映射：unknown（待 Archive RPC 补采）','Bridge2 pause flag, per-asset HyperCore liability coverage, signer-set mapping: unknown (pending archive RPC)'))+
    row(L('HLP 金库规模与回撤','HLP vault size & drawdown'),L(`HLP 规模 $${f2(h.hlp_tvl_usd_m)}M（实时；部署包 $${f2(sv.hlp_tvl_usd_m)}M）；30 日可见最大回撤下界 ${fpc(-sv.hlp_max_drawdown_visible_lower_bound['30d_pct'])}`,`HLP $${f2(h.hlp_tvl_usd_m)}M (live; package $${f2(sv.hlp_tvl_usd_m)}M); 30d visible max-drawdown lower bound ${fpc(-sv.hlp_max_drawdown_visible_lower_bound['30d_pct'])}`),L(`完整尾部损失 L_tail 只有下界 $${f2(sv.l_tail_lower_bound_usd_m)}M`,`Full tail loss L_tail has only a lower bound of $${f2(sv.l_tail_lower_bound_usd_m)}M`))+
    row(L('Bridge2 信任模型（L2BEAT 12-17）','Bridge2 trust model (L2BEAT Dec 17)'),esc(sv.bridge2_trust_model_note),L('热 / 冷验证者集各 4 个等权成员，2/3 门槛，locker 可暂停','4 equal-weight members in each of hot/cold sets, 2/3 threshold, locker can pause')));
  const hs=b.hashes, lim=g.limiting_reasons||[];
  return `<div class="hy-layer"><b>${L('证据台账','Evidence ledger')}</b><span class="hy-sub">${L('默认折叠，点开看规则 / 已执行 / 未知','Collapsed by default: rule / executed / unknown')}</span></div>
   <details class="hy-fold" id="dr-led"><summary><b>${L('承诺 vs 已执行','Commitments vs executed')}</b> <span class="hy-sub">${L('AF · AQAv2 · 解锁 · ETF','AF · AQAv2 · unlocks · ETFs')}</span></summary>${ledger}</details>
   <details class="hy-fold"><summary><b>${L('供给口径对账桥','Supply reconciliation bridge')}</b> <span class="hy-sub">${L('第三方流通 237.5M–454.25M','third-party float 237.5M–454.25M')}</span></summary>${bridge}</details>
   <details class="hy-fold"><summary><b>${L('生存层证据（Bridge2 / HLP / 验证者）','Survival-layer evidence (Bridge2 / HLP / validators)')}</b> ${tag(L('覆盖 ','coverage ')+g.covered+'/'+g.total,'warn')}</summary>${surv}<ul class="hy-ul">${lim.map(x=>`<li>${esc(x)}</li>`).join('')}</ul></details>
   <details class="hy-fold"><summary><b>${L('一手链接与校验哈希','Primary links & hashes')}</b></summary><p class="hy-note">${SRC.map(([t,u])=>`<a href="${esc(u)}" target="_blank" rel="noopener nofollow">${esc(t)}</a>`).join(' · ')}</p><p class="hy-note">raw_data SHA-256 <code class="num">${esc(hs.raw_data_sha256)}</code><br>model_output SHA-256 <code class="num">${esc(hs.model_output_sha256)}</code></p></details>
   <div class="hy-disc"><b>${L('独立性与免责声明','Independence & disclaimer')}</b>：${esc(b.independence_disclaimer)}<br>${L('所有情景价格、偏离度和打平价都是明示假设下的模型输出，只为研究透明，不是价格预测、投资建议或交易指令。','Scenario prices, deviations and break-even prices are model outputs under stated assumptions, for research transparency only; not a price forecast, advice or instruction.')}<br>${L('快照 ','Snapshot ')}${tfmt(P.generated_at_utc)} · schema ${esc(P.schema_version)} · API：${['baseline','live_price','af_and_hlp','history_ohlc'].map(k=>`<a href="/api/hype/${k}.json">${k}</a>`).join(' · ')}${(P.errors||[]).length?` · ${tag(L('部分数据源本次读取失败，已沿用旧值','Some sources failed this run; last values kept'),'warn')}`:''}</div>`}

function render(){root.innerHTML=head()+mod1()+mod2()+mod3()+mod4()}
root.addEventListener('click',e=>{
  const v=e.target.closest('[data-view]');if(v){VIEW=v.dataset.view;render();return}
  const w=e.target.closest('[data-win]');if(w){WIN=w.dataset.win;render();return}
  const f=e.target.closest('[data-fx]');if(f){FXK=f.dataset.fx;render();return}
  const r=e.target.closest('[data-r]');if(r){OPEN=OPEN===r.dataset.r?null:r.dataset.r;render();return}
  hover(e)});
root.addEventListener('change',e=>{const c=e.target.closest('[data-lv]');if(c){SHOW[c.dataset.lv]=c.checked?1:0;render()}});
root.addEventListener('mousemove',hover);
root.addEventListener('input',e=>{if(e.target.id==='hy-sl'){SLP=parseFloat(e.target.value);document.getElementById('hy-sim').innerHTML=sim(SLP)}});
if(typeof window!=='undefined')window.__hypeSim=p=>P?simCalc(p):null;
fetch(root.dataset.src+'?v='+(root.dataset.v||'')).then(r=>r.json()).then(j=>{P=j;render()}).catch(()=>{root.insertAdjacentHTML('beforeend',`<div class="hy-sub">${L('实时数据加载失败，以上为页面生成时的读数。','Live data failed to load; figures above are from page build time.')}</div>`)});
})();
