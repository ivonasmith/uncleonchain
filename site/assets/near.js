/* NEAR 单币监控页（/core/near/，V2.1）：读 /data/leaders/near/page.json（core/leaders/near/near_daily.py 产出）。
   公开研究页：只给模型状态、读数和过程记录；不出仓位比例、不出买卖指令（部署包合规清单 + docs/表达规范.md）。 */
(function(){
'use strict';
const root=document.getElementById('near'); if(!root)return;
const EN=(document.documentElement.lang||'').startsWith('en'), L=(zh,en)=>EN?en:zh, U=p=>(EN?'/en':'')+p;
const TZ=EN?'America/New_York':'Asia/Singapore', TZN=EN?'ET':'新加坡时间';
const esc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const nz=x=>x!==null&&x!==undefined&&!Number.isNaN(x);
const f2=(x,d=2)=>nz(x)?Number(x).toFixed(d):'—';
const fpx=x=>nz(x)?'$'+(x<10?x.toFixed(4):x.toFixed(2)):'—';
const fpc=(x,d=2)=>nz(x)?(x>0?'+':'')+Number(x).toFixed(d)+'%':'—';
const fm=x=>nz(x)?'$'+(Math.abs(x)>=1e9?(x/1e9).toFixed(2)+'B':Math.abs(x)>=1e6?(x/1e6).toFixed(2)+'M':Math.abs(x)>=1e3?(x/1e3).toFixed(1)+'K':x.toFixed(0)):'—';
const tfmt=iso=>{try{return new Intl.DateTimeFormat(EN?'en-US':'zh-CN',{timeZone:TZ,month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}).format(new Date(iso))+' '+TZN}catch(e){return iso||'—'}};
const info=(t,l)=>`<button type="button" class="info" data-tip="${esc(t)}" aria-label="${esc(l||L('说明','About'))}">i</button>`;
const tag=(t,c)=>`<span class="nr-tag ${c||''}">${esc(t)}</span>`;
const staleTag=(s,asof)=>s?tag(L('沿用 ','As of ')+(asof?String(asof).slice(5,10):'—'),'stale'):'';
let P=null, VIEW='price', WIN='90', FX='near_btc', C4='rev', SLP=null, OPEN=null;

/* ---------- 文案（基线 R / D 原文是英文，中文站用这里的译文；API 保留英文原文） ---------- */
const RZ={
 R1:['价值捕获与 Intents 变现','Intents 30 日成交量较峰值回撤超 40%；或宣称的回购缺少可核验的链上永久销毁（执行率 <80% 或未知）。','Intents 滚动 90 日年化净协议收入连续两个季度下滑且低于 $15M；或 Gas 销毁 + 已核验永久销毁连续两个季度低于新增发行价值的 10%，且捕获费率没有改善。','滚动 90 日年化净收入高于 $15M（9–11 月 $5.58M × 4 = $22.32M；Q4 至今 78 天 $5.13M，年化约 $24.01M）；回购地址是多签托管还是永久销毁，仍待核验。'],
 R2:['通胀治理与机构 / DAT 资金','HSP-029 验证者升级晚于窗口；或 SVRN mNAV < 0.7x / 关键负债条款未知；或 ETF/ETP 连续 4 周净流出。','2027 Q2 前 HSP-029 未在主网生效；或 SVRN 卖出持币超 10% / 违约；或 NRR + 欧洲 ETP 持币量 3 个月内下降超 10%；或基金会 / 解锁地址 30 日向交易所净流入超流通量 1.5%。','Bitwise NRR 持币由 1,466 万（11-20）增至 2,710 万 NEAR（12-11）；SVRN 获 Nasdaq 听证小组延期（12-01），2025 Form 20-F 的优先股重分类尚未完成。'],
 R3:['双线竞争分流','Intents 份额单季下滑超 15%；或 NEAR/TAO 单季跑输超 25%。','Intents 份额连续两个季度累计下滑超 30%，且 NEAR/TAO 与 NEAR/SOL 同时创 24 个月新低、连续两个季度在 200 日均线下。','11-21 审计时三组汇率均高于 200 日均线 29%–36%；本页每天按币安日线更新。'],
 R4:['主权信用、跨链与去中心化','活跃验证者单季减少超 20% 或中本聪系数 8–12；或非资金损失类 AI/TEE 安全事件待第三方审计。','主网停机超 1 小时；或 MPC / Omnibridge 损失超 $10M；或实体级中本聪 < 8 或前 5 名合计超 50%；或机密推理密钥严重泄露。','实体级中本聪 = 9（距 <8 红线仅 0.0287 个百分点）；10-01 BSC Omni Bridge 损失 $3.8M（< $10M），10-03 全额追回；11-08 SGLang / IronClaw 事件 11-25 已更新，第三方审计报告未公开。'],
 R5:['AI 叙事变现核查','Shade Agents / IronClaw / 私密推理缺少公开的独立计费数据（未知）；或 AI 补贴占手续费超 50%。','到 2027 Q2 仍无可核验的第三方付费 AI 收入（年化 < $5M 且未知），且核心开发者月活连续 3 个季度下降超 25%。','第三方付费 AI 推理收入仍未知；Electric Capital 快照（约 302 全职 / 约 958 月活开发者）未见连续 3 个季度下降超 25%。']};
const DZ={D0:['上游宏观与周期','BTC 宏观逆风 / 收缩档'],D1:['供给、HSP-029 与真实份额收益','HSP-029 已于 11-16 批准；流通接近全量'],D2:['经济产出与 Intents 收入','Q4 至今收入爬升；SwapKit 集中度与销毁核验待定'],D3:['机构 ETF 与 DAT 结构','NRR 增至 2,710 万 NEAR；SVRN 20-F 重分类待定'],D4:['估值与赔率对称性',''],D5:['主权信用与安全','实体中本聪 9；SGLang 11-25 更新待第三方审计']};
const LIGHT={GREEN:['●',L('绿','Green')],YELLOW:['●',L('黄','Yellow')],RED:['●',L('红','Red')]};
const STATE={CONTRACTION:L('收缩','Contraction'),NEUTRAL:L('中性','Neutral'),EXPANSION:L('扩张','Expansion'),OVERHEAT:L('过热','Overheat')};
const SRC=u=>u?`<a href="${esc(u)}" target="_blank" rel="noopener nofollow">${esc(u.replace(/^https?:\/\/(www\.)?/,'').split('/')[0])}</a>`:'';

/* ---------- 顶部：切换胶囊 + 上游宏观 + 提醒 ---------- */
function head(){
  const u=P.upstream||{};
  return `<a class="nr-back" href="${U('/core/')}#leaders">← ${L('核心标的','Core assets')}</a><nav class="nr-chips" aria-label="${L('单币切换','Asset switcher')}"><a class="nr-chip" href="${U('/core/')}#leaders/SOL">SOL</a><span class="nr-chip on" aria-current="page">NEAR</span><a class="nr-chip" href="${U('/core/hype/')}">HYPE</a></nav>
  <div class="nr-macro"><span class="nr-sub">${L('上游 BTC 宏观（只读）','Upstream BTC macro (read-only)')}</span><b>${esc(u.label||'—')}</b>${u.btc_proxy_state?tag(L('代理状态 ','Proxy ')+STATE[u.btc_proxy_state]):''}${u.data_freshness?`<span class="nr-sub">${tfmt(u.data_freshness)}</span>`:''}${u.stale?tag(L('上游读数过期','Upstream stale'),'stale'):''}<a class="nr-sub" href="${U('/macro/')}">${L('宏观仪表盘 →','Macro →')}</a></div>
  ${(P.reminders||[]).length?`<ul class="nr-rem">${P.reminders.map(r=>`<li><b>${L('复核','Review')}</b>${esc(r)}</li>`).join('')}</ul>`:''}`}

/* 与 SOL 决策台（leaders.js）同一套价格轴画法 */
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
  return `<svg class="nr-svg nr-ruler" viewBox="0 0 ${W} ${H+DY}" role="img" aria-label="${L('价格轴','Price ladder')}" style="width:100%;height:auto;display:block;overflow:visible">${tr}<g transform="translate(0,${DY})">${g}</g></svg>`}
/* 手机版价格轴（≤767px 替代横向 SVG；SOL / NEAR 共用同一画法）：从高到低，分区底色，现价插在中间，带距现价 */
function ladderV(pts,zones,p){ /* 手机：分档色带（逐档解释在下面的价位表） */
  const bc=zones[0][3], sc=zones[zones.length-1][3], bTop=Math.max(...zones.filter(z=>z[3]===bc).map(z=>z[1])), sBot=Math.min(...zones.filter(z=>z[3]===sc).map(z=>z[0]));
  const vs=pts.map(q=>q[0]).concat(nz(p)?[p]:[]), lo=Math.min(...vs)*0.85, hi=Math.max(...vs)*1.12, nm=z=>z[2].replace(/区| zone/,'');
  return `<div class="lad-v">${cardLad(zones,p,lo,hi,bTop.toFixed(2),sBot.toFixed(2),nm(zones[0]),nm(zones.filter(z=>z[2]).slice(-1)[0]))}</div>`}
/* 价位解释表（大叔 12-18：上面价格轴、下面逐档解释，两币同构） */
function lvTable(rows,p,nowWhy,note){ // rows: [名称, 价格, 怎么来的, 颜色]
  const pf=v=>'$'+v.toFixed(2), r=rows.slice().sort((a,b)=>b[1]-a[1]);
  const now=`<tr class="now"><td><b>▶ ${L('现价','Now')}</b></td><td class="num"><b>${fpx(p)}</b></td><td class="num">—</td><td class="lv-why">${esc(nowWhy)}</td></tr>`;
  let ins=false,tr='';
  r.forEach(q=>{if(!ins&&nz(p)&&p>=q[1]){tr+=now;ins=true}const d=nz(p)?(q[1]/p-1)*100:null;
    tr+=`<tr><td><span style="color:${q[3]}">${esc(q[0])}</span><div class="lv-why-m">${esc(q[2])}</div></td><td class="num">${pf(q[1])}</td><td class="num ${d==null?'':d>=0?'up':'dn'}">${d==null?'—':(d>0?'+':'')+d.toFixed(1)+'%'}</td><td class="lv-why">${esc(q[2])}</td></tr>`});
  if(!ins&&nz(p))tr+=now;
  return `<div class="lv-wrap"><table class="lv-t"><thead><tr><th>${L('价位','Level')}</th><th class="num">${L('价格','Price')}</th><th class="num">${L('距现价','vs now')}</th><th class="lv-why">${L('怎么来的','Derived from')}</th></tr></thead><tbody>${tr}</tbody></table>${note?`<p class="lv-note">${note}</p>`:''}</div>`}
/* ---------- 价格轴（core-unified-1.1）：区位线 + 3 / 5 / 8 : 1 挂单档 + 止盈档；2029 情景价不上尺子、不是挂单价 ---------- */
const ZNAME={Z1:L('深水区','Deep value'),Z2:L('低估区','Undervalued'),Z3:L('中性区','Neutral'),Z4:L('偏贵区','Pricey'),Z5:L('过热区','Overheated')};
const ZCOL=['var(--chart-1)','var(--chart-1)','var(--text-muted)','var(--status-warn)','var(--status-alert)'], ZOP=[.95,.5,.2,.5,.66];
const PERM={PAUSE:L('暂停','Paused'),LIMITED:L('受限','Limited'),OPEN:L('放行','Open')};
const PWHY={'宏观逆风':L('宏观逆风','macro headwind'),'事件红':L('事件红','event red')};
const pwhy=r=>(PWHY[r]||String(r).replace(/ 结构红$/,L(' 结构红',' structural red')).replace(/^红灯 (\d+) 盏$/,L('红灯 $1 盏','$1 red lights')));
function zchips(u){
  if(!u||!u.zone)return '';
  const pm=u.permission||{}, why=(pm.reasons||[]).map(pwhy).join(' · ');
  return `<div class="zcs"><span class="zc ${u.zone.toLowerCase()}">${u.zone} ${ZNAME[u.zone]}</span>${pm.level?`<span class="pc ${pm.level.toLowerCase()}" title="${esc(why)}">${L('许可：','Permit: ')}<b>${PERM[pm.level]}</b>${why?`<small>（${esc(why)}）</small>`:''}</span>`:''}</div>`}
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

function zoneLad(b,fl,hot,p,hotLbl,flLbl,scen){ // 手机 / 窄屏：区位色带（对数刻度）
  if(!nz(p)||!b||b.length<4)return '';
  const [lo,hi]=scRange(scen,Math.min(fl*0.85,p*0.9),Math.max(b[3]*1.25,p*1.1)), lg=Math.log, X=v=>Math.max(0,Math.min(100,(lg(v)-lg(lo))/(lg(hi)-lg(lo))*100));
  const E=[lo,...b,hi], seg=E.slice(0,-1).map((a,k)=>`<i style="left:${X(a).toFixed(2)}%;width:${(X(E[k+1])-X(a)).toFixed(2)}%;background:${ZCOL[k]};opacity:${ZOP[k]}"></i>`).join('');
  const lab=E.slice(0,-1).map((a,k)=>`<span style="left:${((X(a)+X(E[k+1]))/2).toFixed(1)}%;color:${k===2?'var(--text-secondary)':ZCOL[k]}">Z${k+1}</span>`).join('');
  const fx=X(fl), hx=X(hot), px=X(p), sh=v=>'$'+(v>=100?v.toFixed(0):v>=10?v.toFixed(2):v.toFixed(3));
  return `<div class="zl-w">${scTrackM(scen,X)}<div class="cl-lad zl"><div class="cl-now" style="left:${px.toFixed(1)}%"><span>${L('现价 ','Now ')}${sh(p)}</span></div><div class="cl-bar">${seg}<b style="left:${px.toFixed(1)}%"></b></div>
   <div class="zl-z">${lab}</div>
   <div class="zl-k"><span style="left:${fx.toFixed(1)}%;transform:translateX(${fx<18?'0':'-50%'})"><i class="tk"></i>${flLbl} ${sh(fl)}</span><span style="left:${hx.toFixed(1)}%;transform:translateX(${hx>82?'-100%':'-50%'})"><i class="tk"></i>${hotLbl} ${sh(hot)}</span></div></div></div>`}
function levels(v){return v.price_levels&&v.price_levels.zone_lines?v.price_levels:null}
function ruler(v){
  const lv=levels(v), p=v.p0_usd;
  if(!lv)return `<p class="nr-note">${L('价格轴按新口径（core-unified-1.1）重算中，下一次小时刷新后出现。','The price ladder is being rebuilt on the core-unified-1.1 basis; it appears after the next hourly refresh.')}</p>`;
  const zl=lv.zone_lines, col={d:'var(--status-alert)',b:'var(--chart-1)',e:'var(--text-muted)',t:'var(--chart-4)'}, scen=v.unified&&v.unified.scenarios, tp=lv.take_profit||[];
  const [lo,hi]=scRange(scen,lv.stress_floor*0.85,Math.max(zl.ev*1.25,(tp.length?tp[tp.length-1].price:0)*1.1)), edges=[lo,zl.z1_top,zl.ev_half,zl.ev_125,zl.ev,hi];
  const zones=edges.slice(0,-1).map((a,k)=>[a,edges[k+1],k===2?'':ZNAME['Z'+(k+1)],ZCOL[k],ZOP[k]]);
  const pts=[[lv.stress_floor,L('压力底','Stress floor'),col.d],...lv.buy.map((b,i)=>[b.price,L('挂单 ','Bid ')+(i+1),col.b]),[zl.ev_half,L('Z2 上沿','Z2 top'),col.e],...tp.map(t=>[t.price,L('止盈 ','TP ')+t.tier+(t.tier===2?L(' · 过热线',' · overheat'):''),col.t])];
  const svg=ladderSVG(pts,zones,p,lo,hi,scen)+`<div class="lad-v">${zoneLad([zl.z1_top,zl.ev_half,zl.ev_125,zl.ev],lv.stress_floor,zl.ev,p,L('过热线','Overheat'),L('压力底','Stress'),scen)}</div>`;
  const TPT=[[L('Z4 起','Z4 starts'),L('EV ÷ 1.25：EV/P 低于 1.25 = 偏贵区','EV ÷ 1.25: below 1.25× EV/P = pricey')],[L('Z5 起','Z5 starts'),L('现价 ≥ 2029 四情景加权期望 EV（EV/P ≤ 1）= 过热区','Price ≥ the weighted 2029 EV (EV/P ≤ 1) = overheated')],[L('基准情景锚','Base anchor'),L('基准情景锚 $7.00（高于 EV）','Base scenario anchor (above EV)')],[L('乐观情景锚','Bull anchor'),L('乐观情景锚 $15.00（高于 EV）','Bull scenario anchor (above EV)')]];
  const rows=[...tp.map((t,i)=>[L('止盈 ','TP ')+t.tier+' · '+TPT[i][0],t.price,TPT[i][1]+L(' · 兑现 25%',' · take 25%'),'t']),
    [L('Z3 起','Z3 starts'),zl.ev_half,L('EV ÷ 2：低于这里 EV/P ≥ 2 = 低估区上沿','EV ÷ 2: below here EV/P ≥ 2 (top of undervalued)'),'e'],
    ...lv.buy.map((b,i)=>[L('挂单 ','Bid ')+(i+1)+(i===0?L(' · Z1 上沿',' · Z1 top'):''),b.price,L(`弱牛 $3.63 对压力底 $${lv.stress_floor.toFixed(2)} 的赔率 ${b.k} : 1`+(i===0?`（三条线取最低：${lv.z1_binding||'3:1 线'}）`:''),`Weak bull vs stress floor $${lv.stress_floor.toFixed(2)} at ${b.k} : 1`),'b']),
    [L('压力底 D','Stress floor D'),lv.stress_floor,L(`= min(β 路径, 比值路径)：BTC 压力底 $38,200 情景下 NEAR 的价格，每月冻结；BTC 再跌到 $35,700 为 $${lv.stress_floor_deep.toFixed(2)}`,`min(beta route, ratio route) at the $38,200 BTC stress floor; frozen monthly. $${lv.stress_floor_deep.toFixed(2)} if BTC hits $35,700`),'d']];
  const sig=lv.take_profit_signal;
  return svg+lvTable(rows.map(r=>[r[0],r[1],r[2],col[r[3]]]),p,(v.unified&&v.unified.zone?v.unified.zone+' '+ZNAME[v.unified.zone]:''),L('挂单档 = 弱牛对压力底的赔率达到 3 / 5 / 8 : 1 时的价格 (弱牛 + k × 压力底) ÷ (k + 1)；Z1 上沿 = 3:1 线、尾部覆盖线、EV ÷ 2 三者最低；止盈四档各兑现 25%：EV ÷ 1.25、EV、基准情景锚、乐观情景锚——只有高于 EV 的情景锚能进兑现档，弱牛 / 尾部永远不能。上方灰色「2029 情景」轨道是模型假设，不是挂单价。未回测。','Bids solve (W + k·D)/(k + 1) for 3/5/8 : 1 weak-bull odds vs the stress floor D; Z1 top = lowest of the 3:1 line, tail-cover line and EV ÷ 2; four take-profit tiers of 25%: EV ÷ 1.25, EV, base anchor, bull anchor — only anchors above EV qualify; weak bull / tail never. The grey 2029 track holds model assumptions, not order prices. Not backtested.'))+(sig?`<p class="lv-note"><b>${L('信号档（不设价格）','Signal tier (no price)')}</b>：${esc(sig.rule)}</p>`:'')+(scen?scenFold(v.unified,p):'')}

/* ---------- 模块 1：首屏状态卡 ---------- */
function mod1(){
  const v=P.api.valuation, mb=P.model_b, a=v.model_a||{}, o=v.odds||{}, rt=P.api['red-team'];
  const met=a.status_label==='CONDITIONS_MET';
  const counts=['RED','YELLOW','GREEN'].map(k=>rt.rules.filter(r=>r.light===k).length);
  const lv=levels(v), uu=v.unified||{}, z=lv?[uu.zone+' '+ZNAME[uu.zone],'ok']:['—',''];
  const title=`${z[0]} · ${L('现价','Now')} ${fpx(v.p0_usd)}`;
  const sub=lv?L(`距深水上沿 $${lv.zone_lines.z1_top.toFixed(2)} ${fpc(lv.pct_to_z1_top,1)}${uu.sens_deep?` · 若 BTC 压力底下修到 $${uu.sens_deep.btc.toLocaleString('en-US')}：深水上沿 → $${uu.sens_deep.z1_top.toFixed(2)}`:''}`,`To deep-zone top $${lv.zone_lines.z1_top.toFixed(2)} ${fpc(lv.pct_to_z1_top,1)}${uu.sens_deep?` · if the BTC stress floor drops to $${uu.sens_deep.btc.toLocaleString('en-US')}: deep-zone top → $${uu.sens_deep.z1_top.toFixed(2)}`:''}`):'';
  const hero=`<section class="nr-hero"><div class="nr-sub">${L('价格轴','Price ladder')} · ${tag(z[0],z[1])} · gate_status: <b>${esc(rt.overall_gate_status)}</b> · R1–R5 ${L(`${counts[0]} 红 ${counts[1]} 黄 ${counts[2]} 绿`,`${counts[0]} red, ${counts[1]} yellow, ${counts[2]} green`)}</div>
   <h2>${title}</h2><p>${sub}</p>
   ${zchips(uu)}${ruler(v)}</section>`;
  const hz=v.horizon_annualized_dual_basis||{};
  const hrows=Object.keys(hz).map(h=>`<tr><td>${h.slice(0,7)}</td><td class="num">${fpc(hz[h].arithmetic_ev_annualized_pct)}</td><td class="num">${fpc(hz[h].geometric_log_annualized_pct)}</td></tr>`).join('');
  const A=`<section class="nr-card"><h3>${L('模型 A：估值与赔率','Model A: Valuation & odds')} ${tag(z[0],z[1])}${staleTag(v.stale,P.live&&P.live.observed_at_utc)}${info(L('EV = 2029-04 四个情景（$0.75 / $3.63 / $7.00 / $15.00，概率 20/45/25/10%）的加权值，已扣 nearcore 单客户端 12.5% 折价。赔率 = (弱牛 − 现价) / (现价 − 压力底)，压力底 D = BTC 压力底情景下 NEAR 的价格；尾部不再做赔率分母。','EV is the probability-weighted 2029-04 scenario value. Odds = (weak bull − price) / (price − stress floor D); the 2029 tail is no longer an odds denominator.'))}</h3>
   <div class="nr-kpis"><div><div class="nr-sub">${L('实时 P₀','Live P₀')}</div><div class="nr-big num">${fpx(v.p0_usd)}</div><div class="nr-sub">${tfmt(v.p0_observed_at_utc)}</div></div>
   <div><div class="nr-sub">EV / P₀ <span class="nr-sub">（EV $${f2(v.ev_2029_usd,4)}）</span></div><div class="nr-big num">${f2(v.ev_multiple)}x</div><div class="nr-sub">${L('门槛 > 2.0x','bar > 2.0x')} ${a.ev_ge_2x?tag(L('满足','met'),'ok'):tag(L('不满足','not met'),'warn')}</div></div>
   <div><div class="nr-sub">${L('赔率 · 弱牛对压力底','Odds · weak bull vs stress floor')}</div><div class="nr-big num">${nz(uu.odds_w_d)?f2(uu.odds_w_d)+' : 1':'—'}</div><div class="nr-sub">${L('尾部覆盖 ','Tail cover ')}${nz(uu.tail_cover)?f2(uu.tail_cover)+' : 1':'—'}</div></div>
   <div><div class="nr-sub">${L('年化 · 算术 / 几何','Annualized · arith. / geo.')}</div><div class="nr-big num">${nz(uu.ann_arith)?fpc(uu.ann_arith*100,0)+' / '+fpc(uu.ann_geo*100,0):'—'}</div><div class="nr-sub">${L('到 2029-04，情景加权','to 2029-04, scenario-weighted')}</div></div></div>
   <div class="nr-scroll"><table class="nr-t"><thead><tr><th>${L('到期','Horizon')}</th><th class="num">${L('算术期望年化','Arithmetic EV ann.')}</th><th class="num">${L('几何（对数）期望年化','Geometric (log) ann.')}</th></tr></thead><tbody>${hrows}</tbody></table></div>
   </section>`;
  const fx=mb.fx||{}, pk=mb.pulse||{};
  const fxr=[['near_btc','NEAR/BTC'],['near_sol','NEAR/SOL'],['near_tao','NEAR/TAO']].map(([k,n])=>{const x=fx[k];return `<tr><td>${n}</td><td class="num">${x?fpc(x.dev_ma200_pct):'—'}</td><td class="num">${x&&nz(x.pctile_24m)?x.pctile_24m+'%':'—'}</td><td>${x&&x.at_24m_low?tag(L('24 个月新低','24M low'),'alert'):''}</td></tr>`}).join('');
  const oh=(mb.overheat||[]).map(s=>`<li>${s.state===null?'○':s.state?'●':'·'} ${esc(s.name)}${s.state===null?` <i class="nr-sub">${L('待接入','pending')}</i>`:''}</li>`).join('');
  const B=`<section class="nr-card"><h3>${L('模型 B：趋势与动量观测','Model B: Trend & momentum observation')} ${staleTag(P.series.stale,P.series.asof)}${info(L('BTC 代理状态只读宏观仪表盘的 L1 档位；脉冲时钟从 2026-10-12 的 $6.00 峰值起算；三组汇率与 200 日均线的偏离、在近 24 个月里的分位，每天按币安日线更新。过热信号是初值，未回测。','BTC proxy state is read-only from the macro dashboard. Pulse clock counts from the 2026-10-12 $6.00 peak. FX deviations vs 200D MA and 24-month percentile update daily from Binance. Overheat signals are first-pass, not backtested.'))}</h3>
   <div class="nr-kpis"><div><div class="nr-sub">${L('BTC 代理状态','BTC proxy state')}</div><div class="nr-big">${esc(STATE[mb.btc_proxy_state]||'—')}</div><div class="nr-sub">${esc(mb.btc_proxy_state||'')}</div></div>
   <div><div class="nr-sub">${L('脉冲时钟','Pulse clock')}</div><div class="nr-big num">${L('第 ','Wk ')}${f2(pk.weeks_since_peak,1)}${L(' 周','')}</div><div class="nr-sub">${L('距 10-12 峰值 $6.00 ','From 10-12 $6.00 peak ')}<span class="num ${pk.drawdown_pct<0?'dn':'up'}">${fpc(pk.drawdown_pct)}</span></div></div>
   <div><div class="nr-sub">${L('过热信号','Overheat signals')}</div><div class="nr-big num">${mb.overheat_count} / 3</div><div class="nr-sub">${3-mb.overheat_known?L(`${3-mb.overheat_known} 项待接入`,`${3-mb.overheat_known} pending`):''}</div></div>
   <div><div class="nr-sub">${L('近 90 日 β（对 BTC）','90D beta vs BTC')}</div><div class="nr-big num">${f2(P.api.microstructure.asymmetric_beta.rolling_90d)}</div><div class="nr-sub">${L('页面实算；部署包 β 不可复现，已弃用','measured here; bundle beta not reproducible, retired')}</div></div></div>
   <div class="nr-scroll"><table class="nr-t"><thead><tr><th>${L('汇率','Pair')}</th><th class="num">${L('较 200 日均线','vs 200D MA')}</th><th class="num">${L('24 个月分位','24M pctile')}</th><th></th></tr></thead><tbody>${fxr}</tbody></table></div>
   <details class="nr-fold" style="margin:8px 0 0"><summary>${L('过热信号与不对称 β','Overheat signals & asymmetric beta')}</summary><ul class="nr-sub" style="margin:0;padding-left:18px">${oh}</ul>${asym()}</details></section>`;
  const strip=`<section class="nr-card" style="margin-bottom:14px"><h3>${L('冻结红队条','Frozen red-team strip')} R1–R5 ${tag('gate_status: '+rt.overall_gate_status,rt.overall_gate_status==='BLOCKING'?'alert':'ok')} ${info(L('R1–R5 是部署包 12-17 冻结的复核灯；本页能自动算的部分（R1 滚动 90 日收入、R3 汇率、R4 账户级中本聪）每天复核，触红条件全部满足才自动转红。任一红灯 → BLOCKING。','R1–R5 lights were frozen on 12-17; the parts we can compute are re-checked daily and only turn red when every red condition is met. Any red → BLOCKING.'))}</h3>
   <div class="nr-strip">${rt.rules.map(r=>`<button type="button" class="nr-r ${r.light}" data-r="${r.id}" aria-expanded="${OPEN===r.id}"><i>${LIGHT[r.light][0]}</i>${r.id} <span class="nr-sub">${esc(EN?r.name:RZ[r.id][0])}</span></button>`).join('')}</div>
   ${OPEN&&OPEN.startsWith('R')?rdet(rt.rules.find(r=>r.id===OPEN)):''}
   <div class="nr-strip" style="margin-top:12px"><span class="nr-sub">${L('维度评级','Dimensions')}</span>${P.dims.map(d=>`<button type="button" class="nr-d" data-d="${d.id}">${d.id} ${esc(EN?d.label:DZ[d.id][0])}<b>${esc(d.grade)}</b></button>`).join('')}</div></section>`;
  return hero+`<div class="nr-g2">${A}${B}</div>`+strip}
function asym(){
  const b=P.api.microstructure.asymmetric_beta, F=P.fingerprint.ai_era_2023_onwards, u=b.up_gt_5||{}, d=b.down_lt_minus_5||{};
  return `<table class="nr-t"><thead><tr><th>${L('2023 年起周线','Weekly since 2023')}</th><th class="num">${L('周数','Weeks')}</th><th class="num">OLS β</th><th class="num">${L('均值比 β','Mean-ratio β')}</th></tr></thead><tbody>
   <tr><td>${L('BTC 周涨 > 5%','BTC week > +5%')}</td><td class="num">${u.n??'—'}</td><td class="num">${f2(u.ols_beta)}</td><td class="num">${f2(u.mean_ratio_beta)}</td></tr>
   <tr><td>${L('BTC 周跌 < −5%','BTC week < −5%')}</td><td class="num">${d.n??'—'}</td><td class="num">${f2(d.ols_beta)}</td><td class="num">${f2(d.mean_ratio_beta)}</td></tr></tbody></table>
   <div class="nr-sub">${L(`BTC 大涨周 NEAR 跑赢的比例 ${nz(u.outperform_prob)?(u.outperform_prob*100).toFixed(1)+'%':'—'}，BTC 大跌周 NEAR 收涨的比例 ${nz(d.positive_prob)?(d.positive_prob*100).toFixed(1)+'%':'—'}。部署包的 β（涨 1.67 / 跌 2.14）没写算法、本站两种口径都无法复现，已弃用；压力底用的是均值比 β。`,`NEAR beat BTC in ${nz(u.outperform_prob)?(u.outperform_prob*100).toFixed(1)+'%':'—'} of big-up weeks; rose in ${nz(d.positive_prob)?(d.positive_prob*100).toFixed(1)+'%':'—'} of big-down weeks. The bundle's betas (1.67 up / 2.14 down) are not reproducible by either method and are retired; the stress floor uses the mean-ratio beta.`)}</div>`}
function rdet(r){
  if(!r)return '';
  const z=RZ[r.id], ac=(r.auto_checks||[]).map(c=>`<li>${esc(c.name)}：<b class="num">${esc(nz(c.value_usd)?fm(c.value_usd):String(c.value))}</b>${c.stale?' '+tag(L('沿用旧值','stale'),'stale'):''}</li>`).join('');
  return `<div class="nr-rdet"><div><b>${r.id} ${esc(EN?r.name:z[0])}</b> · ${LIGHT[r.light][1]}${r.light!==r.frozen_light?` <span class="nr-sub">（${L('冻结时','frozen')} ${LIGHT[r.frozen_light][1]}）</span>`:''} · gate_status: ${esc(r.gate_status)} · as_of ${esc(r.as_of)}</div>
   <div class="nr-sub">${L('黄灯条件','Yellow if')}：${esc(EN?r.yellow_trigger:z[1])}</div><div class="nr-sub">${L('红灯条件','Red if')}：${esc(EN?r.red_trigger:z[2])}</div><div>${L('证据','Evidence')}：${esc(EN?r.evidence:z[3])}</div>${ac?`<ul class="nr-sub" style="margin:4px 0 0;padding-left:18px">${ac}</ul>`:''}</div>`}

/* ---------- SVG 折线图（右侧 Y 轴、只留横向网格、参考线虚线；桌面悬停 / 手机点按读数） ---------- */
const CH={};
function lineChart(id,o){
  const W=760,H=o.h||(innerWidth<600?460:280),pl=8,pr=58,pt=10,pb=22, all=o.series.flatMap(s=>s.pts);
  if(!all.length)return `<div class="nr-sub">${L('暂无数据','No data')}</div>`;
  const xs=all.map(p=>Date.parse(p[0])), x0=Math.min(...xs), x1=Math.max(...xs);
  let ys=all.map(p=>p[1]).concat((o.refs||[]).filter(r=>r.inRange!==false).map(r=>r.v)).filter(v=>nz(v)&&(!o.log||v>0));
  if(o.band)ys=ys.concat(o.band.lo,o.band.hi);
  let y0=Math.min(...ys), y1=Math.max(...ys); if(!o.log){const pad=(y1-y0)*0.06||1;y0-=pad;y1+=pad}else{y0*=0.92;y1*=1.08}
  const tY=v=>o.log?Math.log(v):v, X=t=>pl+(t-x0)/((x1-x0)||1)*(W-pl-pr), Y=v=>pt+(1-(tY(v)-tY(y0))/((tY(y1)-tY(y0))||1))*(H-pt-pb);
  const ticks=[]; for(let i=0;i<=4;i++){const v=o.log?Math.exp(tY(y0)+(tY(y1)-tY(y0))*i/4):y0+(y1-y0)*i/4;ticks.push(v)}
  const fmtY=o.fmt||(v=>v>=1000?v.toFixed(0):v>=10?v.toFixed(1):v>=0.1?v.toFixed(2):v.toPrecision(2));
  let g=ticks.map(v=>`<line class="grid" x1="${pl}" x2="${W-pr}" y1="${Y(v).toFixed(1)}" y2="${Y(v).toFixed(1)}"/><text class="ax" x="${W-pr+6}" y="${(Y(v)+3).toFixed(1)}">${fmtY(v)}</text>`).join('');
  const yrs=[];for(let y=new Date(x0).getUTCFullYear();y<=new Date(x1).getUTCFullYear();y++){const t=Date.UTC(y,0,1);if(t>=x0&&t<=x1)yrs.push(t)}
  const xt=(x1-x0)<400*864e5?[x0,(x0+x1)/2,x1]:yrs;
  g+=xt.map(t=>`<text class="ax" x="${X(t).toFixed(1)}" y="${H-6}" text-anchor="middle">${new Date(t).toISOString().slice(0,(x1-x0)<400*864e5?10:4)}</text>`).join('');
  let bands='';
  (o.regimes||[]).forEach(b=>{const a=Math.max(Date.parse(b[0]),x0),z=Math.min(Date.parse(b[1])+864e5,x1);if(z>a)bands+=`<rect x="${X(a).toFixed(1)}" y="${pt}" width="${(X(z)-X(a)).toFixed(1)}" height="${H-pt-pb}" fill="${b[2]}" opacity=".10"/>`});
  if(o.band)bands+=`<rect x="${pl}" y="${Y(o.band.hi).toFixed(1)}" width="${W-pl-pr}" height="${(Y(o.band.lo)-Y(o.band.hi)).toFixed(1)}" fill="var(--chart-3)" opacity=".10"/><text class="rl" x="${pl+4}" y="${(Y(o.band.hi)+11).toFixed(1)}" fill="var(--text-muted)">${esc(o.band.label)}</text>`;
  const path=pts=>pts.map((p,i)=>(i?'L':'M')+X(Date.parse(p[0])).toFixed(1)+','+Y(p[1]).toFixed(1)).join('');
  let fill='';
  if(o.spread){const [a,b]=o.spread, mb=new Map(b.map(p=>[p[0],p[1]]));const pr_=a.filter(p=>mb.has(p[0]));
    for(let i=1;i<pr_.length;i++){const p=pr_[i-1],q=pr_[i],up=(p[1]-mb.get(p[0]))>=0;
      fill+=`<path d="M${X(Date.parse(p[0])).toFixed(1)},${Y(p[1]).toFixed(1)}L${X(Date.parse(q[0])).toFixed(1)},${Y(q[1]).toFixed(1)}L${X(Date.parse(q[0])).toFixed(1)},${Y(mb.get(q[0])).toFixed(1)}L${X(Date.parse(p[0])).toFixed(1)},${Y(mb.get(p[0])).toFixed(1)}Z" fill="var(--signal-${up?'up':'down'})" opacity=".14"/>`}}
  const lines=o.series.map(s=>`<path d="${path(s.pts)}" fill="none" stroke="${s.color}" stroke-width="${s.w||1.6}"${s.dash?' stroke-dasharray="5 4"':''}/>`).join('');
  const refs=(o.refs||[]).filter(r=>r.v>=y0&&r.v<=y1).map(r=>`<line class="ref" x1="${pl}" x2="${W-pr}" y1="${Y(r.v).toFixed(1)}" y2="${Y(r.v).toFixed(1)}" stroke="${r.color}"/><text class="rl" x="${W-pr-4}" y="${(Y(r.v)-3).toFixed(1)}" text-anchor="end" fill="${r.color}">${esc(r.label)}</text>`).join('');
  CH[id]={o,X,Y,x0,x1,W,H,pl,pr,pt,pb};
  return `<div class="nr-read" id="rd-${id}">${esc(o.hint||L('悬停 / 点按图表看读数','Hover / tap for values'))}</div><svg class="nr-svg" id="sv-${id}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.aria||'')}"><defs><pattern id="nr-hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="var(--signal-down)" opacity=".55"/><line x1="0" y1="0" x2="0" y2="6" stroke="var(--bg-surface)" stroke-width="2"/></pattern></defs>${bands}${g}${fill}${lines}${refs}<line id="cx-${id}" y1="${pt}" y2="${H-pb}" stroke="var(--chart-axis)" stroke-width="1" visibility="hidden"/></svg>`}
function hover(e){
  const sv=e.target.closest&&e.target.closest('svg.nr-svg'); if(!sv)return;
  const id=sv.id.slice(3), c=CH[id]; if(!c)return;
  const r=sv.getBoundingClientRect(), px=(e.clientX-r.left)/r.width*c.W, t=c.x0+(px-c.pl)/(c.W-c.pl-c.pr)*(c.x1-c.x0);
  const s0=c.o.series[0].pts; if(!s0.length)return;
  let best=s0[0]; for(const p of s0){if(Math.abs(Date.parse(p[0])-t)<Math.abs(Date.parse(best[0])-t))best=p}
  const d=best[0], vals=c.o.series.map(s=>{const q=s.pts.find(p=>p[0]===d);return q?`${s.name} ${(c.o.fmt||(v=>v>=10?v.toFixed(2):v.toPrecision(4)))(q[1])}`:''}).filter(Boolean).join(' · ');
  const cx=document.getElementById('cx-'+id); cx.setAttribute('x1',c.X(Date.parse(d)));cx.setAttribute('x2',c.X(Date.parse(d)));cx.setAttribute('visibility','visible');
  document.getElementById('rd-'+id).textContent=d+' · '+vals}

/* ---------- 模块 2：三视图联动主图 ---------- */
function regimeBands(){
  const col={CONTRACTION:'var(--signal-down)',EXPANSION:'var(--signal-up)'}, rg=P.series.regime||[], out=[];
  rg.forEach(([d,s])=>{if(!col[s])return;const l=out[out.length-1];if(l&&l[3]===s&&(Date.parse(d)-Date.parse(l[1]))<=2*864e5)l[1]=d;else out.push([d,d,col[s],s])});
  return out}
function ma(pts,n){const o=[];let s=0;for(let i=0;i<pts.length;i++){s+=pts[i][1];if(i>=n)s-=pts[i-n][1];if(i>=n-1)o.push([pts[i][0],s/n])}return o}
function mod2(){
  const S=P.series, v=P.api.valuation, near=S.near||[];
  const tabs=[['price',L('价格 + BTC 宏观底色','Price + BTC regime')],['norm',L('NEAR vs BTC（基期 = 100）','NEAR vs BTC (=100)')],['fx',L('相对汇率','Relative FX')]].map(([k,t])=>`<button type="button" data-view="${k}" class="${VIEW===k?'on':''}">${t}</button>`).join('');
  let body='';
  if(VIEW==='price'){
    const pts=near.filter(p=>p[0]>='2024-06-01');
    body=`<div class="nr-legend"><span><i style="border-color:var(--chart-1)"></i>NEAR</span><span><i class="dash" style="border-color:var(--chart-2)"></i>${L('200 日均线','200D MA')}</span><span><i class="box" style="background:var(--signal-down);opacity:.3"></i>${L('BTC 收缩','BTC contraction')}</span><span><i class="box" style="background:var(--signal-up);opacity:.3"></i>${L('BTC 扩张','BTC expansion')}</span></div>`+
     lineChart('main',{log:true,series:[{name:'NEAR',pts,color:'var(--chart-1)'},{name:'MA200',pts:ma(near,200).filter(p=>p[0]>='2024-06-01'),color:'var(--chart-2)',dash:true,w:1.2}],regimes:regimeBands(),
      refs:[{v:6,label:L('$6.00 · 10-12 脉冲峰','$6.00 · pulse peak'),color:'var(--status-alert)'},{v:v.p0_usd,label:'P₀ '+fpx(v.p0_usd),color:'var(--text-primary)'},...(levels(v)?[{v:levels(v).zone_lines.z1_top,label:'$'+levels(v).zone_lines.z1_top.toFixed(2)+L(' · Z1 深水上沿',' · Z1 top'),color:'var(--status-warn)'},{v:levels(v).stress_floor,label:'$'+levels(v).stress_floor.toFixed(2)+L(' · 压力底',' · stress floor'),color:'var(--status-neutral)'}]:[])],aria:'NEAR price'})+
     `<p class="nr-note">${L('背景底色 = 宏观仪表盘 L1 档位（解读日志自 2026-09-29 起才有逐日记录，更早的区间不着色）。对数坐标。','Shading = macro dashboard L1 regime (daily log starts 2026-09-29). Log scale.')}</p>`}
  else if(VIEW==='norm'){
    const st={'90':new Date(Date.now()-90*864e5).toISOString().slice(0,10),'ytd':new Date().getUTCFullYear()+'-01-01','ai':'2023-01-01'}[WIN];
    const nb=(arr)=>{const a=arr.filter(p=>p[0]>=st);const b0=a.length?a[0][1]:1;return a.map(p=>[p[0],p[1]/b0*100])};
    const n=nb(near), b=nb(S.btc||[]);
    body=`<div class="nr-seg">${[['90','90D'],['ytd','YTD'],['ai',L('2023 AI 周期以来','Since 2023 AI cycle')]].map(([k,t])=>`<button type="button" data-win="${k}" class="${WIN===k?'on':''}">${t}</button>`).join('')}</div>
     <div class="nr-legend"><span><i style="border-color:var(--chart-1)"></i>NEAR</span><span><i style="border-color:var(--chart-4)"></i>BTC</span><span><i class="box" style="background:var(--signal-up);opacity:.3"></i>${L('NEAR 跑赢','NEAR ahead')}</span><span><i class="box" style="background:var(--signal-down);opacity:.3"></i>${L('NEAR 跑输','NEAR behind')}</span></div>`+
     lineChart('main',{log:WIN==='ai',series:[{name:'NEAR',pts:n,color:'var(--chart-1)'},{name:'BTC',pts:b,color:'var(--chart-4)'}],spread:[n,b],refs:[{v:100,label:'100',color:'var(--chart-axis)'}],aria:'NEAR vs BTC',fmt:x=>x.toFixed(1)})}
  else{
    const s=S[FX]||[], x=P.model_b.fx[FX]||{}, w=s.slice(-730).map(p=>p[1]).sort((a,b)=>a-b), q=k=>w.length?w[Math.floor((w.length-1)*k)]:null;
    body=`<div class="nr-seg">${[['near_btc','NEAR/BTC'],['near_sol','NEAR/SOL'],['near_tao','NEAR/TAO']].map(([k,t])=>`<button type="button" data-fx="${k}" class="${FX===k?'on':''}">${t}</button>`).join('')}</div>
     <div class="nr-legend"><span><i style="border-color:var(--chart-1)"></i>${FX.toUpperCase().replace('_','/')}</span><span><i class="dash" style="border-color:var(--chart-2)"></i>${L('200 日均线','200D MA')}</span><span><i class="box" style="background:var(--chart-3);opacity:.3"></i>${L('近 24 个月 10%–90% 分位带','24M 10–90% band')}</span></div>`+
     lineChart('main',{log:true,series:[{name:FX.toUpperCase(),pts:s,color:'var(--chart-1)'},{name:'MA200',pts:ma(s,200),color:'var(--chart-2)',dash:true,w:1.2}],band:w.length?{lo:q(0.1),hi:q(0.9),label:L('24M 10–90%','24M 10–90%')}:null,aria:'relative FX',fmt:v=>v.toPrecision(4)})+
     `<p class="nr-note">${L(`较 200 日均线 ${fpc(x.dev_ma200_pct)}，在近 24 个月里处在第 ${nz(x.pctile_24m)?x.pctile_24m:'—'} 分位（${x.window_days||0} 个交易日）。NEAR/SOL、NEAR/TAO 供 R3 复核。`,`${fpc(x.dev_ma200_pct)} vs 200D MA; ${nz(x.pctile_24m)?x.pctile_24m:'—'}th percentile of the last 24 months. NEAR/SOL and NEAR/TAO feed R3.`)}</p>`}
  return `<div class="nr-layer"><b>${L('主图','Main chart')}</b><span class="nr-sub">${L('币安现货日线','Binance spot daily')} · ${esc(S.asof?S.asof.slice(0,10):'—')} ${staleTag(S.stale,S.asof)}</span></div>
  <section class="nr-card" style="margin-bottom:14px"><div class="nr-tabs" role="tablist">${tabs}</div>${body}</section>`}

/* ---------- 模块 3：四张统计卡 ---------- */
function bars(items,o){
  const W=360,H=o.h||180,pl=8,pr=72,pt=16,pb=26, vs=items.map(i=>i.v).concat(o.refs?o.refs.map(r=>r.v):[]), mx=Math.max(0,...vs)*1.12, mn=Math.min(0,...vs)*1.35;
  const Y=v=>pt+(1-(v-mn)/((mx-mn)||1))*(H-pt-pb), bw=(W-pl-pr)/items.length;
  const b=items.map((it,i)=>`<rect class="nr-bar${it.v<0?' neg':''}" x="${(pl+i*bw+bw*0.2).toFixed(1)}" y="${Math.min(Y(it.v),Y(0)).toFixed(1)}" width="${(bw*0.6).toFixed(1)}" height="${Math.abs(Y(it.v)-Y(0)).toFixed(1)}"${it.c?` style="fill:${it.c}"`:''}/><text class="ax" x="${(pl+i*bw+bw/2).toFixed(1)}" y="${H-8}" text-anchor="middle">${esc(it.k)}</text><text class="rl" x="${(pl+i*bw+bw/2).toFixed(1)}" y="${(it.v<0?Y(it.v)+12:Y(it.v)-4).toFixed(1)}" text-anchor="middle" fill="var(--text-primary)">${esc(it.lab)}</text>`).join('');
  const refs=(o.refs||[]).map(r=>`<line class="ref" x1="${pl}" x2="${W-pr}" y1="${Y(r.v).toFixed(1)}" y2="${Y(r.v).toFixed(1)}" stroke="${r.color}"/><text class="rl" x="${W-pr+3}" y="${(Y(r.v)+3).toFixed(1)}" fill="${r.color}">${esc(r.label)}</text>`).join('');
  const line=o.line?`<path d="${o.line.map((v,i)=>v==null?'':(i&&o.line[i-1]!=null?'L':'M')+(pl+i*bw+bw/2).toFixed(1)+','+Y(v).toFixed(1)).join('')}" fill="none" stroke="var(--chart-2)" stroke-width="1.6"/>`+o.line.map((v,i)=>v==null?'':`<circle cx="${(pl+i*bw+bw/2).toFixed(1)}" cy="${Y(v).toFixed(1)}" r="3" fill="var(--chart-2)"/>`).join(''):'';
  return `<svg class="nr-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.aria||'')}"><defs><pattern id="nr-hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="var(--signal-down)" opacity=".55"/><line x1="0" y1="0" x2="0" y2="6" stroke="var(--bg-surface)" stroke-width="2"/></pattern></defs><line class="grid" x1="${pl}" x2="${W-pr}" y1="${Y(0)}" y2="${Y(0)}"/>${b}${line}${refs}</svg>`}
function mod3(){
  const F=P.fingerprint, s4=F.btc_4state_annualized_returns, du=F.double_up_pulses, ai=F.ai_catalyst_half_life, pk=P.model_b.pulse, v=P.api.valuation;
  const frz=tag(L('部署包统计 · 截至 11-21','Bundle stats · to 11-21'));
  const c1=`<section class="nr-card"><h3>${L('BTC 四态下 NEAR 的历史年化','NEAR annualized return by BTC state')} ${frz}${info(L('同一个币，BTC 在收缩和扩张时表现差别很大。统计区间 2020-10 至 2026-11（2,230 天）。','Same token, very different tailwinds when BTC is shrinking vs expanding. 2020-10 to 2026-11.'))}</h3>
   ${bars([{k:L('收缩','Contraction'),v:s4.CONTRACTION.near_ann_return*100,lab:fpc(s4.CONTRACTION.near_ann_return*100)},{k:L('扩张','Expansion'),v:s4.EXPANSION.near_ann_return*100,lab:fpc(s4.EXPANSION.near_ann_return*100)}],{aria:'4-state returns'})}
   <p class="nr-note">${L(`收缩 ${s4.CONTRACTION.days} 天，最大回撤 ${fpc(s4.CONTRACTION.max_dd*100)}；扩张 ${s4.EXPANSION.days} 天，最佳滞后 ${s4.EXPANSION.best_lag_days} 天。当前上游状态：${STATE[P.model_b.btc_proxy_state]||'—'}。`,`Contraction ${s4.CONTRACTION.days}d (max DD ${fpc(s4.CONTRACTION.max_dd*100)}); expansion ${s4.EXPANSION.days}d. Current upstream: ${STATE[P.model_b.btc_proxy_state]||'—'}.`)}</p></section>`;
  const gw=[['4W',du.median_giveback_4w],['8W',du.median_giveback_8w],['12W',du.median_giveback_12w]];
  const c2=`<section class="nr-card"><h3>${L('历史翻倍脉冲与回吐','Past +100% pulses & giveback')} ${frz}${info(L('过去涨幅超 100% 的脉冲持续多久，之后 4 到 12 周回吐多少。','How long past +100% rallies lasted and how deeply they retraced over the next 4–12 weeks.'))}</h3>
   ${bars(gw.map(([k,x])=>({k:L('峰后 ','+')+k,v:-x*100,lab:'-'+(x*100).toFixed(1)+'%'})),{aria:'giveback',refs:[{v:pk.drawdown_pct,label:L('本次 ','now ')+fpc(pk.drawdown_pct,1),color:'var(--status-warn)'}]})}
   <p class="nr-note">${L(`共 ${du.count_gt_100pct} 次涨幅 >100% 的脉冲，中位涨幅 +${(du.median_gain_pct*100).toFixed(1)}%、中位持续 ${du.median_duration_weeks} 周；${du.completed_12w_count} 次已走完 12 周的里有 ${du.halved_within_12w_count} 次在 12 周内回吐一半以上。本次脉冲（08-11 $1.54 → 10-12 $6.00）峰后第 ${f2(pk.weeks_since_peak,1)} 周，较峰值 ${fpc(pk.drawdown_pct,1)}。`,`${du.count_gt_100pct} pulses >100% (median +${(du.median_gain_pct*100).toFixed(1)}%, ${du.median_duration_weeks} weeks); ${du.halved_within_12w_count} of ${du.completed_12w_count} completed ones halved within 12 weeks. Current: week ${f2(pk.weeks_since_peak,1)} after the 10-12 peak, ${fpc(pk.drawdown_pct,1)}.`)}</p></section>`;
  const sp=SLP==null?(nz(v.p0_usd)?Math.min(6,Math.max(0.8,v.p0_usd)):2.3):SLP;
  const c3=`<section class="nr-card"><h3>${L('假设价格下的模型比值','Model ratios at a hypothetical price')} ${info(L('拖到任意假设价格，看固定 2029 情景假设下的模型比值。只是算术，不是预测。','Drag to any hypothetical price to inspect model ratios under fixed 2029 assumptions. Hypothetical math only, not a forecast.'))}</h3>
   <input type="range" class="nr-sl" id="nr-sl" min="0.8" max="6" step="0.01" value="${sp}" aria-label="${L('假设价格','Hypothetical price')}"><div id="nr-sim">${sim(sp)}</div></section>`;
  const it=P.intents, q=(it.quarterly_revenue||[]).filter(x=>x.quarter>='2026-Q1'), bq=it.baseline_quarterly||[];
  const qItems=q.length?q.map(x=>({k:x.quarter.slice(5)+(x.days<89?'*':''),v:x.sum_usd/1e6,lab:'$'+(x.sum_usd/1e6).toFixed(2)+'M'})):bq.map(x=>({k:x.quarter.slice(5,7)+(x.complete?'':'*'),v:x.gross_profit/1e6,lab:'$'+(x.gross_profit/1e6).toFixed(2)+'M'}));
  const r=it.rolling_90d_revenue;
  const c4t=[['rev',L('Intents 收入','Intents revenue')],['ai',L('AI 催化半衰期','AI catalyst half-life')],['path',L('路径风险','Path risk')]].map(([k,t])=>`<button type="button" data-c4="${k}" class="${C4===k?'on':''}">${t}</button>`).join('');
  let c4b='';
  if(C4==='rev')c4b=bars(qItems,{aria:'Intents quarterly',refs:[{v:3.75,label:'R1 $3.75M',color:'var(--status-warn)'}]})+
    `<ul class="nr-sub" style="margin:6px 0 0;padding-left:18px"><li>${L('滚动 90 日净收入年化','Rolling 90D net revenue, annualized')}：<b class="num">${r?fm(r.annualized_usd):'—'}</b>${r?` <span>（${r.from} – ${r.to}）</span>`:''} ${r&&r.annualized_usd>=15e6?tag(L('高于 $15M R1 线','above $15M R1'),'ok'):r?tag(L('低于 $15M R1 线','below $15M R1'),'warn'):''} ${staleTag(it.stale,it.asof)}</li>
     <li>${L('30 日捕获率（收入 / 手续费）','30D capture (revenue / fees)')}：<b class="num">${nz(P.api.signals.N1.capture_rate_30d)?(P.api.signals.N1.capture_rate_30d*100).toFixed(1)+'%':'—'}</b></li>
     <li>${L('SwapKit 集中度：约 35% 成交量贡献约 61% 手续费（审计快照）','SwapKit concentration: ~35% of volume, ~61% of fees (audit snapshot)')}</li>
     <li>${L('* = 未收完的季度；柱 = DefiLlama 逐日收入按季加总；虚线 = R1 年化 $15M 折成季度 $3.75M','* = partial quarter; bars = DefiLlama daily revenue by quarter; dashed = R1 $15M/yr = $3.75M/qtr')}</li></ul>`;
  else if(C4==='ai')c4b=bars([{k:'GTC 2024',v:ai.gtc_2024_runup_excess_vs_btc*100,lab:fpc(ai.gtc_2024_runup_excess_vs_btc*100,1)},{k:'GTC 2026',v:ai.gtc_2026_runup_excess_vs_btc*100,lab:fpc(ai.gtc_2026_runup_excess_vs_btc*100,1)}],{aria:'AI half-life'})+
    `<p class="nr-note">${L(`大会前相对 BTC 的超额涨幅；中位半衰期 ${ai.median_half_life_days} 天。TAO 单周涨超 30% 的 ${ai.tao_up_gt_30pct_week_samples} 周里，NEAR 跑赢 TAO ${ai.near_outperform_tao_count} 次。`,`Run-up excess vs BTC before the conference; median half-life ${ai.median_half_life_days} days. In ${ai.tao_up_gt_30pct_week_samples} weeks when TAO rose >30%, NEAR beat TAO ${ai.near_outperform_tao_count} times.`)} ${frz}</p>`;
  else c4b=bars([{k:'-40%',v:71.93,lab:'71.9%'},{k:'-55%',v:56.32,lab:'56.3%'},{k:'-70%',v:38.31,lab:'38.3%'}],{aria:'path risk'})+
    `<p class="nr-note">${L('127 周区块自助抽样（1 万次）里，从入场价出发触及 −40% / −55% / −70% 的比例。审计参考入场价 $2.65（V1，部署包），尚未按实时 P₀ 重算。历史熊市周下影线 p90 / p95 = 12.09% / 14.44%。','Share of 10,000 block-bootstrap 127-week paths that touch −40% / −55% / −70% from entry. Audit reference entry $2.65 (V1); not yet recomputed from live P₀. Bear-week lower wick p90 / p95 = 12.09% / 14.44%.')} ${frz}</p>`;
  const c4=`<section class="nr-card"><h3>${L('NEAR Intents 季度收入与 R1 底线','NEAR Intents quarterly revenue vs R1 floor')} ${info(L('DefiLlama 逐日净收入（持有人回购口径）按季加总，对照冻结的 R1 年化 $15M 底线。','DefiLlama daily net revenue by quarter vs the frozen $15M/yr R1 floor.'))}</h3><div class="nr-tabs">${c4t}</div>${c4b}</section>`;
  return `<div class="nr-layer"><b>${L('统计图','Statistics')}</b><span class="nr-sub">${L('每张卡的 ⓘ 有白话说明','Each card has a plain-language ⓘ')}</span></div><div class="nr-g4">${c1}${c2}${c3}${c4}</div>`}
function sim(p){
  const sc=P.api.valuation.scenarios_2029_04, ev=sc.reduce((s,x)=>s+x.prob*x.target_usd,0), W=3.63, T=(levels(P.api.valuation)||{}).stress_floor||0.95;
  const fa=(P.anchor_ev!=null)?P.anchor_ev:1.3165;
  const o=p>T?(W-p)/(p-T):null, prem=Math.max(0,1-fa/p);
  return `<div class="nr-kpis"><div><div class="nr-sub">${L('假设价格','Hypothetical price')}</div><div class="nr-big num">$${p.toFixed(2)}</div></div><div><div class="nr-sub">EV / P</div><div class="nr-big num">${(ev/p).toFixed(2)}x</div><div class="nr-sub">${ev/p>=2?tag('≥ 2.0x','ok'):tag('< 2.0x','warn')}</div></div>
   <div><div class="nr-sub">${L('弱牛对压力底','Weak bull vs stress floor')}</div><div class="nr-big num">${o==null?'—':o.toFixed(2)+' : 1'}</div><div class="nr-sub">${o!=null&&o>=3?tag(L('达到 3:1','meets 3:1'),'ok'):tag(L('低于 3:1','below 3:1'),'warn')}</div></div>
   <div><div class="nr-sub">${L('非现金流叙事溢价占比','Narrative premium share')}</div><div class="nr-big num">${(prem*100).toFixed(1)}%</div><div class="nr-sub">${L('按情景加权基本面锚 $','vs weighted fundamental anchor $')}${fa.toFixed(2)}</div></div></div>
   <p class="nr-note">${L('基准情景中约 76.4% 的目标估值来自非现金流叙事溢价。','In the base case about 76.4% of the target value comes from non-cash-flow narrative premium.')}</p>`}

/* ---------- 模块 4：两层证据台账（默认折叠） ---------- */
function mod4(){
  const g=P.ledger, it=g.near_intents_defillama, nrr=g.bitwise_nrr_etf, sv=g.svrn_inc_dat, ai=g.near_ai_security_incident, hs=g.hsp_029_inflation, gv=P.governance, v=P.api.valuation, y=P.api.yields.by_year, u=P.upstream||{}, n6=P.api.signals.N6;
  const row=(a,b,c)=>`<tr><td>${a}</td><td>${b}</td><td>${c}</td></tr>`;
  const T3=rows=>`<div class="nr-scroll"><table class="nr-t"><thead><tr><th>${L('规则','Rule')}</th><th>${L('已执行','Executed')}</th><th>${L('未知 / 有争议','Unknown / contested')}</th></tr></thead><tbody>${rows}</tbody></table></div>`;
  const yt=`<table class="nr-t"><thead><tr><th>${L('相对全网供给的份额年变化','Annual change in network-supply share')}</th>${['2027','2028','2029'].map(k=>`<th class="num">${k}</th>`).join('')}</tr></thead><tbody>${[['unstaked',L('不质押','Unstaked')],['native_5pct',L('原生质押（5% 佣金）','Native stake (5% commission)')],['lst_overlay_5pct',L('流动性质押叠加','LST overlay')],['etf_nrr_9952',L('Bitwise NRR（99.52% 质押）','Bitwise NRR (99.52% staked)')]].map(([k,n])=>`<tr><td>${n}</td>${['2027','2028','2029'].map(yr=>`<td class="num">${fpc(y[yr][k+'_share_chg_pct'])}</td>`).join('')}</tr>`).join('')}<tr><td>${L('NRR 每份额 NEAR 数增长（未扣全网稀释）','NRR per-share NEAR growth (before dilution)')}</td>${['2027','2028','2029'].map(yr=>`<td class="num">${fpc(y[yr].etf_nrr_per_share_near_growth_pct)}</td>`).join('')}</tr></tbody></table>`;
  const D={
   D0:T3(row(L('只读宏观仪表盘 L1 档位，本页不重算、不覆盖','Read-only macro L1 regime; never recomputed here'),esc(u.label||'—')+(u.data_freshness?` · ${tfmt(u.data_freshness)}`:''),L('宏观站没有 OVERHEAT 档，四态里这一档暂不出现','The macro site has no OVERHEAT state'))),
   D1:T3(row(L(`HSP-029：24 个月内把年发行上限从 2.5% 降到 1.6%；${hs.vote_passed_date} 投票通过，${hs.ratified_date} 否决窗口无异议关闭`,`HSP-029: cap annual issuance 2.5% → 1.6% over 24 months; vote ${hs.vote_passed_date}, ratified ${hs.ratified_date}`),L(`9 月实测发行率 ${(hs.measured_sep_2026_rate*100).toFixed(2)}%；HSP-027（07-06 通过，协议 v87）100% Gas 销毁已生效，年化约占供给 ${(P.api.supply.gas_burn_rate_annual*100).toFixed(3)}%`,`Measured Sep rate ${(hs.measured_sep_2026_rate*100).toFixed(2)}%; HSP-027 100% gas burn live (~${(P.api.supply.gas_burn_rate_annual*100).toFixed(3)}% of supply/yr)`),L('90 天宽限期内验证者升级进度；约 24 / 405 个池子低于自持成本线（多为极小质押）','Validator upgrade progress during the 90-day grace; ~24 / 405 pools below self-sustaining cost'))+
     `<tr><td colspan="3">${yt}<div class="nr-sub">${L('原生质押是在本口径下相对全网供给份额变化为正的持有形态（需承担约 48 小时解质押时滞与验证者风险）。','Native staking is the holding form whose network-supply share grows under this basis (with ~48h unbonding lag and validator risk).')}</div></td></tr>`)+`<div class="nr-sub">${hs.source_urls.map(SRC).join(' · ')} · as_of ${hs.ratified_date}</div>`,
   D2:T3(row(L('R1 门禁 = Intents 滚动 90 日年化净收入 ≥ $15M','R1 gate = rolling 90D annualized net revenue ≥ $15M'),L(`滚动 90 日年化 ${P.intents.rolling_90d_revenue?fm(P.intents.rolling_90d_revenue.annualized_usd):'—'}（DefiLlama 实时）；Q1–Q4 季表：${(it.quarterly_usd||[]).map(q=>q.quarter.slice(5,7)+' '+fm(q.gross_profit)).join(' / ')}（部署包 12-17）`,`Rolling 90D annualized ${P.intents.rolling_90d_revenue?fm(P.intents.rolling_90d_revenue.annualized_usd):'—'} (live); quarterly ${(it.quarterly_usd||[]).map(q=>q.quarter.slice(5,7)+' '+fm(q.gross_profit)).join(' / ')}`),L('回购地址 buybacks.multisignature.near 是多签托管还是永久销毁，待链上核验；SwapKit 约 35% 成交量贡献约 61% 手续费','Buyback multisig vs permanent burn unverified; SwapKit ~35% of volume / ~61% of fees'))+
     row(L('跨链事件 R4 红线 = 单次损失 > $10M','R4 red line = single loss > $10M'),L('10-01 BSC Omni Bridge 逻辑漏洞损失 $3.8M；10-03 48 小时通牒后全额追回；11 条网络暂停约 12 小时后修复恢复','10-01 BSC Omni Bridge $3.8M; fully recovered 10-03; ~12h pause on 11 networks'),L(`Intents 30 日跨链量 $4.835B 与 LayerZero 约 $11.1B 口径不同：前者是结算 / 兑换层，后者是消息层`,`Intents $4.835B 30D volume vs LayerZero ~$11.1B: settlement/swap layer vs messaging layer`)))+`<div class="nr-sub">${SRC(it.source_url)} · ${(it.security_incident_2026_10_01.source_urls||[]).slice(1).map(SRC).join(' · ')} · as_of ${it.as_of}</div>`,
   D3:T3(row(L('Bitwise NRR：管理费 0.75%；约 33% 的质押奖励用于覆盖 Attestant（Bitwise 关联方）、Coinbase Custody Trust Co. 与 Bitwise 分享的质押相关费用','Bitwise NRR: 0.75% sponsor fee; ~33% of staking rewards cover staking fees shared by Attestant (Bitwise affiliate), Coinbase Custody Trust Co. and Bitwise'),L(`持币 ${(nrr.near_in_trust/1e6).toFixed(2)}M NEAR（${nrr.holdings_as_of}）；质押 ${(nrr.current_pct_staked*100).toFixed(2)}%（${nrr.staking_as_of}）；NAV $${nrr.nav_usd}、AUM ${fm(nrr.aum_usd)}（${nrr.product_details_as_of}）`,`${(nrr.near_in_trust/1e6).toFixed(2)}M NEAR (${nrr.holdings_as_of}); ${(nrr.current_pct_staked*100).toFixed(2)}% staked (${nrr.staking_as_of}); NAV $${nrr.nav_usd}, AUM ${fm(nrr.aum_usd)} (${nrr.product_details_as_of})`),L('相对全网供给的份额变化（2027–2029 约 +0.04% 到 −0.18%/年）和每份额 NEAR 数增长（为正）是两回事；协议层约 48 小时解质押与 ETF 二级市场交易、AP 申赎结算是两回事','Network-share change vs per-share NEAR growth are different; protocol ~48h unbonding is separate from ETF trading and AP settlement'))+
     row(L('SVRN, Inc.（原 OceanPal Inc.；SovereignAI 子公司）','SVRN, Inc. (formerly OceanPal Inc.; SovereignAI subsidiary)'),L(`${sv.delisting_notice_date} 收到退市通知；${sv.hearing_update_date} 获 Nasdaq 听证小组延期，股票继续交易；预计在 2025 年报中把 C / D 系列优先股重分类为临时权益（前期数调整，可能需要追溯重述）`,`Delisting notice ${sv.delisting_notice_date}; extended stay granted ${sv.hearing_update_date}; Series C/D preferred to be reclassified as temporary equity (may need restatement)`),L('在 2025 Form 20-F 提交前，相关财务数据尚未经年度审计确认；退市风险 ≠ 自动强制卖出 NEAR','Until the 2025 Form 20-F is filed, financials are not audit-confirmed; delisting risk ≠ forced NEAR liquidation')))+`<div class="nr-sub">${SRC(nrr.source_url)} · ${SRC(sv.source_url)}</div>`,
   D4:T3(row(L('V2.1 门禁 = EV/P₀ ≥ 2.0x 且 弱牛对尾部 ≥ 3:1（CONDITIONS_MET，沿用模型原口径，不再做首屏价格线）。首屏的价格轴已改为 core-unified-1.1：赔率分母 = 压力底，尾部情景不再做分母；旧 3:1 复审线已停用。','V2.1 gate = EV/P₀ ≥ 2.0x and weak-bull/tail ≥ 3:1 (CONDITIONS_MET, kept as the model-A gate only). The front-page ladder now follows core-unified-1.1: odds denominator = stress floor; the old 3:1 review line is retired.'),L(`现价 ${fpx(v.p0_usd)}：EV/P₀ ${f2(v.ev_multiple)}x、弱牛对尾部 ${nz(v.odds.weak_bull_vs_tail)?f2(v.odds.weak_bull_vs_tail):'—'} : 1；11-21 审计价 $2.893：EV/P₀ ${f2(v.audit_2026_11_21.ev_multiple)}x`,`At ${fpx(v.p0_usd)}: EV/P₀ ${f2(v.ev_multiple)}x, odds ${nz(v.odds.weak_bull_vs_tail)?f2(v.odds.weak_bull_vs_tail):'—'} : 1; audit $2.893: ${f2(v.audit_2026_11_21.ev_multiple)}x`),L('情景概率是模型假设；基准情景只压 2bps 费率 → $50M 收入（$1.27），费率 + AI 双压 → $37M（$0.94）','Probabilities are assumptions; base stress 2bps → $50M ($1.27), dual stress → $37M ($0.94)'))+
     `<tr><td colspan="3"><p class="nr-note"><b>${L('情景锚 = 2029-04 某种世界状态下的模型价格，不是挂单价。','Scenario anchor = model price in one 2029-04 world state, not an order price.')}</b>${L(' 隐含份额 = 折价前情景价 × 2029 供给 ÷ 当时加密总市值，与 11-20 份额对比。',' Implied share = pre-haircut price × 2029 supply ÷ total crypto market cap, vs the 11-20 share.')}</p><table class="nr-t"><thead><tr><th>${L('2029-04 情景','2029-04 scenario')}</th><th class="num">${L('目标','Target')}</th><th class="num">${L('概率','Prob.')}</th><th>${L('收入桥','Revenue bridge')}</th><th class="num">${L('非现金流溢价','Non-CF premium')}</th></tr></thead><tbody>${v.scenarios_2029_04.map(s=>`<tr><td>${esc(s.label)}</td><td class="num">$${s.target_usd.toFixed(2)}</td><td class="num">${Math.round(s.prob*100)}%</td><td class="nr-sub">${esc(s.revenue_bridge_2029)}</td><td class="num">${nz(s.non_cf_premium_share)?(s.non_cf_premium_share*100).toFixed(1)+'%':'—'}</td></tr>`).join('')}</tbody></table></td></tr>`),
   D5:T3(row(L('R4：实体级中本聪 < 8 或前 5 名 > 50% 触红；MPC 门限','R4: entity Nakamoto < 8 or top-5 > 50% → red; MPC threshold'),L(`实体级中本聪 ${gv.entity_clustered_nakamoto}（区块 #${gv.snapshot_block.toLocaleString()}，合并 Figment 两节点）；账户级实时 ${n6.account_level_nakamoto??'—'}、活跃验证者 ${n6.active_validators??'—'}；MPC ${gv.mpc_threshold}（${gv.mpc_contract}）`,`Entity Nakamoto ${gv.entity_clustered_nakamoto} (block #${gv.snapshot_block.toLocaleString()}); live account-level ${n6.account_level_nakamoto??'—'}, validators ${n6.active_validators??'—'}; MPC ${gv.mpc_threshold}`),L('实体合并是人工口径，RPC 只能给账户级','Entity clustering is manual; RPC gives account level only'))+
     row(L('NEAR AI 安全事件','NEAR AI security incident'),L(`${ai.attack_date} 攻击者利用机密推理运行时里的 SGLang 远程代码执行漏洞，传输中的机密模式请求可能被观察到；官方称 TEE 硬件隔离边界本身未被攻破。${ai.initial_disclosure_date} 首次披露，${ai.servers_shutdown_date} 关停服务器，${ai.latest_update_date} 更新：两台托管旧版 IronClaw 代理的服务器自 11-08 起遭未授权访问`,`${ai.attack_date}: SGLang RCE in the confidential inference runtime; in-flight confidential-mode requests may have been observable; officially the TEE boundary was not breached. Reported ${ai.initial_disclosure_date}, servers shut ${ai.servers_shutdown_date}, update ${ai.latest_update_date}: two servers hosting older IronClaw agents accessed since 11-08`),L('第三方审计报告：unknown（未公开）','Third-party audit report: unknown (not published)')))+`<div class="nr-sub">${SRC(ai.source_url)}</div>`};
  const sum=d=>d.id==='D4'?L(`现价 ${fpx(v.p0_usd)} 时 EV/P₀ ${f2(v.ev_multiple)}x，弱牛对尾部 ${nz(v.odds.weak_bull_vs_tail)?f2(v.odds.weak_bull_vs_tail):'—'} : 1`,`EV/P₀ ${f2(v.ev_multiple)}x at ${fpx(v.p0_usd)}; odds ${nz(v.odds.weak_bull_vs_tail)?f2(v.odds.weak_bull_vs_tail):'—'} : 1`):(EN?d.summary:DZ[d.id][1]);
  const coi=P.coi||null;
  return `<div class="nr-layer"><b>${L('证据台账','Evidence ledger')}</b><span class="nr-sub">${L('点维度展开：规则 / 已执行 / 未知或有争议，带来源与 as_of','Open a dimension: rule / executed / unknown, with sources and as_of')}</span></div>
   ${P.dims.map(d=>`<details class="nr-fold" id="dr-${d.id}"${OPEN===d.id?' open':''}><summary><b>${d.id} ${esc(EN?d.label:DZ[d.id][0])}</b> <span class="nr-tag">${esc(d.grade)}</span> <span class="nr-sub">${esc(sum(d))}</span></summary>${D[d.id]}</details>`).join('')}
   <div class="nr-disc"><b>${L('利益冲突披露','Conflict of interest')}</b>：${coi?esc(coi):L('待站长按实填写（是否持有 NEAR / NRR / SVRN 相关证券，是否与 NEAR 基金会、Bitwise、SVRN, Inc. 有付费研究或商业合作）。','Pending: to be filled in by the site owner before publication.')}<br>
   <b>${L('情景声明','Scenario disclaimer')}</b>：${L('所有情景价格、年化数字和赔率比都是明示假设下的模型输出，只为研究透明，不是价格预测、投资建议、招揽或交易指令。','Scenario prices are model assumptions, not price forecasts or investment advice. All annualized metrics and odds ratios are hypothetical outputs of stated assumptions for research transparency only.')}<br>
   ${L('快照 ','Snapshot ')}${tfmt(P.generated_at_utc)} · schema ${esc(P.schema_version)} · API：${['supply','yields','valuation','signals','red-team','microstructure'].map(k=>`<a href="/api/near/${k}">${k}</a>`).join(' · ')}${(P.errors||[]).length?` · ${tag(L('部分数据源本次读取失败，已沿用上次有效值','some sources failed; last valid values kept'),'stale')}`:''}</div>`}

function render(){root.innerHTML=head()+mod1()+mod2()+mod3()+mod4()}
root.addEventListener('click',e=>{
  const v=e.target.closest('[data-view]');if(v){VIEW=v.dataset.view;render();return}
  const w=e.target.closest('[data-win]');if(w){WIN=w.dataset.win;render();return}
  const f=e.target.closest('[data-fx]');if(f){FX=f.dataset.fx;render();return}
  const c=e.target.closest('[data-c4]');if(c){C4=c.dataset.c4;render();return}
  const r=e.target.closest('[data-r]');if(r){OPEN=OPEN===r.dataset.r?null:r.dataset.r;render();return}
  const d=e.target.closest('[data-d]');if(d){OPEN=d.dataset.d;render();const el=document.getElementById('dr-'+OPEN);if(el){el.open=true;el.scrollIntoView({behavior:'smooth',block:'start'})}return}
  hover(e)});
root.addEventListener('mousemove',hover);
root.addEventListener('input',e=>{if(e.target.id==='nr-sl'){SLP=parseFloat(e.target.value);document.getElementById('nr-sim').innerHTML=sim(SLP)}});
fetch(root.dataset.src+'?v='+(root.dataset.v||'')).then(r=>r.json()).then(j=>{P=j;
  render()}).catch(()=>{root.insertAdjacentHTML('beforeend',`<div class="nr-sub">${L('实时数据加载失败，以上为页面生成时的读数。','Live data failed to load; figures above are from page build time.')}</div>`)});
})();
