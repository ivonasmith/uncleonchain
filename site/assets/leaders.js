/* 龙头选币 · Tab 1「核心标的决策台」：读 /data/leaders/radar_summary.json（总表）与 coins/<id>.json（单币详情）。
   所有赛道差异在后端配置里；这里只渲染统一结构。公开文案全是观测 / 参考框架词，不出买卖指令（docs/表达规范.md）。 */
(function(){
'use strict';
const root=document.getElementById('leaders'); if(!root)return;
const EN=(document.documentElement.lang||'').startsWith('en');
const L=(zh,en)=>EN?en:zh;
const TZ=EN?'America/New_York':'Asia/Singapore', TZN=EN?'ET':L('新加坡时间','SGT');
const esc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const nz=x=>x!==null&&x!==undefined&&!Number.isNaN(x);
const fpx=x=>!nz(x)?'—':'$'+(x>=100?x.toFixed(2):x.toFixed(2));
const fpc=x=>!nz(x)?'—':(x>0?'+':'')+x.toFixed(2)+'%';
const tfmt=iso=>{try{return new Intl.DateTimeFormat(EN?'en-US':'zh-CN',{timeZone:TZ,month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}).format(new Date(iso))+' '+TZN}catch(e){return iso||'—'}};
const SRC=root.dataset.summary, CDIR=root.dataset.coins;
const ST={ // 内部枚举 → 图标 / 公开文案（与后端 PUBLIC 同源）
 INSUFFICIENT_DATA:['⚪',L('数据过期 / 资料不足','Stale / insufficient data'),'neutral'],
 VETO_OR_BREACH:['🔴',L('风险熔断 / 逻辑重审','Risk breaker / thesis review'),'alert'],
 TAKE_PROFIT_ZONE:['🟠',L('过热 / 兑现观察区','Overheated / profit-taking watch'),'warn'],
 LEFT_VALUE_ZONE:['🟢',L('深值赔率区（左侧参考）','Deep-value odds (left-side ref.)'),'inf'],
 RIGHT_TREND_ZONE:['🟢',L('趋势共振区（右侧参考）','Trend confluence (right-side ref.)'),'inf'],
 WAIT:['🟡',L('观察等待','Watching'),'neutral']};
const BK={GREEN:['●','ok',L('偏绿','Green')],YELLOW:['●','mid',L('中性','Neutral')],RED:['●','bad',L('偏红','Red')],NA:['○','na',L('待接入','Pending')],PENDING:['○','na',L('待复核','To review')]};
let SUM=null, SEC='all', WIN=false; const CO={};
const expired=o=>!o||!o.valid_until_utc||Date.now()>Date.parse(o.valid_until_utc);
/* 过期的快照在前端自动降级成 P0（现价超 2h 没刷新），并退出「仅看触发窗口」 */
const eff=o=>({state:o.decision_state||(o.decision_switch&&o.decision_switch.state),stale:!!expired(o)});
const pill=(s,stale)=>{const x=ST[s]||ST.WAIT;return `<span class="ld-st ${x[2]}"><i>${x[0]}</i><b>${esc(x[1])}</b></span>`+(stale?`<span class="ld-sub">${L('快照已过有效期','Snapshot expired')}</span>`:'')};
const dots=(it)=>{const n=it.dynamic_reds,k=it.known_structural_reds;return `<span class="ld-reds" title="${L('已知结构红灯 '+k+'（只折减参考上限，不占一票否决）；新变红动态红灯 '+n,'Known structural reds '+k+'; new dynamic reds '+n)}">${k?`<span class="rd s">${k}</span>`:''}${n?`<span class="rd d">${n}</span>`:''}${!k&&!n?'<span class="ld-sub">0</span>':''}</span>`};

function macroBar(m){
  if(!m)return '';
  const ok=m.btc_regime&&nz(m.budget_multiplier);
  return `<div class="ld-macro"><span class="ld-sub">${L('上游 BTC 宏观','Upstream BTC macro')}</span> <b>${esc(m.label||'—')}</b>${ok?` <span class="ld-sub">${L('预算系数','budget factor')}</span> <b class="num">${m.budget_multiplier}x</b>`:''}${m.observed_at_utc?` <span class="ld-sub">· ${tfmt(m.observed_at_utc)}</span>`:''}<a class="ld-sub" href="${EN?'/en':''}/macro/">${L('宏观仪表盘 →','Macro →')}</a></div>`}


/* ---------- 三币统一价格尺（core-unified-1.0）：区位 Z1–Z5 + 许可 + 区位刻度尺。2029 情景锚不上尺子，只在详情页情景表里出现 ---------- */
const ZNAME={Z1:L('深水区','Deep value'),Z2:L('低估区','Undervalued'),Z3:L('中性区','Neutral'),Z4:L('偏贵区','Pricey'),Z5:L('过热区','Overheated')};
const ZCOL=['var(--chart-1)','var(--chart-1)','var(--text-muted)','var(--status-warn)','var(--status-alert)'], ZOP=[.95,.5,.2,.5,.66];
const PERM={PAUSE:L('暂停','Paused'),LIMITED:L('受限','Limited'),OPEN:L('放行','Open')};
const PWHY={'宏观逆风':L('宏观逆风','macro headwind'),'事件红':L('事件红','event red')};
const pwhy=r=>(PWHY[r]||String(r).replace(/ 结构红$/,L(' 结构红',' structural red')).replace(/^红灯 (\d+) 盏$/,L('红灯 $1 盏','$1 red lights')));
function zchips(u){
  if(!u||!u.zone)return '';
  const pm=u.permission||{}, why=(pm.reasons||[]).map(pwhy).join(' · ');
  return `<div class="zcs"><span class="zc ${u.zone.toLowerCase()}">${u.zone} ${ZNAME[u.zone]}</span>${pm.level?`<span class="pc ${pm.level.toLowerCase()}" title="${esc(why)}">${L('许可：','Permit: ')}<b>${PERM[pm.level]}</b>${why?`<small>（${esc(why)}）</small>`:''}</span>`:''}</div>`}
function zline(u){ // 一行敏感性：BTC 压力底下修后深水上沿怎么变
  if(!u||!u.sens_deep||!nz(u.sens_deep.z1_top))return '';
  return `<div class="ld-sub">${L('若 BTC 压力底下修到','If the BTC stress floor drops to')} $${u.sens_deep.btc.toLocaleString('en-US')}${L('：深水上沿 → ',': deep-zone top → ')}<b class="num">$${u.sens_deep.z1_top.toFixed(u.sens_deep.z1_top>=100?0:u.sens_deep.z1_top>=10?2:3)}</b></div>`}
/* ---------- 「2029 情景」轨道（1.1）：四档情景锚用空心菱形标在色带上方；灰色，和买入 / 兑现色区分；它们是模型假设，不是挂单价 ---------- */
const SCN={tail:L('尾部','Tail'),weak:L('弱牛','Weak'),base:L('基准','Base'),bull:L('乐观','Bull')};
const scPx=v=>'$'+(v>=100?v.toFixed(2):v.toFixed(2));
const scLab=s=>`${SCN[s.id]||s.name} ${scPx(s.price)} · ${Math.round(s.weight*100)}%`;
const scTip=s=>L(`${SCN[s.id]||s.name}：扣折价前原值 $${s.price_raw}，概率 ${Math.round(s.weight*100)}% 为模型假设`,`${SCN[s.id]||s.name}: pre-haircut value $${s.price_raw}; the ${Math.round(s.weight*100)}% probability is a model assumption`);
const scRange=(scen,lo,hi)=>scen&&scen.length?[Math.min(lo,Math.min(...scen.map(s=>s.price))*0.85),Math.max(hi,Math.max(...scen.map(s=>s.price))*1.1)]:[lo,hi];
function scTrackM(scen,X){ // 手机 / 卡片：HTML 轨道，标签两行错开
  if(!scen||!scen.length)return '';
  return `<div class="sc-m" aria-label="${L('2029 情景','2029 scenarios')}"><span class="sc-cap">${L('2029 情景（模型假设，不是挂单价）','2029 scenarios (model assumptions, not order prices)')}</span><i class="sc-ln"></i>${scen.map((s,i)=>{const x=X(s.price);return `<span class="sl r${i%2}" style="left:${x.toFixed(1)}%;transform:translateX(${x<16?'0':x>84?'-100%':'-50%'})" title="${esc(scTip(s))}">${esc(scLab(s))}</span><i class="sd" style="left:${x.toFixed(1)}%" title="${esc(scTip(s))}"></i>`}).join('')}</div>`}
function scenFold(u,p){ // 卡片里的可折叠情景表：情景 × 概率 × 情景锚 × 较现价倍数，表尾写 EV 公式
  if(!u||!u.scenarios||!u.scenarios.length)return '';
  const sc=u.scenarios, rows=sc.map(s=>`<tr><td>${SCN[s.id]||esc(s.name)}</td><td class="num">${Math.round(s.weight*100)}%</td><td class="num" title="${esc(scTip(s))}">${scPx(s.price)}</td><td class="num">${nz(p)&&p>0?(s.price/p).toFixed(2)+'×':'—'}</td></tr>`).join('');
  const f=sc.map(s=>`${s.weight.toFixed(2)}×${s.price.toFixed(2)}`).join(' + ');
  return `<details class="ld-fold ld-sc"><summary>${L('情景表 · 2029-04','Scenarios · 2029-04')}</summary><table class="lv-t"><thead><tr><th>${L('情景','Scenario')}</th><th class="num">${L('概率','Prob.')}</th><th class="num">${L('情景锚','Anchor')}</th><th class="num">${L('较现价','vs now')}</th></tr></thead><tbody>${rows}</tbody></table><p class="lv-note">EV = ${f} = <b class="num">${scPx(u.ev)}</b>；${L('情景锚是 2029-04 某种世界状态下的模型价格（已扣单客户端折价），不是挂单价，概率是模型假设。','anchors are model prices in one 2029-04 world state (after the client haircut), not order prices; probabilities are model assumptions.')}</p></details>`}

function zoneLad(b,fl,hot,p,hotLbl,flLbl,scen){ // b = [Z1 上沿, Z2 上沿, Z3 上沿, Z4 上沿(= 过热线)]；对数刻度
  if(!nz(p)||!b||b.length<4)return '';
  const [lo,hi]=scRange(scen,Math.min(fl*0.85,p*0.9),Math.max(b[3]*1.25,p*1.1)), lg=Math.log, X=v=>Math.max(0,Math.min(100,(lg(v)-lg(lo))/(lg(hi)-lg(lo))*100));
  const E=[lo,...b,hi], seg=E.slice(0,-1).map((a,k)=>`<i style="left:${X(a).toFixed(2)}%;width:${(X(E[k+1])-X(a)).toFixed(2)}%;background:${ZCOL[k]};opacity:${ZOP[k]}"></i>`).join('');
  const lab=E.slice(0,-1).map((a,k)=>`<span style="left:${((X(a)+X(E[k+1]))/2).toFixed(1)}%;color:${k===2?'var(--text-secondary)':ZCOL[k]}">Z${k+1}</span>`).join('');
  const fx=X(fl), hx=X(hot), px=X(p), sh=v=>'$'+(v>=1000?Math.round(v).toLocaleString('en-US'):v>=100?v.toFixed(0):v>=10?v.toFixed(2):v.toFixed(3));
  return `<div class="zl-w">${scTrackM(scen,X)}<div class="cl-lad zl"><div class="cl-now" style="left:${px.toFixed(1)}%"><span>${L('现价 ','Now ')}${sh(p)}</span></div><div class="cl-bar">${seg}<b style="left:${px.toFixed(1)}%"></b></div>
   <div class="zl-z">${lab}</div>
   <div class="zl-k"><span style="left:${fx.toFixed(1)}%;transform:translateX(${fx<18?'0':'-50%'})"><i class="tk"></i>${flLbl} ${sh(fl)}</span><span style="left:${hx.toFixed(1)}%;transform:translateX(${hx>82?'-100%':'-50%'})"><i class="tk"></i>${hotLbl} ${sh(hot)}</span></div></div></div>`}
function zux(parts){return `<div class="ld-sub ld-ux">${parts.filter(Boolean).join(' <i>│</i> ')}</div>`}
const fpp=x=>!nz(x)?'—':(x>0?'+':'')+(x*100).toFixed(1)+'%';

function list(){
  const items=SUM.items, secs=['all',...new Set(items.map(i=>i.sector_label))];
  const all=[L('全部','All'),L('L1 公链','L1'),L('平台币','Exchange tokens'),L('生息稳定币','Yield stables'),L('DeFi 现金流','DeFi cash-flow')];
  const names=['all','L1 公链','平台币','生息稳定币','DeFi 现金流'];
  let rows=items.filter(i=>SEC==='all'||i.sector_label===SEC);
  const inWin=i=>{const e=eff(i);return !e.stale&&i.in_window&&i.evaluation_status==='VALID'};
  if(WIN)rows=rows.filter(inWin);
  const pills=names.map((n,k)=>`<button type="button" class="ld-pill${SEC===n?' on':''}" data-sec="${esc(n)}">${all[k]}${n!=='all'?` <span class="ld-sub">${items.filter(i=>i.sector_label===n).length+(n==='平台币'&&HYPE?1:0)}</span>`:''}</button>`).join('');
  return `${macroBar(SUM.macro_ref)}
  <div class="ld-bar"><div class="ld-pills">${pills}</div><label class="ld-tg"><input type="checkbox" id="ld-win"${WIN?' checked':''}><span class="sw"></span>${L('仅看触发窗口','Trigger window only')}</label></div>
  <div class="ld-cards">${btcCard()}${rows.map(card).join('')}${nearCard()}${hypeCard()}${rows.length||nearCard()||hypeCard()||btcCard()?'':`<div class="ld-empty">${WIN?L('当前没有处在触发窗口的标的（数据过期的不计入）','No asset is in a trigger window (stale data excluded)'):L('这个赛道暂无标的','No assets in this sector yet')}</div>`}</div>
  <p class="ld-foot">${L('快照 ','Snapshot ')}${tfmt(SUM.generated_at_utc)} · ${L('有效至 ','valid until ')}${tfmt(SUM.valid_until_utc)} · ${L('点卡片进决策台；信号阈值为初值，未回测。','Tap a card for the desk; thresholds are first-pass, not backtested.')}</p>`}

/* NEAR 是独立的公开研究页（/core/near/，V2.1 情景模型，不走这里的仓位决策台）：总表里只放一张入口卡 */
let NEAR=null;
fetch('/data/leaders/near/valuation.json?v='+Math.floor(Date.now()/36e5)).then(r=>r.ok?r.json():null).then(v=>{if(!v)return;return fetch('/data/leaders/near/red-team.json?v='+Math.floor(Date.now()/36e5)).then(r=>r.ok?r.json():null).then(t=>{NEAR={v,t};if(SUM&&!(location.hash||'').includes('leaders/'))render()})}).catch(()=>{});
/* HYPE 同理：公开研究页（/core/hype/，V2.2），总表放一张入口卡，归「平台币」赛道；不出仓位 / 买卖用语 */
let HYPE=null;
fetch('/data/leaders/hype/live_price.json?v='+Math.floor(Date.now()/36e5)).then(r=>r.ok?r.json():null).then(v=>{if(!v)return;HYPE=v;if(SUM&&!(location.hash||'').includes('leaders/'))render()}).catch(()=>{});
function hypeCard(){
  if(!HYPE||WIN||!(SEC==='all'||SEC==='平台币'))return '';
  const lv=HYPE.live, g=HYPE.gate, ev=HYPE.evaluation, sc=ev.sotp_scenarios, ST={ABOVE_BULL_SCENARIO:L('高于牛档情景','Above bull case'),BETWEEN_BASE_AND_BULL:L('基档与牛档之间','Base to bull'),BETWEEN_BEAR_AND_BASE:L('熊档与基档之间','Bear to base'),AT_OR_BELOW_BEAR_SCENARIO:L('熊档或以下','At / below bear')};
  return `<a class="ld-ci neutral" href="${EN?'/en':''}/core/hype/" style="text-decoration:none;color:inherit">
   <div class="ld-ch"><div><b class="ld-sym">HYPE</b> <span class="ld-sub">${L('平台币 · 研究页','Exchange token · research page')}</span></div><span class="ld-sub">${esc(g.gate_status)}</span></div>
   <div class="ld-cs"><span class="ic">⚪</span><b>${ST[lv.model_a_state]||'—'}</b></div>
   <div class="ld-ck"><div><span class="ld-sub">${L('现价','Price')}</span><b class="num">${nz(lv.price_usd)?'$'+lv.price_usd.toFixed(2):'—'}</b></div><div><span class="ld-sub">H</span><b class="num">${nz(lv.holder_yield_h_30d_ann_pct)?lv.holder_yield_h_30d_ann_pct.toFixed(2)+'%':'—'}</b></div><div><span class="ld-sub">${L('牛档','Bull')}</span><b class="num">$${sc.bull.price_circ.toFixed(2)}</b></div></div>
   <div class="ld-sub ld-cf">${HYPE.stale?L('快照已过期 · ','Stale · '):''}${L('V2.2 价格水位模型','V2.2 price-level model')}</div></a>`}
function nearCard(){
  if(!NEAR||WIN||!(SEC==='all'||SEC==='L1 公链'))return '';
  const v=NEAR.v, u=v.unified, lv=v.price_levels||{};
  const ux=u?zux([`${L('期望倍数 ','EV mult. ')}<b class="num">${u.ev_multiple.toFixed(2)}×</b>`,`${L('赔率 ','Odds ')}<b class="num">${u.odds_w_d.toFixed(2)} : 1</b>`,`${L('尾部覆盖 ','Tail cover ')}<b class="num">${u.tail_cover.toFixed(2)} : 1</b>`,`${L('年化 ','Ann. ')}<b class="num">${fpp(u.ann_arith)} / ${fpp(u.ann_geo)}</b>`]):'';
  const zl=lv.zone_lines;
  return `<a class="ld-ci neutral" href="${EN?'/en':''}/core/near/" style="text-decoration:none;color:inherit">
   <div class="ld-ch"><div><b class="ld-sym">NEAR</b> <span class="ld-sub">${L('L1 公链 · 研究页','L1 · research page')}</span></div><span class="ld-sub">${esc(NEAR.t?NEAR.t.overall_gate_status:'')}</span></div>
   ${zchips(u)}
   <div class="ld-ck"><div><span class="ld-sub">${L('现价','Price')}</span><b class="num">${nz(v.p0_usd)?'$'+v.p0_usd.toFixed(3):'—'}</b></div><div><span class="ld-sub">${L('距深水上沿','To deep-zone top')}</span><b class="num">${u?fpc(u.pct_to_z1_top*100):'—'}</b></div><div><span class="ld-sub">EV / P₀</span><b class="num">${nz(v.ev_multiple)?v.ev_multiple.toFixed(2)+'x':'—'}</b></div></div>
   ${zl&&u?zoneLad([zl.z1_top,zl.ev_half,zl.ev_125,zl.ev],lv.stress_floor,zl.ev,v.p0_usd,L('过热线','Overheat'),L('压力底','Stress'),u.scenarios):''}${ux}${scenFold(u,v.p0_usd)}${zline(u)}
   <div class="ld-sub ld-cf">${v.stale?L('快照已过期 · ','Stale · '):''}${L('V2.1 情景模型 · core-unified-1.1','V2.1 scenarios · core-unified-1.1')}</div></a>`}

/* 总览卡片（最多 10 张一屏看完）：状态灯 + 现价 + 距下一动作价 + 修正盈亏比 + 迷你价格梯 */
/* 卡片太小，价格轴看不清（大叔 12-17）：卡片只用一行文字给关键价位 */
function keyline(i){
  const L_=i.ladder||[], g=re=>L_.filter(q=>re.test(q[1])).map(q=>q[0]), p=i.current_price;
  const buy=g(/左|熊底|压力底/).sort((a,b)=>b-a), tp=g(/止盈|兑现/), c=CO[i.symbol];
  const sell=i.tp_tiers||(c?c.valuation.anchors.take_profit_tiers:tp); if(!buy.length||!sell.length)return '';
  const lo=Math.min(buy[buy.length-1]*0.8,p||1e9), hi=Math.max(sell[sell.length-1]*1.15,p||0);
  return cardLad(grade(buy,sell,lo,hi,'var(--chart-1)','var(--chart-4)'),p,lo,hi,buy[0],sell[0],L('买入','Buy'),L('兑现','TP'))}
function card(i){
  const e=eff(i),st=ST[e.state]||ST.WAIT, u=i.unified;
  const ux=u?zux([`${L('期望倍数 ','EV mult. ')}<b class="num">${u.ev_multiple.toFixed(2)}×</b>`,`${L('赔率 ','Odds ')}<b class="num">${u.odds_w_d.toFixed(2)} : 1</b>`,`${L('尾部覆盖 ','Tail cover ')}<b class="num">${u.tail_cover.toFixed(2)} : 1</b>`,`${L('年化 ','Ann. ')}<b class="num">${fpp(u.ann_arith)} / ${fpp(u.ann_geo)}</b>`]):'';
  const zb=u&&u.lines?zoneLad([u.lines.z1_top,u.lines.ev_half,u.lines.ev_125,u.lines.ev],u.D.used,u.lines.ev,i.current_price,L('过热线','Overheat'),L('压力底','Stress'),u.scenarios):keyline(i);
  return `<article class="ld-ci ${st[2]}" data-go="${esc(i.symbol)}" tabindex="0" role="link">
   <div class="ld-ch"><div><b class="ld-sym">${esc(i.symbol)}</b> <span class="ld-sub">${esc(i.sector_label)}</span>${i.reminders?` <span class="ld-flagn" title="${L('有待办提醒','Reminders pending')}">⚑ ${i.reminders}</span>`:''}</div>${dots(i)}</div>
   ${zchips(u)}
   <div class="ld-cs"><span class="ic">${st[0]}</span><b>${esc(st[1])}</b></div>
   <div class="ld-ck"><div><span class="ld-sub">${L('现价','Price')}</span><b class="num">${fpx(i.current_price)}</b></div><div><span class="ld-sub">${L('距深水上沿','To deep-zone top')}</span><b class="num">${u?fpc(u.pct_to_z1_top*100):'—'}</b></div><div><span class="ld-sub">${L('距下一动作价','To next')}</span><b class="num">${nz(i.pct_to_next_trigger)?fpc(i.pct_to_next_trigger):'—'}</b></div></div>
   ${zb}${ux}${scenFold(u,i.current_price)}${zline(u)}<div class="ld-sub ld-cf">${(e.stale?L('快照已过期 · ','Stale · '):'')+esc(i.next_trigger_label||'')+(nz(i.cap_pct)?` · ${L('仓位上限','cap')} ${i.cap_pct}%`:'')}</div></article>`}

/* BTC 卡：同一卡片组件，MVRV 分档（没有 EV / 赔率，显示「—」）；详情在宏观页和 12-13 研报 */
function btcCard(){
  const b=SUM&&SUM.btc_card; if(!b||WIN||!(SEC==='all'||SEC==='L1 公链'))return '';
  const bo=b.current_band||{}, ln=b.lines, base=EN?'/en':'';
  const why=L('BTC 用 MVRV 分档，不做 2029 情景 EV；区位以全网成本（已实现价格）为尺。','BTC uses MVRV bands, not a 2029 scenario EV; zones are cut on the realized price.');
  return `<article class="ld-ci neutral" id="ld-btc">
   <div class="ld-ch"><div><b class="ld-sym">BTC</b> <span class="ld-sub">${L('L1 公链 · MVRV 分档','L1 · MVRV bands')}</span></div><span class="ld-sub">MVRV <b class="num">${nz(b.mvrv)?b.mvrv.toFixed(3):'—'}</b></span></div>
   ${zchips(b)}
   <div class="ld-ck"><div><span class="ld-sub">${L('现价','Price')}</span><b class="num">${fpx(b.price)}</b></div><div><span class="ld-sub">${L('距深水上沿','To deep-zone top')}</span><b class="num">${fpc(b.pct_to_z1_top*100)}</b></div><div><span class="ld-sub">${L('EV / 赔率','EV / odds')} <button type="button" class="ib" title="${esc(why)}" aria-label="${esc(why)}">ⓘ</button></span><b class="num">—</b></div></div>
   ${zoneLad([ln['mvrv_1.0'],ln['mvrv_1.5'],ln['mvrv_2.0'],ln['mvrv_2.5']],b.D.used,ln['mvrv_2.5'],b.price,L('过热线 MVRV 2.5','Overheat MVRV 2.5'),L('压力底','Stress'))}
   ${zux([bo.band?`MVRV ${esc(bo.band)} ${L('档两年后中位 ','band, 2y median ')}<b class="num">${bo.median_x}×</b>`:'',bo.band?`${L('最差 ','worst ')}<b class="num">${bo.worst_x}×</b>`:'',bo.band?`${L('赚钱 ','win ')}<b class="num">${Math.round(bo.win*100)}%</b>`:''])}
   ${zline(b)}
   <div class="ld-sub ld-cf">${L('左侧三批 MVRV 0.86–1.0 / 0.79–0.86 / 0.69–0.79；止盈 MVRV 2.0 / 2.5 / L2 顶部风险区。','Left-side batches at MVRV 0.86–1.0 / 0.79–0.86 / 0.69–0.79; take profit at MVRV 2.0 / 2.5 / L2 top-risk zone.')} <a href="${base}/macro/">${L('宏观 L2 →','Macro L2 →')}</a> · <a href="${base}/reports/2026-12-13-btc-40k-bottom/">${L('研报 →','Report →')}</a></div></article>`}

/* 价格水位尺：横向（宽屏）+ 竖向梯（窄屏）共用同一份点位 */
/* 价格轴（12-17 起和 NEAR 页同一套）：买入区 / 兑现区分色，标签按位置分四行错开、不重叠；窄屏改竖向梯 */
/* 分档着色（大叔 12-17：一眼看出买 / 卖，深水区颜色更深）：买入档往下越深，卖出档往上越深 */
const DEPTH=[.38,.58,.8,1];
function grade(buy,sell,lo,hi,bc,sc,bl,sl){ // buy 由高到低，sell 由低到高
  const z=[];
  buy.forEach((v,k)=>z.push([buy[k+1]!=null?buy[k+1]:lo,v,k===0?bl:'',bc,DEPTH[Math.min(k,3)]]));
  sell.forEach((v,k)=>z.push([v,sell[k+1]!=null?sell[k+1]:hi,k===0?sl:'',sc,DEPTH[Math.min(k,3)]]));
  return z}
/* 总表卡片价格轴：分档色带 + 现价标记 + 两端门槛价 */
function cardLad(z,p,lo,hi,bTop,sBot,bl,sl){
  if(!nz(p))return '';
  const X=v=>Math.max(0,Math.min(100,(Math.log(v)-Math.log(lo))/(Math.log(hi)-Math.log(lo))*100)), px=X(p);
  return `<div class="cl-lad"><div class="cl-now" style="left:${px.toFixed(1)}%"><span>${L('现价 ','Now ')}${fpx(p)}</span></div><div class="cl-bar">${z.map(s=>`<i style="left:${X(s[0]).toFixed(2)}%;width:${(X(s[1])-X(s[0])).toFixed(2)}%;background:${s[3]};opacity:${s[4]}"></i>`).join('')}<b style="left:${px.toFixed(1)}%"></b></div>
   <div class="cl-lb"><span style="left:${X(bTop).toFixed(1)}%;transform:translateX(-${(X(bTop)<30?X(bTop)/.3:100).toFixed(0)}%);color:${z[0][3]}">${bl} ≤ $${bTop}</span><span style="left:${X(sBot).toFixed(1)}%;transform:translateX(-${(X(sBot)>70?(X(sBot)-70)/.3:0).toFixed(0)}%);color:${z[z.length-1][3]}">${sl} ≥ $${sBot}</span></div></div>`}
function ladderSVG(pts,zones,p,lo,hi,scen){
  const W=760,H=196,pl=14,pr=14,ax=100,X=v=>pl+(Math.log(v)-Math.log(lo))/(Math.log(hi)-Math.log(lo))*(W-pl-pr);
  let g=zones.map(z=>`<rect x="${X(Math.max(lo,z[0])).toFixed(1)}" y="${ax-10}" width="${(X(Math.min(hi,z[1]))-X(Math.max(lo,z[0]))).toFixed(1)}" height="20" fill="${z[3]}" opacity="${z[4]||.16}"/>`+(z[2]?`<text x="${X(Math.sqrt(Math.max(lo,z[0])*Math.min(hi,z[1]))).toFixed(1)}" y="${ax+24}" text-anchor="middle" font-size="11" font-weight="700" fill="${z[3]}">${esc(z[2])}</text>`:'')).join('')+`<line x1="${pl}" x2="${W-pr}" y1="${ax}" y2="${ax}" stroke="var(--chart-axis)"/>`;
  const PX=nz(p)&&p>0?Math.max(pl+46,Math.min(W-pr-46,X(Math.max(lo,Math.min(hi,p))))):null, rows=[[ax-30,-1e9],[ax+50,-1e9],[ax-56,-1e9],[ax+76,-1e9]], fmt=v=>'$'+(v>=100?v.toFixed(0):v.toFixed(2));
  pts.slice().sort((a,b)=>a[0]-b[0]).forEach(q=>{const x=X(q[0]),w=Math.max(q[1].length*11,fmt(q[0]).length*7)+10;
    let r=rows.find(r=>x-w/2>r[1]&&!(r[0]<ax&&PX!=null&&Math.abs(x-PX)<w/2+4))||rows.find(r=>r[0]>ax&&x-w/2>r[1])||rows.reduce((a,b)=>a[1]<b[1]?a:b); r[1]=x+w/2;
    const up=r[0]<ax, ty=r[0];
    g+=`<line x1="${x.toFixed(1)}" x2="${x.toFixed(1)}" y1="${up?ty+4:ax+10}" y2="${up?ax-10:ty-22}" stroke="${q[2]}" stroke-width="1" opacity=".45"/><line x1="${x.toFixed(1)}" x2="${x.toFixed(1)}" y1="${ax-10}" y2="${ax+10}" stroke="${q[2]}" stroke-width="2"/><text x="${x.toFixed(1)}" y="${ty-10}" text-anchor="middle" font-size="11" fill="${q[2]}">${esc(q[1])}</text><text x="${x.toFixed(1)}" y="${ty+2}" text-anchor="middle" font-size="11" font-family="var(--mono)" fill="var(--text-secondary)">${fmt(q[0])}</text>`});
  if(nz(p)&&p>0){const x=Math.max(pl+46,Math.min(W-pr-46,X(Math.max(lo,Math.min(hi,p)))));g+=`<line x1="${x}" x2="${x}" y1="${ax-12}" y2="${ax+12}" stroke="var(--text-primary)" stroke-width="3"/><circle cx="${x}" cy="${ax}" r="5" fill="var(--text-primary)"/><line x1="${x}" x2="${x}" y1="20" y2="${ax-12}" stroke="var(--text-primary)" stroke-width="1" stroke-dasharray="2 3"/><rect x="${x-50}" y="2" width="100" height="18" rx="4" fill="var(--text-primary)"/><text x="${x}" y="15" text-anchor="middle" font-size="12" font-weight="700" font-family="var(--mono)" fill="var(--text-inverse)">${L('现价 ','Now ')}${fpx(p)}</text>`}
  const DY=scen&&scen.length?74:0, XS=v=>pl+(Math.log(v)-Math.log(lo))/(Math.log(hi)-Math.log(lo))*(W-pl-pr);
  let tr='';
  if(DY){tr=`<text x="${pl}" y="10" font-size="10.5" fill="var(--text-muted)">${L('2029 情景（模型假设，不是挂单价）','2029 scenarios (model assumptions, not order prices)')}</text><line x1="${pl}" x2="${W-pr}" y1="60" y2="60" stroke="var(--border-strong)" stroke-dasharray="3 4" opacity=".7"/>`+scen.map((s,i)=>{const x=XS(s.price),tx=Math.max(pl+62,Math.min(W-pr-62,x)),ly=i%2?42:26;return `<g><title>${esc(scTip(s))}</title><line x1="${x.toFixed(1)}" x2="${x.toFixed(1)}" y1="${ly+4}" y2="54" stroke="var(--text-muted)" opacity=".35"/><text x="${tx.toFixed(1)}" y="${ly}" text-anchor="middle" font-size="11" fill="var(--text-secondary)">${esc(scLab(s))}</text><path d="M${x.toFixed(1)} 54 l6 6 l-6 6 l-6 -6z" fill="var(--bg-surface)" stroke="var(--text-muted)" stroke-width="1.7"/></g>`}).join('')}
  return `<svg class="ld-ruler-svg" viewBox="0 0 ${W} ${H+DY}" role="img" aria-label="${L('价格轴','Price ladder')}" style="width:100%;height:auto;display:block;overflow:visible">${tr}<g transform="translate(0,${DY})">${g}</g></svg>`}
/* 手机版价格轴（≤767px 替代横向 SVG；SOL / NEAR 共用同一画法）：从高到低，分区底色，现价插在中间，带距现价 */
function ladderV(pts,zones,p,scen){ /* 手机：分档色带 + 2029 情景轨道（逐档解释在下面的价位表） */
  const bc=zones[0][3], sc=zones[zones.length-1][3], bTop=Math.max(...zones.filter(z=>z[3]===bc).map(z=>z[1])), sBot=Math.min(...zones.filter(z=>z[3]===sc).map(z=>z[0]));
  const vs=pts.map(q=>q[0]).concat(nz(p)?[p]:[]), [lo,hi]=scRange(scen,Math.min(...vs)*0.85,Math.max(...vs)*1.12), nm=z=>z[2].replace(/区| zone/,'');
  const X=v=>Math.max(0,Math.min(100,(Math.log(v)-Math.log(lo))/(Math.log(hi)-Math.log(lo))*100));
  return `<div class="lad-v">${scTrackM(scen,X)}${cardLad(zones,p,lo,hi,bTop.toFixed(2),sBot.toFixed(2),nm(zones[0]),nm(zones.filter(z=>z[2]).slice(-1)[0]))}</div>`}
/* 价位解释表（大叔 12-18：上面价格轴、下面逐档解释，两币同构） */
function lvTable(rows,p,nowWhy,note){ // rows: [名称, 价格, 怎么来的, 颜色]
  const pf=v=>'$'+v.toFixed(2), r=rows.slice().sort((a,b)=>b[1]-a[1]);
  const now=`<tr class="now"><td><b>▶ ${L('现价','Now')}</b></td><td class="num"><b>${fpx(p)}</b></td><td class="num">—</td><td class="lv-why">${esc(nowWhy)}</td></tr>`;
  let ins=false,tr='';
  r.forEach(q=>{if(!ins&&nz(p)&&p>=q[1]){tr+=now;ins=true}const d=nz(p)?(q[1]/p-1)*100:null;
    tr+=`<tr><td><span style="color:${q[3]}">${esc(q[0])}</span><div class="lv-why-m">${esc(q[2])}</div></td><td class="num">${pf(q[1])}</td><td class="num ${d==null?'':d>=0?'up':'dn'}">${d==null?'—':(d>0?'+':'')+d.toFixed(1)+'%'}</td><td class="lv-why">${esc(q[2])}</td></tr>`});
  if(!ins&&nz(p))tr+=now;
  return `<div class="lv-wrap"><table class="lv-t"><thead><tr><th>${L('价位','Level')}</th><th class="num">${L('价格','Price')}</th><th class="num">${L('距现价','vs now')}</th><th class="lv-why">${L('怎么来的','Derived from')}</th></tr></thead><tbody>${tr}</tbody></table>${note?`<p class="lv-note">${note}</p>`:''}</div>`}
function ruler(c,sym){
  const a=c.valuation.anchors, t=c.valuation.left_tiers, p=c.valuation.current_price, u=c.unified;
  const C={x:'var(--status-alert)',l:'var(--chart-1)',w:'var(--text-muted)',t:'var(--chart-4)'};
  const tp=a.take_profit_tiers, sig=a.take_profit_signal, scen=u&&u.scenarios;
  /* 尺子：压力底 / 左侧三档 / 区位线 + 兑现四档；2029 情景锚只在上方灰色「2029 情景」轨道里（空心菱形），不当挂单价 */
  const pts=[[a.stress_floor,L('深压力底','Deep stress'),C.x],[a.bear_floor,L('压力底','Stress floor'),C.x],...t.map(x=>[x.trigger_price,L('左侧','L')+x.tier,C.l]),...tp.map((x,i)=>[x,L('止盈','TP')+(i+1),C.t])];
  const [lo,hi]=scRange(scen,Math.min(a.stress_floor*0.8,p||1e9),Math.max(tp[tp.length-1]*1.1,p||0));
  const zones=grade([...t.map(x=>x.trigger_price),a.bear_floor,a.stress_floor],tp,lo,hi,'var(--chart-1)','var(--chart-4)',L('买入区','Buy zone'),L('兑现区','Take-profit zone'));
  const horiz=ladderSVG(pts,zones,p,lo,hi,scen);
  const TPT=[L('进入 Z4 偏贵区（EV ÷ 1.25）','Enters Z4 (EV ÷ 1.25)'),L('进入 Z5 过热区（现价 ≥ 2029 全情景期望 EV）','Enters Z5 (price ≥ the weighted 2029 EV)'),L('基准情景锚（高于 EV）','Base scenario anchor (above EV)'),L('乐观情景锚（高于 EV）','Bull scenario anchor (above EV)')];
  const rows=[[L('深压力底','Deep stress'),a.stress_floor,L('BTC 跌到均衡价格 $35,700 情景下的压力底；跌破 = 熔断，冻结加仓并重审','Stress floor if BTC hits the $35,700 balanced price; below = halt'),C.x],
    [L('压力底','Stress floor'),a.bear_floor,L('= min(β 路径, 比值路径)：BTC 压力底 $38,200（MVRV 0.75）情景下 SOL 的价格，每月冻结；跌破 = 暂停按压力底算赔率','= min(beta route, ratio route) under the $38,200 BTC stress floor; frozen monthly; below = odds paused'),C.x],
    ...t.map(x=>[L('左侧 ','Left ')+x.tier+' · '+x.name+(nz(p)&&p<=x.trigger_price?' ✓':''),x.trigger_price,L(`对压力底的赔率 ${x.rr_adj} : 1（第 1 档 = Z1 深水区上沿）· 权重 ${x.base_weight_pct}%`+(nz(x.effective_weight_pct)?`（按宏观 ×${c.macro_ref.budget_multiplier} 折算 ${x.effective_weight_pct}%）`:''),`Odds ${x.rr_adj} : 1 vs the stress floor (tier 1 = Z1 top) · weight ${x.base_weight_pct}%`+(nz(x.effective_weight_pct)?` (macro-adjusted ${x.effective_weight_pct}%)`:'')),C.l]),
    ...tp.map((x,i)=>[L('止盈 ','TP ')+(i+1),x,TPT[i]+L(' · 兑现 25%',' · take 25%'),C.t])];
  const sigRow=sig?`<p class="lv-note"><b>${L('信号档（不设价格）','Signal tier (no price)')}</b>：${esc(sig.rule)}</p>`:'';
  const scenT=u&&u.scenarios?scenTable(u):'';
  return horiz+ladderV(pts,zones,p,scen)+lvTable(rows,p,c.decision_switch?c.decision_switch.public_label||'':'',L('买入档 = 弱牛对压力底的赔率达到 3 / 5 / 8 : 1 时的价格，(弱牛 + k × 压力底) ÷ (k + 1)；赔率修正 = (弱牛 − 价格) ÷ max(价格 − 压力底, 0.2 × 价格)；止盈四档各兑现 25%：EV ÷ 1.25、EV、基准情景锚、乐观情景锚，只有高于 EV 的情景锚能进兑现档，弱牛 / 尾部永远不能；按 UTC 日收盘触发、5% 迟滞；先验未回测。','Buy steps: price where weak-bull odds vs the stress floor reach 3/5/8 : 1. Four take-profit tiers of 25% each: EV ÷ 1.25, EV, base anchor, bull anchor — only scenario anchors above EV can be tiers; weak bull / tail never. Priors, not backtested.'))+sigRow+scenT}
/* 情景表（U3 隐含份额披露）：情景锚 = 2029-04 某种世界状态下的模型价格，不是挂单价 */
function scenTable(u){
  const sc=u.scenarios||[], ims=u.implied_shares||{}, nm={tail:L('极端尾部','Tail'),weak:L('压力弱牛','Weak bull'),base:L('基准','Base'),bull:L('乐观','Bull')};
  const rows=sc.map(x=>{const im=ims[x.id];return `<tr><td>${nm[x.id]||esc(x.name)}</td><td class="num">${Math.round(x.weight*100)}%</td><td class="num">${fpx(x.price)}</td><td class="num">${im?(im.implied_share_pre_discount*100).toFixed(2)+'%':'—'}</td><td class="num">${im?fpc(im.vs_1120*100):'—'}</td></tr>`}).join('');
  return `<details class="ld-fold"><summary>${L('情景表（2029-04）','Scenario table (2029-04)')} <span class="ld-sub">${L('情景锚 = 2029-04 某种世界状态下的模型价格，不是挂单价','Scenario anchor = model price in one 2029-04 world state, not an order price')}</span></summary>
   <div class="lv-wrap"><table class="lv-t"><thead><tr><th>${L('情景','Scenario')}</th><th class="num">${L('权重','Weight')}</th><th class="num">${L('模型价（已扣单客户端 12.5%）','Model price (after 12.5% client haircut)')}</th><th class="num">${L('隐含份额','Implied share')}</th><th class="num">${L('较 11-20 份额','vs 11-20 share')}</th></tr></thead><tbody>${rows}</tbody></table>
   <p class="lv-note">${L(`加权 EV $${u.ev.toFixed(2)}（${u.ev_multiple.toFixed(2)}×），算术年化 ${fpp(u.ann_arith)} / 几何年化 ${fpp(u.ann_geo)}。隐含份额 = 折价前情景价 × 2029 流通 ÷ 当时加密总市值。`,`Weighted EV $${u.ev.toFixed(2)} (${u.ev_multiple.toFixed(2)}×); arithmetic ${fpp(u.ann_arith)} / geometric ${fpp(u.ann_geo)} annualized. Implied share = pre-haircut price × 2029 supply ÷ total crypto market cap.`)}</p></div></details>`}

function bucketHTML(b){const k=BK[b.status]||BK.NA;return `<li><span class="bk ${k[1]}">${k[0]}</span><div><b>${esc(b.name)}</b> <span class="ld-sub">${k[2]}</span><div class="ld-sub">${esc(b.summary)}</div></div></li>`}

function eventCard(ev){
  let inner;
  if(!ev||ev.scan_status!=='OK')inner=`<div class="ld-sub">${L('事件扫描暂不可用','Event scan unavailable')}</div>`;
  else if(!ev.active)inner=`<div class="ld-sub">${L('近期无重大事件','No major recent events')}</div>`;
  else inner=`<div><b>${esc(ev.event_title)}</b></div><div class="ld-sub">${L('定性','Type')}：${esc(ev.impact_label||ev.impact_type)} · ${L('触发','Triggered')} ${tfmt(ev.triggered_at_utc)} · ${esc(ev.trigger_value)}</div><div class="ld-sub">${(ev.source_urls||[]).map(u=>`<a href="${esc(u)}" target="_blank" rel="noopener nofollow">${L('原文','Source')}</a>`).join(' · ')}</div>`;
  return `<details class="ld-fold"><summary>${L('AI 突发事件卡','AI event card')} <span class="ld-sub">${ev&&ev.active?L('有事件','1 event'):L('只读，不参与判灯','read-only, no say in the light')}</span></summary>${inner}</details>`}

const LV={high:'bad',mid:'mid',low:'na'};
const remind=r=>(r&&r.length)?`<ul class="ld-rem">${r.map(x=>`<li class="${LV[x.level]||'na'}"><b>${x.level==='high'?L('待办','To do'):x.level==='mid'?L('留意','Note'):L('提醒','Tip')}</b> ${esc(x.text)}</li>`).join('')}</ul>`:'';
const EVD={};
const U=v=>(v==null||v==='U'||v==='null')?`<i class="ld-sub">${L('未提供','not provided')}</i>`:esc(String(v));
const SRC_=u=>(u&&u!=='U')?`<a href="${esc(u)}" target="_blank" rel="noopener nofollow">${L('来源','src')}</a>`:`<i class="ld-sub">${L('无来源','no source')}</i>`;
function evid(sym){
  const e=EVD[sym]; if(e===undefined)return '';
  if(!e)return `<details class="ld-fold"><summary>${L('论证过程','Reasoning')}</summary><div class="ld-sub">${L('暂无论证稿','No write-up yet')}</div></details>`;
  const d=e.doc, bad=e.claude_checks.filter(x=>!x.ok).length, B=`<span class="badge">${L('人工判断·未回测','judgement · untested')}</span>`;
  const anc=d.anchors.map(a=>`<tr><td><b>${esc(a.key)}</b><div class="num">${esc(a.value)}</div></td><td>${esc(a.meaning)}<div class="ld-sub">${L('算法','Method')}：${esc(a.formula)}</div><div class="ld-sub">${L('证伪','Invalid if')}：${esc(a.invalidation)} · ${L('复核','Review')} ${esc(a.next_review)}</div><div class="ld-sub">${a.inputs.map(i=>esc(i.name)+'='+esc(i.value)+' '+SRC_(i.source_url)).join(' · ')}</div></td></tr>`).join('');
  const sc=d.ev_scenarios.map(x=>`<tr><td>${esc(x.name)}</td><td class="num">$${x.price}</td><td class="num">${Math.round(x.probability*100)}%</td><td class="ld-sub">${esc(x.basis)}</td></tr>`).join('');
  const cy=d.cycle_comparison.map(x=>`<tr><td class="ld-sub">${esc(x.cycle)}</td><td class="num">${U(x.peak_price)}</td><td class="num">${U(x.trough_price)}</td><td class="num">${U(x.drawdown_pct)}%</td><td>${SRC_(x.source_url)}</td></tr>`).join('');
  const sm=d.state_machine_thresholds.map(x=>`<li><b>${esc(x.name)}</b>：${esc(x.value)} ${B}<div class="ld-sub">${esc(x.detail)}</div></li>`).join('');
  const oh=d.overheat_signals.map(x=>`<li><b>${esc(x.id)} ${esc(x.name)}</b><div class="ld-sub">${L('阈值','Threshold')}：${U(x.threshold)}</div></li>`).join('');
  const bk=d.buckets.map(b=>`<h5>${esc(b.bucket)}</h5><ul class="ld-sub ld-sigs">${b.sub_signals.map(s=>`<li>${esc(s.name)} · ${L('绿','G')}：${U(s.green)} · ${L('红','R')}：${U(s.red)}</li>`).join('')}</ul><div class="ld-sub">${L('合并','Combine')}：${esc(b.combine_rule)}</div>`).join('');
  const rl=d.r_layer.map(r=>`<li><b>${esc(r.rule_id)} ${esc(r.name)}</b><div class="ld-sub">${L('绿','G')}：${U(r.green)}<br>${L('黄','Y')}：${U(r.yellow)}<br>${L('红','R')}：${U(r.red)}</div><div class="ld-sub">${L('为什么','Why')}：${esc(r.why)} · ${L('复核','Review')}：${esc(r.review)}</div><div class="ld-sub">${L('最近读数','Latest')}：${U(r.latest_reading&&r.latest_reading.value)} ${SRC_(r.latest_reading&&r.latest_reading.source_url)}</div></li>`).join('');
  const bt=d.backtest, ds=d.data_sources.map(x=>`<li><a href="${esc(x.url)}" target="_blank" rel="noopener nofollow">${esc(x.name)}</a> <span class="ld-sub">${esc(x.frequency)} · ${esc(x.cost)} · ${esc(x.known_issues)}</span></li>`).join('');
  const ck=e.claude_checks.map(x=>`<tr><td>${esc(x.name)}</td><td class="num">${x.got}</td><td class="num">${x.want}</td><td class="${x.ok?'ok':'no'}">${x.ok?'✓':'✗'}</td></tr>`).join('');
  return `<details class="ld-fold ld-ev"><summary>${L('论证过程','Reasoning')} <span class="ld-sub">${L('估值锚推导 · 状态机阈值 · 桶规则 · 回测方案 · 数据源 · 缺口 · 算术复核','anchors · thresholds · bucket rules · backtest plan · sources · gaps · checks')}</span></summary>
  <div class="ld-sub">${esc(e.source_label)}</div>
  <h4>${L('估值锚怎么来的','How the anchors were derived')}</h4><table>${anc}</table>
  <h4>${L('状态机阈值','State-machine thresholds')}</h4><ul class="ld-sigs">${sm}</ul>
  <h4>${L('三个信号桶','Signal buckets')}</h4>${bk}
  <h4>${L('回测','Backtest')}</h4><div class="ld-sub">${bt.done?'':L('未回测。','Not backtested. ')}${esc(bt.proposed_plan||'')}</div>
  <h4>${L('数据源','Data sources')}</h4><ul class="ld-sigs">${ds}</ul>
  <h4>${L('已知缺口','Known gaps')}</h4><ul class="ld-sub ld-sigs">${d.gaps.map(g=>`<li>${esc(g)}</li>`).join('')}</ul>
  <h4>${L('Claude 算术复核','Arithmetic re-check')} ${bad?`<span class="no">${bad} ${L('项不符','mismatch')}</span>`:`<span class="ok">${L('全部吻合','all match')}</span>`}</h4><table><tr><th>${L('项目','Item')}</th><th>${L('算得','Got')}</th><th>${L('稿件','Doc')}</th><th></th></tr>${ck}</table></details>`}
/* ---------- 二级研究维度（L1 公链 M1–M7）：实时读数优先，稿件静态读数标「沿用」 ---------- */
const OPEN=new Set(); let LAB='ev', EVW='base', TGP=true, TGC2=false, SBP=null;
const ib=(id,lbl)=>`<button type="button" class="ib" data-l2="${id}" aria-expanded="${OPEN.has(id)}" aria-label="${esc(L('展开口径：','Details: ')+lbl)}">ⓘ</button>`;
const l2=(id,h)=>`<div class="l2${OPEN.has(id)?' open':''}" id="l2-${id}">${h}</div>`;
const vt=k=>`<span class="val ${k}">${{v:L('已验证','Verified'),d:L('描述统计','Descriptive'),a:L('假设','Assumption')}[k]}</span>`;
const lnk=(t,u)=>`<a href="${esc(u)}" target="_blank" rel="noopener nofollow">${esc(t)} ↗</a>`;
const oldp=d=>`<span class="pill pill-warn">${L('沿用 ','As of ')}${esc(String(d).slice(5))}</span>`;
const cl=x=>Math.max(0,Math.min(100,x));
const kv=(k,v)=>`<span>${k}<b class="num">${v}</b></span>`;
const sgn=(x,d=2)=>!nz(x)?'—':`<span class="${x<0?'sig-dn':'sig-up'}">${x>0?'+':''}${x.toFixed(d)}%${x<0?' ▼':' ▲'}</span>`;
function gauge(o){
  const t=(o.ticks||[]).map(([p,s])=>`<span class="gkl" style="left:${cl(p)}%">${s}</span><i class="gk" style="left:${cl(p)}%"></i>`).join('');
  const f=(o.fills||[]).map(([c,l,w])=>`<i class="${c}" style="left:${cl(l)}%;width:${cl(w)}%"></i>`).join('');
  const m=o.marker?`<span class="gm ${o.marker[1]||''}" style="left:${cl(o.marker[0])}%"></span>`:'';
  return `<div class="gc${o.wide?' wide':''}"><div class="gc-top"><span class="gc-n">${o.name}${o.pill||''}</span>${ib(o.id,o.name)}</div>
  <div class="gt-w">${t}<div class="gt">${f}</div>${m}</div><p class="gp">${o.plain}</p>${l2(o.id,o.detail)}</div>`}
const fx=(v,d=5)=>nz(v)?v.toFixed(d):'—';

function sbChart(sb){
  const all=sb.series.map(([d,v])=>({d,v})), pts=TGC2?all.filter(p=>p.d>=sb.c2_start):all;
  SBP=pts; if(pts.length<2)return '';
  const NW=root.clientWidth<600, W=NW?420:920,H=NW?260:290,Lp=6,Rp=NW?52:70,Tp=14,Bp=26,pw=W-Lp-Rp,ph=H-Tp-Bp, FS=NW?10:11;
  const mx=Math.max(...pts.map(p=>p.v))*1.08, step=mx>0.003?0.001:mx>0.0015?0.0005:0.0002, top=Math.ceil(mx/step)*step;
  const X=i=>Lp+pw*i/(pts.length-1), Y=v=>Tp+ph*(1-v/top);
  let o=[];
  for(let t=0;t<=top+1e-12;t+=step){const y=Y(t).toFixed(1);o.push(`<line x1="${Lp}" y1="${y}" x2="${W-Rp}" y2="${y}" stroke="${t===0?'var(--chart-axis)':'var(--chart-grid)'}"/><text x="${W-Rp+8}" y="${+y+4}" fill="var(--text-muted)" font-size="${FS}" class="num">${t.toFixed(4)}</text>`)}
  const yrs=[...new Set(pts.map(p=>p.d.slice(0,4)))];
  yrs.forEach(yr=>{const i=pts.findIndex(p=>p.d.slice(0,4)===yr);if(i>0&&i<pts.length-8)o.push(`<text x="${X(i).toFixed(1)}" y="${H-8}" text-anchor="middle" fill="var(--text-muted)" font-size="${FS}">${NW?"'"+yr.slice(2):yr}</text>`)});
  if(TGP){const q=sb.c2_quantiles;[['p10','var(--status-info)'],['p50','var(--chart-2)'],['p75','var(--status-warn)'],['p90','var(--status-alert)']].forEach(([k,c])=>{if(q[k]<top){const y=Y(q[k]).toFixed(1);o.push(`<line x1="${Lp}" y1="${y}" x2="${W-Rp}" y2="${y}" stroke="${c}" stroke-width="1.4" stroke-dasharray="5 4"/>`)}})}
  o.push(`<polyline fill="none" stroke="var(--chart-1)" stroke-width="2" stroke-linejoin="round" points="${pts.map((p,i)=>X(i).toFixed(1)+','+Y(p.v).toFixed(1)).join(' ')}"/>`);
  const l=pts[pts.length-1];o.push(`<circle cx="${X(pts.length-1).toFixed(1)}" cy="${Y(l.v).toFixed(1)}" r="4" fill="var(--chart-1)" stroke="var(--bg-surface)" stroke-width="2"/>`);
  o.push(`<line id="ld-xh" x1="0" x2="0" y1="${Tp}" y2="${H-Bp}" stroke="var(--text-muted)" stroke-dasharray="3 3" visibility="hidden"/><rect id="ld-sbhit" x="${Lp}" y="${Tp}" width="${pw}" height="${ph}" fill="transparent" data-w="${W}" data-lp="${Lp}" data-pw="${pw}"/>`);
  return `<svg id="ld-sb" viewBox="0 0 ${W} ${H}" width="100%" style="display:block;height:auto" role="img" aria-label="${L('SOL/BTC 汇率历史与第二周期分位线','SOL/BTC history with cycle-2 percentiles')}">${o.join('')}</svg>`}
function sbHover(ev){
  const svg=document.getElementById('ld-sb'), r=document.getElementById('ld-sbhit');if(!svg||!r||!SBP)return;
  const b=svg.getBoundingClientRect(), W=+r.dataset.w, lp=+r.dataset.lp, pw=+r.dataset.pw;
  const x=(ev.clientX-b.left)*W/b.width, i=Math.max(0,Math.min(SBP.length-1,Math.round((x-lp)/pw*(SBP.length-1)))), p=SBP[i];
  const xh=document.getElementById('ld-xh'), px=(lp+pw*i/(SBP.length-1)).toFixed(1);
  xh.setAttribute('x1',px);xh.setAttribute('x2',px);xh.setAttribute('visibility','visible');
  const ro=document.getElementById('ld-sbro');if(ro)ro.innerHTML=`<span class="num">${p.d}</span> <b class="num">${p.v.toFixed(6)} BTC</b>`}

function dims(c,sym){
  const e=EVD[sym]; if(!e||!e.live||!e.dims)return '';
  const lv=e.live, D=e.dims, rd=c.readings||{}, P=c.valuation.current_price, sb=lv.solbtc, bt=lv.beta, sp=lv.supply||{}, cy=lv.cycles;
  const lerr=(lv.errors||[]).length?`<span class="pill pill-warn">${L('部分实时源失败','some live sources failed')}</span>`:'';
  // M1/M2
  let m12='';
  if(sb){const q=sb.c2_quantiles, rel=sb.value<q.p50?L('低于','below'):L('高于','above');
    m12=`<section class="fcard"><div class="fc-h"><div><h2 class="fc-t">M1 / M2 · ${L('SOL/BTC 周期位置与下跌弹性','SOL/BTC cycle position & downside beta')} <span class="pill pill-info">Binance ${sb.days.toLocaleString()} ${L('日全历史','days')}</span>${lerr}</h2><p class="fc-d">${L('剥掉 BTC 大盘后看 SOL 自己的位置：汇率在两轮周期里的分位，以及大盘下跌时 SOL 跌多少倍。','SOL’s own position after removing BTC beta.')}</p></div>
     <div class="ld-tgs"><label class="uc-tg${TGP?' is-on':''}"><input type="checkbox" id="ld-tgp" hidden ${TGP?'checked':''}>${L('分位线','Percentiles')} <span class="st">${TGP?L('开','On'):L('关','Off')}</span></label>
     <label class="uc-tg${TGC2?' is-on':''}"><input type="checkbox" id="ld-tgc2" hidden ${TGC2?'checked':''}>${L('只看第二周期','Cycle 2 only')} <span class="st">${TGC2?L('开','On'):L('关','Off')}</span></label></div></div>
     <div class="ch-h"><b style="font-size:13.5px">${L('SOL/BTC 收盘（周采样）','SOL/BTC close (weekly sample)')}</b><span class="ch-ro" id="ld-sbro"><span class="num">${sb.asof}</span> <b class="num">${sb.value.toFixed(6)} BTC</b> · ${L('全历史','all-history')} ${sb.pct_all}% · ${L('第二周期','cycle 2')} ${sb.pct_c2}% ${L('分位','pctl')}</span></div>
     <div class="lg"><span><i style="border-color:var(--chart-1)"></i>SOL/BTC</span>${TGP?`<span><i class="ds" style="border-color:var(--status-info)"></i>P10 ${q.p10}</span><span><i class="ds" style="border-color:var(--chart-2)"></i>P50 ${q.p50}</span><span><i class="ds" style="border-color:var(--status-warn)"></i>P75 ${q.p75}</span><span><i class="ds" style="border-color:var(--status-alert)"></i>P90 ${q.p90}</span>`:''}</div>
     <div class="ch-box">${sbChart(sb)}</div>
     <p class="gp" style="margin:6px 0 12px">${L(`汇率处在第二周期（${sb.c2_start.slice(0,4)} 年起）<b>${sb.pct_c2}%</b> 分位，${rel}中枢 P50 ${q.p50}。`,`Ratio sits at the ${sb.pct_c2}th percentile of cycle 2, ${rel} the P50 of ${q.p50}.`)}</p>
     <div class="g2">${bt&&bt.down.beta?gauge({id:'beta-dn',name:L('BTC 下跌周的 SOL 倍数','SOL multiple in BTC down weeks'),pill:bt.down.beta>=1.5?`<span class="pill pill-warn">${L('高弹性','high')}</span>`:`<span class="pill pill-info">${L('常态','normal')}</span>`,
        ticks:[[40,L('1.0 等幅','1.0×')],[80,L('2.0 高倍','2.0×')]],fills:[[bt.down.beta>=1.5?'fw':'fi',0,bt.down.beta/2.5*100]],marker:[bt.down.beta/2.5*100,bt.down.beta>=1.5?'w':''],
        plain:L(`大盘周跌超 ${bt.threshold_pct}% 时，SOL 平均跌幅是大盘的 <b>${bt.down.beta} 倍</b>，逆风期要给插针留余量。`,`When BTC drops >${bt.threshold_pct}% in a week, SOL falls ${bt.down.beta}× as much.`),
        detail:`<div class="kv">${kv(L('倍数','Multiple'),bt.down.beta)}${kv(L('样本','Sample'),bt.down.n+L(' 周（共 ',' wks of ')+bt.weeks+L(' 周）',''))}${vt('d')}</div>${L('口径','Method')}：${L('BTC 周收益 <','BTC weekly return <')} −${bt.threshold_pct}% ${L('的周，BTC 均跌','weeks: BTC avg')} ${sgn(bt.down.btc)}，SOL ${L('均跌','avg')} ${sgn(bt.down.sol)}。${bt.from} ~ ${bt.to}。<br>${L('稿件写 1.68，但按稿件自己的均值 −12.37 ÷ −8.42 算是 1.47；这里用实算值。','The draft says 1.68 but its own averages give 1.47; live value shown.')}<div class="src">${L('来源','Source')}：${lnk('Binance 周 K','https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints')} · ${L('每日更新','daily')}</div>`}):''}
       ${bt&&bt.up.beta?gauge({id:'beta-up',name:L('BTC 上涨周的 SOL 倍数','SOL multiple in BTC up weeks'),pill:`<span class="pill pill-info">${L('常态','normal')}</span>`,
        ticks:[[40,L('1.0 等幅','1.0×')],[80,L('2.0 高倍','2.0×')]],fills:[['fi',0,bt.up.beta/2.5*100]],marker:[bt.up.beta/2.5*100,''],
        plain:L(`大盘周涨超 ${bt.threshold_pct}% 时，SOL 平均涨幅是大盘的 <b>${bt.up.beta} 倍</b>。`,`When BTC rises >${bt.threshold_pct}% in a week, SOL rises ${bt.up.beta}×.`),
        detail:`<div class="kv">${kv(L('倍数','Multiple'),bt.up.beta)}${kv(L('样本','Sample'),bt.up.n+L(' 周',' wks'))}${vt('d')}</div>BTC ${L('均涨','avg')} ${sgn(bt.up.btc)}，SOL ${L('均涨','avg')} ${sgn(bt.up.sol)}。${L('下跌倍数 vs 上涨倍数','Down vs up multiple')}：${bt.down.beta} / ${bt.up.beta}。<div class="src">${L('来源','Source')}：Binance ${L('周 K','weekly klines')}</div>`}):''}</div></section>`}
  // M3/M4
  const cu=D.cu, pc=D.path_c_supply_2029;
  const supG=nz(sp.circulating)?gauge({id:'supply',name:L('流通量 vs 2029 路径 C 上限','Circulating vs 2029 path-C cap'),pill:`<span class="pill pill-info">${L('实时','live')}</span>`,
    ticks:[[sp.total/pc*100,L('总量','total')]],fills:[['fi',0,sp.circulating/pc*100]],marker:[sp.circulating/pc*100,''],
    plain:L(`流通 <b>${sp.circulating}M</b>，距 2029 年保守供给上限 ${pc}M 还差 ${((pc/sp.circulating-1)*100).toFixed(1)}%；年通胀 ${sp.inflation_pct}%，按既定曲线递减。`,`Circulating ${sp.circulating}M; ${((pc/sp.circulating-1)*100).toFixed(1)}% to the 2029 cap of ${pc}M; inflation ${sp.inflation_pct}%.`),
    detail:`<div class="kv">${kv(L('流通 / 总量','Circ / total'),sp.circulating+'M / '+sp.total+'M')}${kv(L('年通胀','Inflation'),sp.inflation_pct+'%')}${kv('epoch',sp.epoch)}${vt('d')}</div>${L('路径 C：通胀每年衰减 15% 推到 2029-04 的保守分母；SIMD-0550/0607 减发提案未激活，不计入。','Path C: inflation decays 15%/yr to 2029-04; SIMD-0550/0607 not active, excluded.')}<div class="src">${L('来源','Source')}：${lnk('Solana RPC getSupply / getInflationRate','https://solana.com/docs/rpc')} · ${L('路径 C 来自 V2.2 报告','path C from V2.2')}</div>`}):'';
  const cuG=gauge({id:'cu',name:L('区块空间利用率（CU）','Block-space utilisation (CU)'),pill:oldp(D.asof),ticks:[[50,L('一半','Half')],[80,L('八成','80%')]],fills:[['fi',0,cu.util_pct]],marker:[cu.util_pct,''],
    plain:L(`区块空间用了 <b>${cu.util_pct}%</b>，不到一半，拥堵定价还没启动。`,`Blocks are ${cu.util_pct}% full; congestion pricing has not kicked in.`),
    detail:`<div class="kv">${kv(L('块均','Avg'),cu.cu_avg_m+'M / '+cu.cu_cap_m+'M CU')}${kv(L('30 日 REV','30d REV'),'$'+cu.rev_30d_musd+'M')}${kv(L('年化','Annual'),'$'+cu.rev_annual_musd+'M')}${vt('v')}</div>${L('观测窗','Window')} ${esc(cu.window)}：${L('网络费','fees')} $${cu.fee_musd}M + Jito ${L('小费','tips')} $${cu.jito_musd}M；${L('单位收入','per 1M CU')} $${cu.usd_per_m_cu} / ${cu.sol_per_m_cu} SOL。${L('本站暂无 CU 自动源，沿用稿件截点。','No CU feed yet; draft snapshot.')}<div class="src">${cu.sources.map(([t,u])=>lnk(t,u)).join(' · ')}</div>`});
  const rb=D.rev_bridge;
  const m34=`<section class="fcard"><div class="fc-h"><div><h2 class="fc-t">M3 / M4 · ${L('区块空间收入与供给','Block-space revenue & supply')}</h2><p class="fc-d">${L('先看物理产能和稀释，再谈价格，避免「币价涨→美元收入涨」的循环论证。','Capacity and dilution before price.')}</p></div></div>
   <div class="g2">${cuG}${supG}</div>
   <details class="ld-fold" style="margin-top:12px"><summary>${L('收入桥接表','Revenue bridge')} <span class="ld-sub">${L('理论产能','capacity')} ${rb.theoretical_cu_per_year} CU/${L('年','yr')}</span> ${oldp(D.asof)} ${vt('a')}</summary><div class="scroll"><table class="ld-dt"><thead><tr><th>${L('情景','Scenario')}</th><th class="num">${L('利用率','Util.')}</th><th class="num">${L('SOL/百万 CU','SOL/1M CU')}</th><th class="num">${L('年化 REV','Annual REV')}</th><th class="num">${L('币价','Price')}</th><th class="num">${L('美元 REV','USD REV')}</th></tr></thead><tbody>${rb.rows.map(r=>`<tr><td>${esc(r.name)}</td><td class="num">${r.u}%</td><td class="num">${esc(r.intensity)}</td><td class="num">${r.rev_msol}M SOL</td><td class="num">$${r.price}</td><td class="num">$${r.rev_busd}B</td></tr>`).join('')}</tbody></table></div></details></section>`;
  // M5
  const m5=`<section class="fcard"><div class="fc-h"><div><h2 class="fc-t">M5 · ${L('机构承接：ETF 与上市国库公司','Institutional holders: ETFs & treasuries')}</h2><p class="fc-d">${L('存量持仓不等于新增买盘；高频资金流看上面的资金流桶。','Holdings ≠ new buying; see the flow bucket above for daily flows.')}</p></div></div>
   <ul class="ld-kv"><li>${L('美股现货 SOL ETF 持仓','US spot SOL ETF holdings')}<b class="num">~${D.etf_holdings_msol}M SOL（${L('质押','staked')} ${D.etf_staked_pct}%） ${oldp(D.asof)}</b></li><li>${L('ETF 近 5 个交易日净流','ETF 5-day net flow')}<b class="num">${nz(rd.etf5_musd)?`<span class="${rd.etf5_musd<0?'sig-dn':'sig-up'}">${rd.etf5_musd>0?'+':''}${rd.etf5_musd}M$</span>`:L('待接入','pending')}</b></li><li>${L('4 家上市国库公司合计','4 listed treasuries')}<b class="num">~${D.dat_total_msol}M SOL ${oldp(D.asof)}</b></li></ul>
   <details class="ld-fold" style="margin-top:12px"><summary>${L('4 家国库公司 SEC 债务 / 股本台账','Treasury companies: SEC debt & equity')}</summary><div class="scroll"><table class="ld-dt"><thead><tr><th>${L('公司','Company')}</th><th>CIK</th><th>${L('盯什么','Watch')}</th><th>${L('原文','Filing')}</th></tr></thead><tbody>${D.dat.map(x=>`<tr><td><b>${esc(x.ticker)}</b> <span class="ld-sub">${esc(x.name)}</span></td><td class="num">${esc(x.cik)}</td><td>${esc(x.focus)}</td><td>${lnk('SEC',x.url)}</td></tr>`).join('')}</tbody></table></div><div class="ld-sub">${L('稿件提供，CIK 与条款未逐条核对原文；mNAV 无自动源，需手录。','From the draft; CIKs and terms not re-checked; mNAV needs manual entry.')}</div></details></section>`;
  // M6/M7 R 墙
  const R=Object.fromEntries(c.r_layer_thesis.map(r=>[r.rule_id,r])), ag=rd.agave_pct, X=D.r_extra||{};
  const RP={GREEN:['pill-info',L('常态','OK')],YELLOW:['pill-warn',L('临近','Near')],RED:['pill-alert',L('越界','Breached')],NA:['pill-neutral',L('不适用','N/A')]};
  const rp=s=>{const k=RP[s]||RP.NA;return `<span class="pill ${k[0]}">${k[1]}</span>`};
  const r4=nz(ag)?gauge({id:'r4',wide:true,name:'R4 · '+L('客户端多样性（单一代码库占质押）','Client diversity (single-codebase stake share)'),pill:`<span class="pill pill-alert">${ag>=60?L('已越界 · 仓位上限 ×0.75','Breached · cap ×0.75'):L('常态','OK')}</span>`,
    ticks:[[60,L('60% 慢速终局线','60% slow-finality')],[80,L('80% 快速终局线','80% fast-finality')]],fills:[['fi',0,Math.min(ag,60)],['fa',60,Math.max(0,ag-60)]],marker:[ag,ag>=60?'a':''],
    plain:L(`Agave 系占质押 <b>${ag}%</b>，单一代码库超过八成，一个共识 bug 就可能停链；按已知结构红灯把仓位上限打 0.75 折。`,`Agave-family holds ${ag}% of stake; one consensus bug could halt the chain; cap ×0.75.`),
    detail:`<div class="kv">${kv('Agave',ag+'%')}${kv('Firedancer',(100-ag).toFixed(2)+'%')}${kv(L('停机','Uptime'),esc(X.R4?X.R4.uptime:'—'))}${vt('d')}</div>${esc(R.R4?R.R4.reading:'')}<br>${esc(X.R4?X.R4.rule:'')}<br>${L('稿件 81.28% 用 validators.app 软件标签（11-20）；本站按节点版本号推断（1–19 = Agave 系，0.x 和 ≥20 = Firedancer 系），口径不同，数值会有出入。','The draft’s 81.28% uses validators.app labels; we infer from version numbers, so values differ.')}<div class="src">${L('来源','Source')}：${lnk('Solana RPC getVoteAccounts + getClusterNodes','https://solana.com/docs/rpc')} · ${L('每小时','hourly')}</div>`}):'';
  const rm=['R1','R2','R3','R5'].filter(k=>R[k]).map(k=>{const r=R[k],x=X[k]&&k==='R1'?X[k]:null;return `<div class="gc"><div class="gc-top"><span class="gc-n">${k} · ${esc(r.name)} ${rp(r.status)}</span>${x?ib('r-'+k,r.name):''}</div><p class="gp">${esc(r.reading||'')}</p>${x?l2('r-'+k,`${esc(x.rule)}<br>${L('稿件读数','Draft reading')}：${esc(x.reading||'')} ${oldp(D.asof)}`):''}</div>`}).join('');
  const qv=[['R2',L('通胀供给与长期筹码','Inflation & long-term supply')],['R3',L('生态竞争与 DEX 份额','Ecosystem & DEX share')],['R5',L('机构叙事与 RWA','Institutions & RWA')]].map(([k,n])=>`<li><b>${L('稿件 ','Draft ')}${k} ${n}</b>：${esc((X[k]||{}).rule||'')}${(X[k]||{}).reading?` · ${esc(X[k].reading)}`:''}</li>`).join('');
  const m67=`<section class="fcard"><div class="fc-h"><div><h2 class="fc-t">M6 / M7 · ${L('论点防线（R1–R5）','Thesis guard (R1–R5)')}</h2><p class="fc-d">${L('上面论点灯的展开：慢变量，越界才折仓位上限。','The thesis lights expanded; slow variables.')}</p></div></div>
   <div class="g2">${r4}</div><div class="r-mini" style="margin-top:12px">${rm}</div>
   <details class="ld-fold" style="margin-top:12px"><summary>${L('季度复核项（稿件编号，未接入判灯）','Quarterly review items (draft numbering, not wired)')} ${oldp(D.asof)}</summary><ul class="ld-sub ld-sigs">${qv}</ul><div class="ld-sub">${L('稿件的 R2 / R3 / R5 和本站在用的 R2（出块）/ R3（解锁）/ R5（估值锚时效）编号不同，内容也不同；本站判灯只用上面这组。','Draft R2/R3/R5 differ from the wired R2/R3/R5; only the wired set drives the lights.')}</div></details></section>`;
  // 实验室
  const sc=(e.doc&&e.doc.ev_scenarios)||[], sw=D.ev_stress_weights||[], w=(x,i)=>EVW==='stress'&&nz(sw[i])?sw[i]:x.probability;
  const evT=sc.reduce((s,x,i)=>s+x.price*w(x,i),0);
  const labEV=`<div class="seg"><button type="button" data-evw="base" class="${EVW==='base'?'on':''}">${L('默认权重','Default')} 15/35/35/15</button><button type="button" data-evw="stress" class="${EVW==='stress'?'on':''}">${L('保守压力','Stress')} 25/35/25/15</button></div>
   <div class="scroll"><table class="ld-dt"><thead><tr><th>${L('2029-04 情景','2029-04 scenario')}</th><th class="num">${L('代表价','Price')}</th><th class="num">${L('较现价','vs now')}</th><th class="num">${L('概率','Prob.')}</th><th class="num">${L('加权贡献','Weighted')}</th></tr></thead><tbody>${sc.map((x,i)=>`<tr><td>${esc(x.name)}</td><td class="num">$${x.price}</td><td class="num">${sgn((x.price/P-1)*100,0)}</td><td class="num">${Math.round(w(x,i)*100)}%</td><td class="num">$${(x.price*w(x,i)).toFixed(2)}</td></tr>`).join('')}<tr class="hit"><td>${L('概率加权 EV','Probability-weighted EV')}</td><td class="num">$${evT.toFixed(2)}</td><td class="num">${sgn((evT/P-1)*100,0)}</td><td></td><td class="num">EV/P ${(evT/P).toFixed(2)}×</td></tr></tbody></table></div><div class="ld-sub">${vt('a')} ${L('概率是人工先验，未回测；保守权重来自稿件。','Probabilities are judgement, untested.')}</div>`;
  const cr=(k,n,x)=>x?`<tr><td>${n}</td><td class="num">${x.peak_date} · $${x.peak.toLocaleString()}</td><td class="num">${x.trough_date} · $${x.trough.toLocaleString()}${x.ongoing?` <span class="pill pill-neutral">${L('进行中','ongoing')}</span>`:''}</td><td class="num">${sgn(x.drawdown_pct)}</td><td class="num">${x.rally_from_c1_trough_x?x.rally_from_c1_trough_x+'×':'—'}</td></tr>`:'';
  const labCY=cy?`<div class="scroll"><table class="ld-dt"><thead><tr><th>${L('周期','Cycle')}</th><th class="num">${L('峰值','Peak')}</th><th class="num">${L('谷底','Trough')}</th><th class="num">${L('最大回撤','Max DD')}</th><th class="num">${L('上轮底→本轮顶','Prior trough→peak')}</th></tr></thead><tbody>${cr('s1','SOL '+L('第一周期','cycle 1'),cy.SOL.c1)}${cr('b1','BTC '+L('第一周期','cycle 1'),cy.BTC.c1)}${cr('s2','SOL '+L('第二周期','cycle 2'),cy.SOL.c2)}${cr('b2','BTC '+L('第二周期','cycle 2'),cy.BTC.c2)}</tbody></table></div><div class="ld-sub">Binance ${L('日 K 盘中极值，每日更新','daily high/low, updated daily')}（${esc(lv.day)}）。${L('第二周期谷底是至今最低，还在走。SOL 本轮回撤已超过 BTC 第一周期全程。','Cycle-2 troughs are lows so far.')}</div>`:`<div class="ld-sub">${L('待接入','pending')}</div>`;
  const os=(e.doc&&e.doc.overheat_signals)||[], self=D.overheat_self||[], on=D.overheat_note||[];
  const labOH=`<div class="scroll"><table class="ld-dt"><thead><tr><th></th><th>${L('稿件原版（顶部资金背离）','Draft (top divergence)')}</th><th>${L('现行初值（技术超买，在用）','Current (overbought, wired)')}</th><th>${L('冲突','Conflict')}</th></tr></thead><tbody>${os.map((x,i)=>`<tr><td><b>${esc(x.id)}</b></td><td>${esc(x.name.replace(/（V2\.2 原版第 5\.2 节）/,''))}</td><td>${esc(self[i]||'')}</td><td class="ld-sub">${esc(on[i]||'')}</td></tr>`).join('')}</tbody></table></div><div class="ld-sub">${L('两套口径测的东西不同，O4 / O6 方向相反；要你拍板用哪套。现在判灯用的是右边「在用」那列。','The two sets measure different things; pick one. The lights use the wired column.')}</div>`;
  const lab=`<section class="fcard"><div class="fc-h"><div><h2 class="fc-t">${L('估值与口径对照','Valuation & definitions lab')}</h2></div></div>
   <div class="labt" role="tablist">${[['ev',L('EV 情景加权','EV scenarios')],['cy',L('SOL vs BTC 周期','SOL vs BTC cycles')],['oh',L('过热 6 项双口径','Overheat: two definitions')]].map(([k,t])=>`<button type="button" role="tab" data-lab="${k}" class="${LAB===k?'on':''}" aria-selected="${LAB===k}">${t}</button>`).join('')}</div>
   ${LAB==='ev'?labEV:LAB==='cy'?labCY:labOH}</section>`;
  return `<div class="ld-layer"><b>${L('L1 公链研究维度 · M1–M7','L1 research dimensions · M1–M7')}</b><span>${L('实时读数每日 / 每小时更新；「沿用」= 稿件截点，暂无自动源','Live where possible; “as of” = draft snapshot')}</span></div>${m12}${m34}${m5}${m67}${lab}<div class="ld-layer"><b>${L('台账与审计','Ledger & audit')}</b></div>`}

function detail(sym){
  const c=CO[sym]; if(!c)return `<div class="ld-empty">${L('加载中…','Loading…')}</div>`;
  const e=eff(c), d=c.decision_switch, v=c.valuation, cp=v.computed, pg=d.position_guidance, m=c.macro_ref, st=ST[e.state];
  const mult=m.budget_multiplier, stale=e.stale;
  const one=(stale?L('【快照已超 2 小时未刷新，以下为上次结论】','[Snapshot older than 2h — last conclusion] '):'')+d.one_liner;
  const cap=nz(pg.effective_cap_pct)?`${L('仓位上限','Position cap')} <b class="num">${pg.effective_cap_pct}%</b> <span class="ld-sub">= ${pg.base_cap_pct}% × ${L('结构红灯折减','structural-red discount')} ${pg.r_discount} × ${L('宏观','macro')} ${mult}x</span>`:`<span class="ld-sub">${L('宏观读数不可用，暂不折算','Macro unavailable; no weight cap computed')}</span>`;
  const chips=SUM.items.map(i=>`<a class="ld-pill${i.symbol===sym?' on':''}" href="#leaders/${esc(i.symbol)}">${esc(i.symbol)}</a>`).join('')+`<a class="ld-pill" href="${EN?'/en':''}/core/near/">NEAR</a>`+`<a class="ld-pill" href="${EN?'/en':''}/core/hype/">HYPE</a>`;
  const rcls=x=>(BK[x]||BK.NA);
  const rl=c.r_layer_thesis.map(r=>`<span class="rl ${rcls(r.status)[1]}" tabindex="0" title="${esc(r.rule_id+' '+r.name+'：'+(r.reading||''))}"><i>${rcls(r.status)[0]}</i>${esc(r.rule_id)}</span>`).join('');
  const dr=`<details class="ld-fold"><summary>${L('证据抽屉','Evidence drawer')} <span class="ld-sub">${L('指标明细 · 估值锚复核 · 数据源','indicators · anchor review · sources')}</span></summary>
   <h4>${L('趋势与过热读数','Trend & overheat readings')}</h4><ul class="ld-kv"><li>${L('收盘 / 50 日均线','Close vs 50DMA')}<b class="num">${fpx(v.close_price)} / ${fpx(c.trend_gate.ma50)}</b></li><li>${L('SOL/BTC 高于 30 日均线','Ratio above 30DMA')}<b>${c.trend_gate.ratio_above_ma30===null?L('待接入','pending'):c.trend_gate.ratio_above_ma30?L('是','yes'):L('否','no')}</b></li><li>${L('SOL/BTC 7 日','Ratio 7d')}<b class="num">${fpc(c.trend_gate.ratio_7d_pct)}</b></li><li>RSI14<b class="num">${c.trend_gate.rsi14??'—'}</b></li><li>${L('过热信号','Overheat signals')}<b class="num">${c.overheat.hit} / ${c.overheat.known} ${L('（可判 / 共 ','(known / ')}${c.overheat.total}${L('）',')')}</b></li></ul>
   <ul class="ld-sub ld-sigs">${c.overheat.signals.map(s=>`<li>${s.state===null?'○':s.state?'●':'·'} ${esc(s.name)}${s.state===null?` <i>${L('待接入','pending')}</i>`:''}</li>`).join('')}</ul>
   ${c.evidence_drawer.show_rule_vs_executed?`<h4>${L('承诺 vs 已执行','Rule vs executed')}</h4>`:''}
   <h4>${L('估值锚复核日志','Anchor review log')}</h4><ul class="ld-kv"><li>${L('上次复核','Last review')}<b>${esc((v.last_reviewed_utc||'').slice(0,10))}</b></li><li>${L('模式','Mode')}<b>${esc(v.anchor_mode)}</b></li><li>${L('压力底 / 深压力底 / 弱牛 / 情景牛 / EV（均为情景锚或压力标尺，非挂单价）','stress / deep stress / weak bull / base bull / EV (anchors, not order prices)')}<b class="num">${v.anchors.bear_floor} / ${v.anchors.stress_floor} / ${v.anchors.weak_bull} / ${v.anchors.base_bull} / ${v.anchors.ev_target}</b></li>${v.post_hoc_revised?`<li><b class="ld-flag">${L('事后修订','Revised after the fact')}</b></li>`:''}</ul>
   <h4>${L('论点灯读数','Thesis readings')}</h4><ul class="ld-sub ld-sigs">${c.r_layer_thesis.map(r=>`<li>${esc(r.rule_id)} ${esc(r.name)} · ${esc(r.reading||'')}${r.is_known_structural?` <i>${L('已知结构红灯','known structural')}</i>`:''}</li>`).join('')}</ul>
   <h4>${L('数据源','Sources')}</h4><div class="ld-sub">Binance ${L('现货 / 永续','spot / perp')} · DefiLlama ${L('稳定币','stablecoins')} · ${L('模型','model')} ${esc(c.evidence_drawer.model_version)} · ${L('过期 / 缺失','stale / missing')}：${esc((c.evidence_drawer.stale_fields||[]).join(', ')||L('无','none'))}</div></details>`;
  return `<div class="ld-back"><a href="#leaders">← ${L('核心标的','Core assets')}</a><span class="ld-chips">${chips}</span></div>
  ${macroBar(m)}
  ${remind(c.reminders)}
  <section class="ld-hero ${st[2]}"><div class="ld-hl"><span class="ic">${st[0]}</span><div><div class="ld-h1">${esc(st[1])}</div><div class="ld-one">${esc(one)}</div></div></div>
   <div class="ld-cap">${cap}</div>${zchips(c.unified)}<div class="ld-rl"><span class="ld-sub">${L('论点灯','Thesis')}</span>${rl}</div></section>
  <section class="ld-card"><div class="ld-kpis"><div><div class="ld-sub">${L('修正后盈亏比','Adj. R:R')}</div><div class="ld-big num">${esc(cp.rr_display||(cp.floor_status==='TARGET_REACHED'?L('目标已达','target hit'):L('不计算','n/a')))}</div><div class="ld-sub">${esc({FLOOR_BREACHED:L('已破压力底，暂停按压力底计算','Below the stress floor'),STRESS_BREACHED:L('已破深压力底，赔率不再计算','Below the deep stress floor'),TARGET_REACHED:L('已到弱牛情景价，赔率不再计算','Past the weak-bull scenario price; odds paused')}[cp.floor_status]||'')}</div></div>
   <div><div class="ld-sub">${L('距下一触发价','To next level')}</div><div class="ld-big num">${fpc(cp.pct_to_next_trigger)}</div><div class="ld-sub">${esc(cp.next_trigger_label||'')}</div></div>
   <div><div class="ld-sub">EV / P</div><div class="ld-big num">${nz(cp.ev_multiple)?cp.ev_multiple.toFixed(2)+'×':'—'}</div><div class="ld-sub">${L('情景加权 EV ','Weighted EV ')}$${v.anchors.ev_target}</div></div>
   <div><div class="ld-sub">${L('实时现价','Price')}</div><div class="ld-big num">${fpx(v.current_price)}</div><div class="ld-sub">${tfmt(v.price_observed_at_utc)}</div></div></div>
   <div class="ld-rulerwrap">${ruler(c,sym)}</div>
  </section>
  <section class="ld-two"><div class="ld-card"><h3>${L('高频信号 · 3 个独立桶','Signals · 3 independent buckets')}</h3><ul class="ld-bk">${c.s_layer_buckets.map(bucketHTML).join('')}</ul><div class="ld-sub">${L('相对 BTC 强弱作为右侧趋势门槛，不计入桶票数。','Relative strength vs BTC is a right-side gate, not a bucket vote.')}</div></div>
   <div class="ld-card"><h3>${L('突发事件','Events')}</h3>${eventCard(c.ai_event_card)}</div></section>
  ${dims(c,sym)}${dr}${evid(sym)}
  <p class="ld-foot">${L('快照 ','Snapshot ')}${tfmt(c.generated_at_utc)} · ${L('有效至 ','valid until ')}${tfmt(c.valid_until_utc)} · ${esc(d.state_basis||'')}</p>`}

function render(){
  const h=(location.hash||'').slice(1), m=h.match(/^leaders\/([A-Za-z0-9]+)/);
  if(!SUM){root.innerHTML=`<div class="ld-empty">${L('加载中…','Loading…')}</div>`;return}
  if(m){const it=SUM.items.find(i=>i.symbol.toUpperCase()===m[1].toUpperCase());
    if(!it){root.innerHTML=`<div class="ld-empty">${L('没有这个标的','Unknown asset')}</div>`;return}
    if(EVD[it.symbol]===undefined&&it.asset_id)fetch(CDIR.replace('coins/','evidence/')+it.asset_id+'.json?v='+SUM.snapshot_id).then(r=>r.ok?r.json():null).catch(()=>null).then(j=>{EVD[it.symbol]=j;if(location.hash.toLowerCase().includes('leaders/'+it.symbol.toLowerCase()))render()});
    if(!CO[it.symbol]){root.innerHTML=detail(it.symbol);fetch(CDIR+it.asset_id+'.json?v='+SUM.snapshot_id).then(r=>r.json()).then(j=>{CO[it.symbol]=j;if(location.hash.toLowerCase().includes('leaders/'+it.symbol.toLowerCase()))render()}).catch(()=>{root.innerHTML=`<div class="ld-empty">${L('详情加载失败，稍后刷新','Detail failed to load')}</div>`});return}
    root.innerHTML=detail(it.symbol);return}
  root.innerHTML=list()}
root.addEventListener('click',e=>{const d=e.target.closest&&e.target.closest('.ld-sc');if(d){e.preventDefault();e.stopImmediatePropagation();if(e.target.closest('summary'))d.open=!d.open}},true);
root.addEventListener('click',e=>{
  const p=e.target.closest('[data-sec]');if(p){SEC=p.dataset.sec;render();return}
  const r=e.target.closest('[data-go]');if(r&&root.contains(r)){location.hash='#leaders/'+r.dataset.go}});
root.addEventListener('keydown',e=>{if(e.key==='Enter'){const r=e.target.closest&&e.target.closest('.ld-ci');if(r)location.hash='#leaders/'+r.dataset.go}});
root.addEventListener('change',e=>{if(e.target.id==='ld-win'){WIN=e.target.checked;render()}if(e.target.id==='ld-tgp'){TGP=e.target.checked;render()}if(e.target.id==='ld-tgc2'){TGC2=e.target.checked;render()}});
root.addEventListener('click',e=>{
  const b=e.target.closest('[data-l2]');if(b){const id=b.dataset.l2,el=document.getElementById('l2-'+id);if(OPEN.has(id))OPEN.delete(id);else OPEN.add(id);b.setAttribute('aria-expanded',OPEN.has(id));if(el)el.classList.toggle('open',OPEN.has(id));return}
  const t=e.target.closest('[data-lab]');if(t){LAB=t.dataset.lab;render();return}
  const w=e.target.closest('[data-evw]');if(w){EVW=w.dataset.evw;render();return}
  if(e.target.closest('#ld-sb'))sbHover(e)});
root.addEventListener('mousemove',e=>{if(e.target.closest&&e.target.closest('#ld-sb'))sbHover(e)});

/* 页面级两个 Tab：核心标的（默认）/ 海选排行榜（懒加载，切过去才拉 100 个币的大表） */
const tabs=document.getElementById('ld-tabs'), board=document.getElementById('core');
function pane(){
  const h=(location.hash||'').slice(1), onL=!h||h.startsWith('leaders');
  root.hidden=!onL; if(board)board.hidden=onL;
  const l1=document.getElementById('ld-lede-leaders'),l2=document.getElementById('ld-lede-board');if(l1)l1.hidden=!onL||h.startsWith('leaders/');if(l2)l2.hidden=onL;
  tabs&&tabs.querySelectorAll('a').forEach(a=>a.classList.toggle('on',(a.dataset.t==='leaders')===onL));
  if(!onL&&board)window.dispatchEvent(new Event('core:start'));
  if(onL)render()}
tabs&&tabs.addEventListener('click',e=>{const a=e.target.closest('a[data-t]');if(!a)return;e.preventDefault();location.hash=a.dataset.t==='leaders'?'#leaders':'#home'});
window.addEventListener('hashchange',pane);
fetch(SRC+'?v='+(root.dataset.v||'')).then(r=>r.json()).then(j=>{SUM=j;pane()}).catch(()=>{root.innerHTML=`<div class="ld-empty">${L('核心标的数据加载失败，稍后刷新。','Failed to load core assets; refresh later.')}</div>`});
pane();
})();
