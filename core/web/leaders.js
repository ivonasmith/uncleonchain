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
const eff=o=>expired(o)?{state:'INSUFFICIENT_DATA',stale:true}:{state:o.decision_state||(o.decision_switch&&o.decision_switch.state),stale:false};
const pill=(s,stale)=>{const x=ST[s]||ST.WAIT;return `<span class="ld-st ${x[2]}"><i>${x[0]}</i><b>${esc(x[1])}</b></span>`+(stale?`<span class="ld-sub">${L('快照已过有效期','Snapshot expired')}</span>`:'')};
const dots=(it)=>{const n=it.dynamic_reds,k=it.known_structural_reds;return `<span class="ld-reds" title="${L('已知结构红灯 '+k+'（只折减参考上限，不占一票否决）；新变红动态红灯 '+n,'Known structural reds '+k+'; new dynamic reds '+n)}">${k?`<span class="rd s">${k}</span>`:''}${n?`<span class="rd d">${n}</span>`:''}${!k&&!n?'<span class="ld-sub">0</span>':''}</span>`};

function macroBar(m){
  if(!m)return '';
  const ok=m.btc_regime&&nz(m.budget_multiplier);
  return `<div class="ld-macro"><span class="ld-sub">${L('上游 BTC 宏观','Upstream BTC macro')}</span> <b>${esc(m.label||'—')}</b>${ok?` <span class="ld-sub">${L('预算系数','budget factor')}</span> <b class="num">${m.budget_multiplier}x</b>`:''}${m.observed_at_utc?` <span class="ld-sub">· ${tfmt(m.observed_at_utc)}</span>`:''}<a class="ld-sub" href="${EN?'/en':''}/macro/">${L('宏观仪表盘 →','Macro →')}</a></div>`}

function list(){
  const items=SUM.items, secs=['all',...new Set(items.map(i=>i.sector_label))];
  const all=[L('全部','All'),L('L1 公链','L1'),L('平台币','Exchange tokens'),L('生息稳定币','Yield stables'),L('DeFi 现金流','DeFi cash-flow')];
  const names=['all','L1 公链','平台币','生息稳定币','DeFi 现金流'];
  let rows=items.filter(i=>SEC==='all'||i.sector_label===SEC);
  const inWin=i=>{const e=eff(i);return !e.stale&&i.in_window&&i.evaluation_status==='VALID'};
  if(WIN)rows=rows.filter(inWin);
  const pills=names.map((n,k)=>`<button type="button" class="ld-pill${SEC===n?' on':''}" data-sec="${esc(n)}">${all[k]}${n!=='all'?` <span class="ld-sub">${items.filter(i=>i.sector_label===n).length}</span>`:''}</button>`).join('');
  return `${macroBar(SUM.macro_ref)}
  <div class="ld-bar"><div class="ld-pills">${pills}</div><label class="ld-tg"><input type="checkbox" id="ld-win"${WIN?' checked':''}><span class="sw"></span>${L('仅看触发窗口','Trigger window only')}</label></div>
  <div class="scroll"><table class="ld-tbl"><thead><tr><th>${L('币种与赛道','Asset')}</th><th>${L('当前状态灯','State')}</th><th>${L('实时现价','Price')}</th><th>${L('距下一动作价','To next level')}</th><th>${L('修正盈亏比 / 下一参考动作','Adj. R:R / next level')}</th><th>${L('论点红灯数','Thesis reds')}</th></tr></thead><tbody>
  ${rows.map(i=>{const e=eff(i);return `<tr data-go="${esc(i.symbol)}"><td><b>${esc(i.symbol)}</b> <span class="ld-sub">${esc(i.sector_label)}</span>${i.reminders?` <span class="ld-flagn" title="${L('有待办提醒','Reminders pending')}">⚑ ${i.reminders}</span>`:''}</td><td>${pill(e.state,e.stale)}</td><td class="num">${fpx(i.current_price)}</td><td class="num">${e.stale?'—':fpc(i.pct_to_next_trigger)}</td><td>${e.stale?'—':`<b class="num">${esc(i.rr_display||'—')}</b> <span class="ld-sub">${esc(i.next_trigger_label||'')}</span>`}</td><td>${dots(i)}</td></tr>`}).join('')||`<tr><td colspan="6" class="ld-empty">${WIN?L('当前没有处在触发窗口的标的（数据过期的不计入）','No asset is in a trigger window (stale data excluded)'):L('这个赛道暂无标的','No assets in this sector yet')}</td></tr>`}
  </tbody></table></div>
  <p class="ld-foot">${L('快照 ','Snapshot ')}${tfmt(SUM.generated_at_utc)} · ${L('有效至 ','valid until ')}${tfmt(SUM.valid_until_utc)} · ${L('白名单封顶 10 个；信号阈值为初值，未回测。','Whitelist capped at 10; signal thresholds are first-pass, not backtested.')}</p>`}

/* 价格水位尺：横向（宽屏）+ 竖向梯（窄屏）共用同一份点位 */
function ruler(c){
  const a=c.valuation.anchors, t=c.valuation.left_tiers, p=c.valuation.current_price;
  const pts=[[a.stress_floor,L('压力底','Stress floor'),'x'],[a.bear_floor,L('熊底','Bear floor'),'x'],...t.slice().reverse().map(x=>[x.trigger_price,L('左侧','L')+x.tier,'l']),[a.weak_bull,L('弱牛','Weak bull'),'x'],...a.take_profit_tiers.map((x,i)=>[x,L('兑现','TP')+(i+1),'t'])].sort((x,y)=>x[0]-y[0]);
  const lo=Math.log(Math.min(a.stress_floor*0.8,p||1e9)),hi=Math.log(Math.max(a.take_profit_tiers[2]*1.1,p||0)),X=v=>((Math.log(v)-lo)/(hi-lo)*100).toFixed(2);
  const horiz=`<div class="ld-ruler-h" aria-hidden="false"><div class="axis"></div>${pts.map((q,k)=>`<div class="mk ${q[2]}" style="left:${X(q[0])}%"><span class="lb ${k%2?'up':'dn'}">${esc(q[1])}<br><b class="num">$${q[0]}</b></span></div>`).join('')}${nz(p)&&p>0?`<div class="cur" style="left:${Math.max(0,Math.min(100,X(p)))}%"><span class="cl">${L('现价','Now')} <b class="num">${fpx(p)}</b></span></div>`:''}</div>`;
  const rows=pts.slice().reverse(); let ins=false, vert='';
  rows.forEach(q=>{ if(!ins&&nz(p)&&p>=q[0]){vert+=`<li class="cur"><span>▶ ${L('现价','Now')}</span><b class="num">${fpx(p)}</b></li>`;ins=true} vert+=`<li class="${q[2]}"><span>${esc(q[1])}</span><b class="num">$${q[0]}</b></li>`});
  if(!ins&&nz(p))vert+=`<li class="cur"><span>▶ ${L('现价','Now')}</span><b class="num">${fpx(p)}</b></li>`;
  return horiz+`<ul class="ld-ruler-v">${vert}</ul>`}

function bucketHTML(b){const k=BK[b.status]||BK.NA;return `<li><span class="bk ${k[1]}">${k[0]}</span><div><b>${esc(b.name)}</b> <span class="ld-sub">${k[2]}</span><div class="ld-sub">${esc(b.summary)}</div></div></li>`}

function eventCard(ev){
  let inner;
  if(!ev||ev.scan_status!=='OK')inner=`<div class="ld-sub">${L('事件扫描暂不可用','Event scan unavailable')}</div>`;
  else if(!ev.active)inner=`<div class="ld-sub">${L('近期无重大事件','No major recent events')}</div>`;
  else inner=`<div><b>${esc(ev.event_title)}</b></div><div class="ld-sub">${L('定性','Type')}：${esc(ev.impact_label||ev.impact_type)} · ${L('触发','Triggered')} ${tfmt(ev.triggered_at_utc)} · ${esc(ev.trigger_value)}</div><div class="ld-sub">${(ev.source_urls||[]).map(u=>`<a href="${esc(u)}" target="_blank" rel="noopener nofollow">${L('原文','Source')}</a>`).join(' · ')}</div>`;
  return `<details class="ld-fold"><summary>${L('AI 突发事件卡','AI event card')} <span class="ld-sub">${ev&&ev.active?L('有事件','1 event'):L('只读，不参与判灯','read-only, no say in the light')}</span></summary>${inner}</details>`}

const LV={high:'bad',mid:'mid',low:'na'};
const remind=r=>(r&&r.length)?`<ul class="ld-rem">${r.map(x=>`<li class="${LV[x.level]||'na'}"><b>${x.level==='high'?L('待办','To do'):x.level==='mid'?L('留意','Note'):L('提醒','Tip')}</b> ${esc(x.text)}</li>`).join('')}</ul>`:'';
function detail(sym){
  const c=CO[sym]; if(!c)return `<div class="ld-empty">${L('加载中…','Loading…')}</div>`;
  const e=eff(c), d=c.decision_switch, v=c.valuation, cp=v.computed, pg=d.position_guidance, m=c.macro_ref, st=ST[e.state];
  const mult=m.budget_multiplier, stale=e.stale;
  const one=stale&&e.state==='INSUFFICIENT_DATA'&&d.state!=='INSUFFICIENT_DATA'?L('快照已超过有效期（现价超 2 小时未刷新），暂不出信号','Snapshot past its validity window (price older than 2h); no signal'):d.one_liner;
  const cap=nz(pg.effective_cap_pct)?`${L('仓位上限','Position cap')} <b class="num">${pg.effective_cap_pct}%</b> <span class="ld-sub">= ${pg.base_cap_pct}% × ${L('结构红灯折减','structural-red discount')} ${pg.r_discount} × ${L('宏观','macro')} ${mult}x</span>`:`<span class="ld-sub">${L('宏观读数不可用，暂不折算','Macro unavailable; no weight cap computed')}</span>`;
  const chips=SUM.items.map(i=>`<a class="ld-pill${i.symbol===sym?' on':''}" href="#leaders/${esc(i.symbol)}">${esc(i.symbol)}</a>`).join('');
  const rcls=x=>(BK[x]||BK.NA);
  const rl=c.r_layer_thesis.map(r=>`<span class="rl ${rcls(r.status)[1]}" tabindex="0" title="${esc(r.rule_id+' '+r.name+'：'+(r.reading||''))}"><i>${rcls(r.status)[0]}</i>${esc(r.rule_id)}</span>`).join('');
  const tiers=v.left_tiers.map(t=>{const hit=nz(v.current_price)&&v.current_price<=t.trigger_price&&!stale;return `<tr class="${hit?'hit':''}"><td><b>${L('第 '+t.tier+' 档','Tier '+t.tier)}</b> <span class="ld-sub">${esc(t.name)}</span></td><td class="num">≤ ${fpx(t.trigger_price)}</td><td class="num">${t.rr_adj.toFixed(1)} : 1</td><td class="num">${t.base_weight_pct}%</td><td class="num">${nz(t.effective_weight_pct)?t.effective_weight_pct+'%':'—'}</td></tr>`}).join('');
  const dr=`<details class="ld-fold"><summary>${L('证据抽屉','Evidence drawer')} <span class="ld-sub">${L('指标明细 · 估值锚复核 · 数据源','indicators · anchor review · sources')}</span></summary>
   <h4>${L('趋势与过热读数','Trend & overheat readings')}</h4><ul class="ld-kv"><li>${L('收盘 / 50 日均线','Close vs 50DMA')}<b class="num">${fpx(v.close_price)} / ${fpx(c.trend_gate.ma50)}</b></li><li>${L('SOL/BTC 高于 30 日均线','Ratio above 30DMA')}<b>${c.trend_gate.ratio_above_ma30===null?L('待接入','pending'):c.trend_gate.ratio_above_ma30?L('是','yes'):L('否','no')}</b></li><li>${L('SOL/BTC 7 日','Ratio 7d')}<b class="num">${fpc(c.trend_gate.ratio_7d_pct)}</b></li><li>RSI14<b class="num">${c.trend_gate.rsi14??'—'}</b></li><li>${L('过热信号','Overheat signals')}<b class="num">${c.overheat.hit} / ${c.overheat.known} ${L('（可判 / 共 ','(known / ')}${c.overheat.total}${L('）',')')}</b></li></ul>
   <ul class="ld-sub ld-sigs">${c.overheat.signals.map(s=>`<li>${s.state===null?'○':s.state?'●':'·'} ${esc(s.name)}${s.state===null?` <i>${L('待接入','pending')}</i>`:''}</li>`).join('')}</ul>
   ${c.evidence_drawer.show_rule_vs_executed?`<h4>${L('承诺 vs 已执行','Rule vs executed')}</h4>`:''}
   <h4>${L('估值锚复核日志','Anchor review log')}</h4><ul class="ld-kv"><li>${L('上次复核','Last review')}<b>${esc((v.last_reviewed_utc||'').slice(0,10))}</b></li><li>${L('模式','Mode')}<b>${esc(v.anchor_mode)}</b></li><li>${L('熊底 / 压力底 / 弱牛 / 情景牛 / EV','bear / stress / weak bull / base bull / EV')}<b class="num">${v.anchors.bear_floor} / ${v.anchors.stress_floor} / ${v.anchors.weak_bull} / ${v.anchors.base_bull} / ${v.anchors.ev_target}</b></li>${v.post_hoc_revised?`<li><b class="ld-flag">${L('事后修订','Revised after the fact')}</b></li>`:''}</ul>
   <h4>${L('论点灯读数','Thesis readings')}</h4><ul class="ld-sub ld-sigs">${c.r_layer_thesis.map(r=>`<li>${esc(r.rule_id)} ${esc(r.name)} · ${esc(r.reading||'')}${r.is_known_structural?` <i>${L('已知结构红灯','known structural')}</i>`:''}</li>`).join('')}</ul>
   <h4>${L('数据源','Sources')}</h4><div class="ld-sub">Binance ${L('现货 / 永续','spot / perp')} · DefiLlama ${L('稳定币','stablecoins')} · ${L('模型','model')} ${esc(c.evidence_drawer.model_version)} · ${L('过期 / 缺失','stale / missing')}：${esc((c.evidence_drawer.stale_fields||[]).join(', ')||L('无','none'))}</div></details>`;
  return `<div class="ld-back"><a href="#leaders">← ${L('核心标的','Core assets')}</a><span class="ld-chips">${chips}</span></div>
  ${macroBar(m)}
  ${remind(c.reminders)}
  <section class="ld-hero ${st[2]}"><div class="ld-hl"><span class="ic">${st[0]}</span><div><div class="ld-h1">${esc(st[1])}</div><div class="ld-one">${esc(one)}</div></div></div>
   <div class="ld-cap">${cap}</div><div class="ld-rl"><span class="ld-sub">${L('论点灯','Thesis')}</span>${rl}</div></section>
  <section class="ld-card"><div class="ld-kpis"><div><div class="ld-sub">${L('修正后盈亏比','Adj. R:R')}</div><div class="ld-big num">${stale?'—':esc(cp.rr_display||(cp.floor_status==='TARGET_REACHED'?L('目标已达','target hit'):L('不计算','n/a')))}</div><div class="ld-sub">${esc({FLOOR_BREACHED:L('已破熊底，暂停按熊底计算','Below bear floor'),STRESS_BREACHED:L('已破压力底，赔率不再计算','Below stress floor'),TARGET_REACHED:L('弱牛目标已达','Weak-bull target reached')}[cp.floor_status]||'')}</div></div>
   <div><div class="ld-sub">${L('距下一触发价','To next level')}</div><div class="ld-big num">${stale?'—':fpc(cp.pct_to_next_trigger)}</div><div class="ld-sub">${esc(cp.next_trigger_label||'')}</div></div>
   <div><div class="ld-sub">${L('实时现价','Price')}</div><div class="ld-big num">${fpx(v.current_price)}</div><div class="ld-sub">${tfmt(v.price_observed_at_utc)}</div></div></div>
   <div class="ld-rulerwrap">${ruler(c)}</div>
   <div class="scroll"><table class="ld-tbl"><thead><tr><th>${L('参考台阶','Step')}</th><th>${L('触发价（UTC 日收盘）','Trigger (UTC close)')}</th><th>${L('修正盈亏比','Adj. R:R')}</th><th>${L('基准权重','Base weight')}</th><th>${L('按当前宏观折算','Macro-adjusted')}${nz(mult)?` ×${mult}`:''}</th></tr></thead><tbody>${tiers}</tbody></table></div>
   <p class="ld-foot">${L('权重是仓位上限的比例；台阶触发价由修正赔率公式反推（UTC 日收盘触发，5% 迟滞）。','Weights are shares of the position cap; trigger prices are solved from the adjusted-odds formula (UTC close, 5% hysteresis).')}</p></section>
  <section class="ld-two"><div class="ld-card"><h3>${L('高频信号 · 3 个独立桶','Signals · 3 independent buckets')}</h3><ul class="ld-bk">${c.s_layer_buckets.map(bucketHTML).join('')}</ul><div class="ld-sub">${L('相对 BTC 强弱作为右侧趋势门槛，不计入桶票数。','Relative strength vs BTC is a right-side gate, not a bucket vote.')}</div></div>
   <div class="ld-card"><h3>${L('突发事件','Events')}</h3>${eventCard(c.ai_event_card)}</div></section>
  ${dr}
  <p class="ld-foot">${L('快照 ','Snapshot ')}${tfmt(c.generated_at_utc)} · ${L('有效至 ','valid until ')}${tfmt(c.valid_until_utc)} · ${esc(d.state_basis||'')}</p>`}

function render(){
  const h=(location.hash||'').slice(1), m=h.match(/^leaders\/([A-Za-z0-9]+)/);
  if(!SUM){root.innerHTML=`<div class="ld-empty">${L('加载中…','Loading…')}</div>`;return}
  if(m){const it=SUM.items.find(i=>i.symbol.toUpperCase()===m[1].toUpperCase());
    if(!it){root.innerHTML=`<div class="ld-empty">${L('没有这个标的','Unknown asset')}</div>`;return}
    if(!CO[it.symbol]){root.innerHTML=detail(it.symbol);fetch(CDIR+it.asset_id+'.json?v='+SUM.snapshot_id).then(r=>r.json()).then(j=>{CO[it.symbol]=j;if(location.hash.toLowerCase().includes('leaders/'+it.symbol.toLowerCase()))render()}).catch(()=>{root.innerHTML=`<div class="ld-empty">${L('详情加载失败，稍后刷新','Detail failed to load')}</div>`});return}
    root.innerHTML=detail(it.symbol);return}
  root.innerHTML=list()}
root.addEventListener('click',e=>{
  const p=e.target.closest('[data-sec]');if(p){SEC=p.dataset.sec;render();return}
  const r=e.target.closest('tr[data-go]');if(r){location.hash='#leaders/'+r.dataset.go}});
root.addEventListener('change',e=>{if(e.target.id==='ld-win'){WIN=e.target.checked;render()}});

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
