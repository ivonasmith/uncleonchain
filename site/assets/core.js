/* 核心选币观测台（/core/）：大叔 2026-11-14 交付的原型 obs.html 拆过来，取数改读 /data/core/*.json，颜色改站点变量，加中英文。
   规则判定 / 评分全部【假设】，只做条件检查与风险提示，不是买卖建议。数据由 core/core_daily.py 每天生成。 */
(function(){
'use strict';
const root=document.getElementById('core'); if(!root)return;
const EN=(document.documentElement.lang||'').startsWith('en');
const L=(zh,en)=>EN?en:zh;
const $=s=>root.querySelector(s);
const nz=x=>x!==null&&x!==undefined&&!Number.isNaN(x);
const esc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const fmtU=(x,d=2)=>!nz(x)?'—':(Math.abs(x)>=1e9?(x/1e9).toFixed(d)+'B':Math.abs(x)>=1e6?(x/1e6).toFixed(d)+'M':Math.abs(x)>=1e3?(x/1e3).toFixed(1)+'K':x.toFixed(2));
const fmtP=(x,d=1)=>!nz(x)?'—':((x>0?'+':'')+x.toFixed(d)+'%');
const cls=x=>!nz(x)?'':(x>0?'pos':x<0?'neg':'');
const fmtPx=x=>!nz(x)?'—':(x>=100?x.toFixed(2):x>=1?x.toFixed(3):x>=0.01?x.toFixed(4):x.toPrecision(3));
const fmtX=x=>!nz(x)?'—':(x>=1000?Math.round(x)+'x':x.toFixed(1)+'x');
const stat=(k,t)=>`<span class="st ${k}"><i>${{good:'✓',warn:'!',serious:'!',crit:'✕',na:'?'}[k]}</i><span>${t}</span></span>`;
const TREND_EN={'多头排列（MA20、MA50 上方）':'Uptrend (above MA20 & MA50)','修复中（站上 MA20、MA50，均线未金叉）':'Repairing (above MA20 & MA50, no golden cross yet)',
 '趋势已破（MA20、MA50 下方）':'Trend broken (below MA20 & MA50)','回调（跌破 MA20，守在 MA50 上方）':'Pullback (below MA20, above MA50)','反弹（站上 MA20，仍在 MA50 下方）':'Bounce (above MA20, below MA50)','历史不足':'Not enough history'};
const trend=t=>EN?(TREND_EN[t]||t):t;
const TIER={T1:L('T1 已执行回购 / 销毁','T1 buyback / burn live'),T2:L('T2 有机制 / 口径待核','T2 mechanism, to verify'),T3:L('T3 计划 / 治理中','T3 planned / in governance'),W:L('观察（叙事 / 赛道）','Watch (narrative / sector)')};
const src=root.dataset.src, sdir=root.dataset.series, hsrc=root.dataset.hist, HOME=root.dataset.home||'';
let D,C,SYMS,MAN,GT,HIST=null,VER='';
const BUILT=(root.dataset.built||'').split(',').filter(Boolean);   // 已建决策台的币（leaders_config 白名单）
const ldTag=s=>BUILT.includes(s)?` <a class="tg core-ld-tag" href="${HOME}#leaders/${esc(s)}" title="${L('核心标的决策台','Core-asset desk')}">🟢 ${L('已建决策台','Desk built')}</a>`:'';


/* ---------- 规则说明（大白话，11-14 大叔要求：读者看得懂、自己隔久了也记得住） ---------- */
const WHY={
 g1:L('BTC 在大周期的哪个阶段（本站宏观页 L2 状态机）。只有「熊底区」或「熊末→牛初」才算过：历史上这两个阶段之后一年大多是涨的；牛市后段、熊市中段不新开埋伏仓。',
      'Where BTC sits in the big cycle (L2 state machine on the Macro page). Passes only in the bear-bottom zone or late bear → early bull, which historically led to mostly positive years; no new ambush positions late in a bull or mid-bear.'),
 g2:L('BTC 收盘要在本轮最低收盘上方。跌破说明“底部已过”的判断失效。','BTC must close above this cycle’s lowest close. A break invalidates the “bottom is in” view.'),
 g3:L('美联储净流动性（资产 − 财政部账户 − 逆回购）13 周跌超 2.72% 且美元同时走强才触发。触发说明市场上的钱在变少、美元在走强；扩张时这条不起作用，不算顺风。','Fed net liquidity (assets − TGA − RRP) down more than 2.72% over 13 weeks with a stronger dollar. When tripped, money is draining while the dollar strengthens; expansion does not count as a tailwind.'),
 R1:L('《核心选币方法论》第 4 层「选币」（§5）：每个候选在建仓前要回答六个问题——① 一句话价值；② 商业竞争（要写反向逻辑）；③ 价值捕获；④ 筹码（解锁、集中持仓、回购）；⑤ 驱动类型与阶段（1a / 1b / 1c、T0 / T1 / T2）；⑥ 注意力与认知差。答案按“选币卡片”格式写（见单币页）。六问都有答案才算过。',
      'Method layer 4 (§5): six questions before any entry — one-line value; competition (with the bear case); value capture; supply (unlocks, concentration, buybacks); driver type and stage (1a/1b/1c, T0/T1/T2); attention and perception gap. Written as a pick card (see the asset page).'),
 R2:L('未来 30 天的解锁 / 增发不能超过流通量的 5%。大额解锁 = 一次性新增卖压，常常在解锁前后压住价格。','Unlocks / emissions over the next 30 days must stay below 5% of float: a large unlock is a one-off wave of new supply.'),
 R3:L('过去 30 天价格涨幅减去协议收入环比，差距超过 30 个百分点就算“价格跑在收入前面”：涨的是预期不是业绩（HYPE 从 2026-03 起就是这样）。','If the 30-day price change exceeds the 30-day revenue change by more than 30 points, price is running ahead of the business (HYPE since March 2026).'),
 R4:L('回测过：点火前 30 / 60 天相对 BTC 最强的那批币，之后并没有跑赢等权篮子（17 个窗口、56 个币）。所以这里不因为“最近涨得好”加分，技术形态只展示。','Backtested: the coins strongest vs BTC 30/60 days before ignition did not beat the equal-weight basket (17 windows, 56 coins), so recent strength earns nothing here.'),
 R6:L('发射台类（渠道 B，如 PUMP）的价值来自平台手续费：平台收入 7 日均要高于 30 日均（在回升）才算过。','Launchpad tokens (channel B, e.g. PUMP) live on platform fees: the 7-day revenue average must be above the 30-day average.')
};
const MOD_WHY={
 R:L('收入在变多还是变少：最近 7 天日均对 30 天日均、最近 30 天对前 30 天，取更差的那个。（原型阈值，已停用：≥ +10% 3 分，≥ −10% 2，≥ −30% 1，更差 0。）','Is revenue growing: worse of 7-day vs 30-day average and last 30 vs prior 30 days. ≥+10% → 3, ≥−10% → 2, ≥−30% → 1, else 0.'),
 C:L('协议赚的钱有多少真正到了持币人手里（回购、销毁、分红）：持有人收入 ÷ 协议收入。（原型阈值，已停用：≥ 50% 3，≥ 20% 2，> 0 1，0 0。）','How much of revenue reaches holders (buyback / burn / dividends): holder revenue ÷ revenue. ≥50% → 3, ≥20% → 2, >0 → 1, 0 → 0.'),
 V:L('贵不贵：市值 ÷ 年化持有人收入（类似市盈率）。（原型阈值，已停用：< 15 倍 3，< 30 2，< 60 1，更贵 0。）','Valuation: market cap ÷ annualised holder revenue (a P/E). <15× → 3, <30× → 2, <60× → 1, else 0.'),
 D:L('价格和收入谁跑得快：收入 30 天环比 − 价格 30 天涨跌。（原型阈值，已停用：收入领先 ≥ 20pp 3，±20 之间 2，价格领先 20–50 1，更多 0。）','Price vs revenue: revenue 30-day change minus price 30-day change. ≥+20pp → 3, within ±20 → 2, −20 to −50 → 1, worse → 0.'),
 B:L('业务量在变多还是变少（DEX 成交额或 TVL），阈值同 R。','Is activity (DEX volume or TVL) growing; same bands as R.'),
 S:L('未来 30 天解锁占流通量：（原型阈值，已停用：< 0.5% 3，< 2% 2，< 5% 1，更多 0。）只有人工登记过解锁的币有读数。','30-day unlock as % of float: <0.5% → 3, <2% → 2, <5% → 1, else 0. Only where unlocks are logged.')
};
const BT_LAB={'已验证·方向':L('回测：方向有效','Backtest: works (direction)'),'已证伪':L('回测：已证伪','Backtest: falsified'),'未通过':L('回测：未通过','Backtest: not significant'),'样本不足':L('回测：样本不足','Backtest: too few samples')};
const btTag=k=>{const b=BT&&BT.modules&&BT.modules[k];if(!b)return `<span class="tg">${L('未检验','untested')}</span>`;const v=b.verdict;return `<span class="tg ${v==='已验证·方向'?'pool':''}" style="${v==='已证伪'?'border-style:dotted;color:var(--text-muted);text-decoration:line-through':''}">${BT_LAB[v]||esc(v)}</span>`};
let BT=null, ROT=null, UNIV=null, MECH=null, BB=null;
/* 每条规则的证据等级（11-14 大叔：没验证的不能拿来判定）。HARD = 进判定；其余只作提示。 */
const GRADE={g1:['已验证',L('L2 状态机历史回放：熊末→牛初之后一年中位 +152%、92% 为正；熊底区 +68%、91% 为正（《BTC周期层L2研究》§7）','L2 replay: late bear → early bull led to +152% median 1y, 92% positive')],
 g2:['已验证',L('同一套 L2 状态机：收盘跌破本轮最低点就退回熊市','Same L2 state machine: a close below the cycle low means back to bear')],
 g3:['已验证·方向',L('净流动性 × 美元方向在三个年代一致，2024 年 ETF 之后幅度减弱，规格要求 2026 年底复核','Direction consistent across three decades; weaker after the 2024 ETFs; review due end-2026')],
 R1:['流程',L('建仓前要写完的检查单，本身不是预测，不需要回测','A pre-entry checklist, not a forecast')],
 R2:['假设',L('“30 天解锁 ≥ 5% 流通量”这条线没有检验过','The 5% unlock line has never been tested')],
 R3:['回测未通过',L('同一思路的 D 模块（收入环比 − 价格涨跌）回测 IC ≈ 0，分不出之后谁跑得好','The same idea (module D) showed no edge in the backtest')],
 R4:['已验证',L('17 个 BTC 急拉窗口、56 个币：点火前相对 BTC 最强的那批之后没有跑赢篮子','17 rallies, 56 coins: strongest vs BTC before ignition did not beat the basket')],
 R6:['假设',L('“平台收入 7 日均高于 30 日均”没有检验过','Never tested')]};
const HARD=new Set(['g1','g2','g3','R1','R4']);
const gradeTag=w=>{const g=GRADE[w];if(!g)return '';const ok=HARD.has(w);return `<span class="tg ${ok?'pool':''}" title="${esc(g[1])}" style="${g[0]==='回测未通过'?'border-style:dotted;color:var(--text-muted);text-decoration:line-through':''}">${esc(EN?({'已验证':'verified','已验证·方向':'verified · direction','流程':'process','假设':'hypothesis','回测未通过':'failed backtest'}[g[0]]):g[0])}${ok?'':L(' · 仅提示',' · info only')}</span>`};

/* ---------- 规则判定（原型同一套，闸门 1 / 3 改读本站 L2 与 L1 数据） ---------- */
function gates(){
  const r=[]; const g=GT||{};
  if(g.l2&&g.l2.code)r.push({w:'g1',id:L('闸门1','Gate 1'),t:L('L2 周期在熊底区或熊末→牛初','L2 cycle in bear-bottom zone or late bear → early bull'),k:g.l2.ok?'good':'crit',x:`${EN?g.l2.name_en:g.l2.name_zh}（${L('自','since')} ${g.l2.since}）`});
  else r.push({w:'g1',id:L('闸门1','Gate 1'),t:L('L2 周期在熊底区或熊末→牛初','L2 cycle state'),k:'na',x:L('L2 数据未取到','L2 data missing')});
  const fl=(MAN&&MAN.btc_floor)||58525, ok=D.btc.last>fl;
  r.push({w:'g2',id:L('闸门2','Gate 2'),t:L(`BTC 收盘 > ${fl.toLocaleString()}（本轮最低收盘）`,`BTC close > ${fl.toLocaleString()} (cycle-low close)`),k:ok?'good':'crit',x:`BTC ${Math.round(D.btc.last).toLocaleString()}（${D.btc.date}）`});
  if(g.liq&&nz(g.liq.netliq))r.push({w:'g3',id:L('闸门3','Gate 3'),t:L('净流动性闸门未触发','Net-liquidity gate not tripped'),k:g.liq.tripped?'serious':'good',
    x:L(`净流动性 13 周 ${fmtP(g.liq.netliq,2)}（${g.liq.asof}）；美元 13 周 ${fmtP(g.liq.usd,2)}。≤ −2.72% 且美元走强才触发`,`Net liquidity 13w ${fmtP(g.liq.netliq,2)} (${g.liq.asof}); dollar 13w ${fmtP(g.liq.usd,2)}. Trips only at ≤ −2.72% with a stronger dollar`)});
  else r.push({w:'g3',id:L('闸门3','Gate 3'),t:L('净流动性闸门','Net-liquidity gate'),k:'na',x:L('未取到','missing')});
  return r;
}
function checks(c){
  const r=gates(); const fr=c.fees.revenue, pr=c.price, u=c.unlock;
  {const card=(MAN.cards||{})[c.sym]||{}, need=['one','moat','bear','capture','supply','driver','attention'], miss=need.filter(k=>!card[k]);
   r.push({w:'R1',id:'R1',t:L('六问卡写完（建仓前的六个问题）','Six-question card written'),k:miss.length?'na':'good',x:c.track==='watch'?L('观察标的，未入候选','watch item, not a candidate'):miss.length?L(`还没有核对过的六问答案（研究笔记里能自动带入的部分见下方“选币卡片”）。${(MAN.sixq||{})[c.sym]?'原型备注：'+esc(MAN.sixq[c.sym]):''}`,`No reviewed answers yet.`):L('六问都已写完','all six answered')})}
  if(u&&nz(u.pct_circ))r.push({w:'R2',id:'R2',t:L('30 日内无 ≥5% 流通量解锁','No ≥5% float unlock within 30 days'),k:u.pct_circ<5?'good':'crit',x:`${L('约','≈')} ${u.pct_circ.toFixed(2)}%（${esc(u.note)}）`});
  else r.push({w:'R2',id:'R2',t:L('30 日内无 ≥5% 流通量解锁','No ≥5% float unlock within 30 days'),k:c.under5?'good':'na',x:c.under5?L('已查未见 ≥5%（具体值未取）','checked, none ≥5% (exact size not fetched)'):L('未核','not checked')});
  if(pr&&fr&&nz(fr.mom30)&&nz(pr.ret30)){const g=pr.ret30-fr.mom30;r.push({w:'R3',id:'R3',t:L('价格没有跑在收入前面','Price not running ahead of revenue'),k:g>30?'serious':'good',x:L(`价格 30 日 ${fmtP(pr.ret30)}；收入 30 日环比 ${fmtP(fr.mom30)}；差 ${fmtP(g)}pp（> 30pp 算跑在前面）`,`Price 30d ${fmtP(pr.ret30)}; revenue 30d ${fmtP(fr.mom30)}; gap ${fmtP(g)}pp (>30pp = ahead)`)})}
  else r.push({w:'R3',id:'R3',t:L('价格没有跑在收入前面','Price not running ahead of revenue'),k:'na',x:L('缺收入或价格','missing revenue or price')});
  r.push({w:'R4',id:'R4',t:L('近期强势不加分','Recent strength earns no points'),k:'good',x:L('页面不因价格强弱给任何加分；技术形态只展示','No credit for price strength anywhere on this page; technicals shown only')});
  if(c.tag==='channelB'){const w=fr?fr.d7v30:null;r.push({w:'R6',id:'R6',t:L('渠道 B：平台收入 7 日均转正','Channel B: platform revenue 7d avg turning up'),k:nz(w)&&w>0?'good':'crit',x:L(`收入 7 日均对 30 日均 ${fmtP(w)}`,`Revenue 7d vs 30d ${fmtP(w)}`)})}
  return r;
}
function verdict(c){
  const ck=checks(c).filter(x=>HARD.has(x.w)); const hard=ck.filter(x=>x.k==='crit'||x.k==='serious'); const unk=ck.filter(x=>x.k==='na');
  if(hard.length)return {k:'crit',t:L('有硬条件未过','Hard condition failing'),d:hard.map(x=>x.id).join('、')};
  if(c.track==='watch')return {k:'na',t:L('观察标的','Watch item'),d:L('不做建仓条件检查','no entry checklist')};
  if(unk.length)return {k:'warn',t:L('条件未齐','Conditions incomplete'),d:L('缺 ','missing ')+unk.map(x=>x.id).join('、')};
  return {k:'good',t:L('条件齐备','Conditions met'),d:L('已验证的条件都过了','all verified conditions pass')};
}

/* ---------- 风险提示（自动规则 + 人工登记） ---------- */
function autoAlerts(){
  const out=[]; const T=D.last_complete_day;
  SYMS.forEach(k=>{const c=C[k],fr=c.fees.revenue,pr=c.price,a=c.act,u=c.unlock;
    if(fr&&nz(fr.d7v30)&&fr.d7v30<=-25)out.push({d:fr.last_day||T,s:k,k:'serious',t:L(`收入 7 日均比 30 日均低 ${Math.abs(fr.d7v30).toFixed(1)}%`,`Revenue 7d avg ${Math.abs(fr.d7v30).toFixed(1)}% below 30d avg`),src:'DefiLlama',lvl:L('自动','auto')});
    if(fr&&nz(fr.d7v30)&&fr.d7v30>=25)out.push({d:fr.last_day||T,s:k,k:'good',t:L(`收入 7 日均比 30 日均高 ${fr.d7v30.toFixed(1)}%`,`Revenue 7d avg ${fr.d7v30.toFixed(1)}% above 30d avg`),src:'DefiLlama',lvl:L('自动','auto')});
    if(fr&&fr.sum30>0&&c.fees.holders&&c.fees.holders.sum30===0)out.push({d:T,s:k,k:'warn',t:L('协议有收入，但持有人收入为 0（无回购 / 分红口径）','Protocol earns revenue but holder revenue is 0 (no buyback / dividend)'),src:'DefiLlama',lvl:L('自动','auto')});
    if(pr&&pr.dd120<=-40)out.push({d:pr.date,s:k,k:'warn',t:L(`价格较 120 日高点回撤 ${pr.dd120.toFixed(1)}%`,`Price ${pr.dd120.toFixed(1)}% off its 120-day high`),src:L('币安日线','Binance daily'),lvl:L('自动','auto')});
    if(pr&&nz(pr.rsi14)&&pr.rsi14<=25)out.push({d:pr.date,s:k,k:'warn',t:L(`日线 RSI14 = ${pr.rsi14.toFixed(0)}（超卖区）`,`Daily RSI14 = ${pr.rsi14.toFixed(0)} (oversold)`),src:L('币安日线','Binance daily'),lvl:L('自动','auto')});
    if(pr&&nz(pr.rsi14)&&pr.rsi14>=75)out.push({d:pr.date,s:k,k:'warn',t:L(`日线 RSI14 = ${pr.rsi14.toFixed(0)}（超买区）`,`Daily RSI14 = ${pr.rsi14.toFixed(0)} (overbought)`),src:L('币安日线','Binance daily'),lvl:L('自动','auto')});
    if(pr&&nz(pr.vol7v30)&&pr.vol7v30<=-40)out.push({d:pr.date,s:k,k:'warn',t:L(`代币成交额 7 日均比 30 日均低 ${Math.abs(pr.vol7v30).toFixed(0)}%（量能萎缩）`,`Token volume 7d avg ${Math.abs(pr.vol7v30).toFixed(0)}% below 30d (drying up)`),src:L('币安日线','Binance daily'),lvl:L('自动','auto')});
    if(a&&nz(a.d7v30)&&a.d7v30<=-20)out.push({d:a.last_day||T,s:k,k:'serious',t:L(`${a.label} 7 日均比 30 日均低 ${Math.abs(a.d7v30).toFixed(1)}%`,`${a.label==='TVL'?'TVL':'Volume'} 7d avg ${Math.abs(a.d7v30).toFixed(1)}% below 30d`),src:'DefiLlama',lvl:L('自动','auto')});
    if(pr&&fr&&nz(fr.mom30)&&nz(pr.ret30)&&pr.ret30-fr.mom30>30)out.push({d:pr.date,s:k,k:'serious',t:L(`价格跑在收入前面（价格 30 日 ${fmtP(pr.ret30)} / 收入 30 日环比 ${fmtP(fr.mom30)}）`,`Price ahead of revenue (price 30d ${fmtP(pr.ret30)} / revenue 30d ${fmtP(fr.mom30)})`),src:L('规则 R3','Rule R3'),lvl:L('假设 · 回测未通过，仅提示','hypothesis · failed backtest, info only')});
    if(u&&nz(u.cover)&&u.cover<1&&u.cover>0)out.push({d:T,s:k,k:'serious',t:L(`30 日持有人收入只覆盖${u.actual_usd!=null?'近月实际领取':'解锁价值'}的 ${(u.cover*100).toFixed(0)}%`,`30d holder revenue covers only ${(u.cover*100).toFixed(0)}% of the ${u.actual_usd!=null?'actual monthly claim':'unlock value'}`),src:L('解锁登记 × 收入','Unlock log × revenue'),lvl:L('假设','hypothesis')});
  });
  return out;
}
const manualEv=()=>(MAN.events||[]).map(e=>({...e,lvl:e.lvl}));
const ALL=(fut=false)=>[...manualEv().filter(e=>fut||e.d<=D.last_complete_day),...autoAlerts()].sort((a,b)=>b.d.localeCompare(a.d));
const alertHTML=e=>`<div class="alert"><div class="d">${esc(e.d)}</div><div>${e.s?`<a data-go="coin/${esc(e.s)}"><b>${esc(e.s)}</b></a> `:''}${stat(e.k,esc(e.t))}<div class="sm">${esc(e.src||'')}${e.lvl?' · '+esc(e.lvl):''}</div></div></div>`;

/* ---------- 图表（SVG，悬停 / 触摸看数） ---------- */
function lineChart(host,dates,series,o={}){
  if(!host)return; const W=640,H=o.h||200,pl=50,pr=10,pt=8,pb=22; const n=dates.length;
  let vals=series.flatMap(s=>s.v.filter(nz)); if(!vals.length||n<2){host.innerHTML=`<div class="empty">${L('数据不足','Not enough data')}</div>`;return}
  if(o.zero)vals.push(0);
  let lo=Math.min(...vals),hi=Math.max(...vals); if(lo===hi){lo-=1;hi+=1} const pad=(hi-lo)*.06; const nonneg=Math.min(...vals)>=0; lo-=pad;hi+=pad; if((o.zero&&lo>0)||(nonneg&&lo<0))lo=0;
  if(o.lo!=null)lo=o.lo; if(o.hi!=null)hi=o.hi;
  const x=i=>pl+(W-pl-pr)*(i/(n-1)), y=v=>pt+(H-pt-pb)*(o.inv?(v-lo)/(hi-lo):(1-(v-lo)/(hi-lo)));
  const yf=o.yf||fmtU; let g='';
  for(let t=0;t<4;t++){const v=lo+(hi-lo)*t/3;g+=`<line x1="${pl}" x2="${W-pr}" y1="${y(v)}" y2="${y(v)}" stroke="var(--grid)"/><text x="${pl-6}" y="${y(v)+4}" text-anchor="end" font-size="10" fill="var(--muted)">${yf(v)}</text>`}
  [0,Math.floor((n-1)/2),n-1].forEach(i=>{g+=`<text x="${x(i)}" y="${H-6}" text-anchor="${i===0?'start':i===n-1?'end':'middle'}" font-size="10" fill="var(--muted)">${dates[i].slice(5)}</text>`});
  (o.hl||[]).forEach(h=>{g+=`<line x1="${pl}" x2="${W-pr}" y1="${y(h.v)}" y2="${y(h.v)}" stroke="var(--muted)" stroke-dasharray="4 3"/><text x="${W-pr}" y="${y(h.v)-3}" text-anchor="end" font-size="10" fill="var(--muted)">${h.t}</text>`});
  series.forEach(s=>{let d='',pen=false;s.v.forEach((v,i)=>{if(!nz(v)){pen=false;return}d+=(pen?'L':'M')+x(i).toFixed(1)+' '+y(v).toFixed(1);pen=true});
    if(s.dot&&!d.includes('L'))s.v.forEach((v,i)=>{if(nz(v))g+=`<circle cx="${x(i)}" cy="${y(v)}" r="3" fill="${s.c}"/>`});
    g+=`<path d="${d}" fill="none" stroke="${s.c}" stroke-width="${s.w||2}" stroke-linejoin="round" ${s.dash?'stroke-dasharray="5 3"':''}/>`});
  host.innerHTML=`<div class="legend">${series.map(s=>`<span style="--c:${s.c}">${s.n}</span>`).join('')}</div><div class="chart"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.title||'')}">${g}<line class="cx" y1="${pt}" y2="${H-pb}" stroke="var(--muted)" style="display:none"/><rect x="${pl}" y="0" width="${W-pl-pr}" height="${H}" fill="transparent"/></svg><div class="tip"></div></div>`;
  const box=host.querySelector('.chart'),svg=box.querySelector('svg'),tip=box.querySelector('.tip'),cx=box.querySelector('.cx');
  const mv=ev=>{const r=svg.getBoundingClientRect();const px=(ev.clientX-r.left)/r.width*W;let i=Math.round((px-pl)/(W-pl-pr)*(n-1));i=Math.max(0,Math.min(n-1,i));
    cx.setAttribute('x1',x(i));cx.setAttribute('x2',x(i));cx.style.display='';tip.style.display='block';
    tip.innerHTML=`<b>${dates[i]}</b><br>`+series.map(s=>`<span style="color:${s.c}">●</span> ${s.n}: ${(o.tf||yf)(s.v[i])}`).join('<br>');
    tip.style.left=Math.max(0,Math.min(x(i)/W*r.width+12,r.width-170))+'px';tip.style.top='6px'};
  svg.addEventListener('mousemove',mv);svg.addEventListener('touchmove',e=>mv(e.touches[0]),{passive:true});svg.addEventListener('mouseleave',()=>{tip.style.display='none';cx.style.display='none'});
}
function spark(vals,w=90,h=24,col='var(--s1)'){if(!vals)return '';const v=vals.filter(nz);if(v.length<2)return '';const lo=Math.min(...v),hi=Math.max(...v);const n=vals.length;let d='',pen=false;
  vals.forEach((q,i)=>{if(!nz(q)){pen=false;return}const X=i/(n-1)*(w-2)+1,Y=h-2-(hi===lo?.5:(q-lo)/(hi-lo))*(h-4);d+=(pen?'L':'M')+X.toFixed(1)+' '+Y.toFixed(1);pen=true});
  return `<svg class="sp" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><path d="${d}" fill="none" stroke="${col}" stroke-width="1.6"/></svg>`}
const sma=(a,n)=>a.map((_,i)=>i<n-1?null:a.slice(i-n+1,i+1).reduce((p,q)=>p+(q||0),0)/n);

/* ---------- 页面 ---------- */
const scTxt=c=>c.sc.total===null?'—':`${c.sc.total} <span class="sm">(${c.sc.n}/6)</span>`;
const tagHTML=c=>`${c.track==='pool'?`<span class="tg pool">${c.tier}</span>`:`<span class="tg">${L('观察','Watch')}</span>`}${c.tag==='ambush'?`<span class="tg">${L('埋伏候选','Ambush')}</span>`:''}${c.tag==='channelB'?`<span class="tg">${L('渠道B','Channel B')}</span>`:''}`;
const ENM={'交易所和DEX':'Exchanges & DEX','借贷与抵押':'Lending & collateral','衍生品':'Derivatives','发射台':'Launchpad','现实摩擦解决':'Real-world frictions','AI新兴需求':'New AI demand','卖水人过路费':'Toll-takers','叙事':'Narrative','反身性':'Reflexive','控盘':'Controlled float',
 'ETF 申请中':'ETF filed','流动性不足':'Thin liquidity','子类待复核':'Sub-class TBC','交易所平台币':'Exchange token','公链':'Chain','预言机':'Oracle','合成美元':'Synthetic dollar','加密卡':'Crypto card','聚合器':'Aggregator','空投激励':'Airdrop incentives','解锁抛压':'Unlock overhang','AI 叙事':'AI narrative','挖矿排放':'Mining emissions','企业互操作':'Enterprise interop','再质押':'Restaking','发射台收入':'Launchpad revenue','数据可用性':'Data availability','游戏':'Gaming','稳定币 USD1':'USD1 stablecoin','跨链':'Cross-chain','隐私计算':'Privacy compute',
 '已执行·回购销毁':'Live · buyback & burn','已执行·直接销毁':'Live · direct burn','已执行·回购持有':'Live · buyback & hold','已执行·回购分给质押者':'Live · buyback to stakers','已执行·分红':'Live · dividends','已执行·储备':'Live · reserve','承诺未执行':'Promised, not live','暂停中':'Paused','DefiLlama 有记录·未核':'DefiLlama only · unchecked','无 / 未核':'None / unchecked'};
const tr=x=>EN&&ENM[x]?ENM[x]:x;
const fmtN=x=>!nz(x)?'—':Math.abs(x)>=1e9?(x/1e9).toFixed(2)+'B':Math.abs(x)>=1e6?(x/1e6).toFixed(2)+'M':Math.abs(x)>=1e3?(x/1e3).toFixed(1)+'K':x.toFixed(0);
// 链上 12 个月回购 / 销毁（tools/core_mech/buyback.py）：候选地址、只有诊断数据的不展示；没拉全的写覆盖起点
const BB_HOLD={CAKE:1,ASTER:1,LDO:1};   // ASTER 销毁地址只是候选；LDO 另有 2,541 万枚流入来源未归因，只显示 CoW 部分会被当成全部   // CAKE 超出总供给量级待核对（UNI 11-22 v3 按回执认 Firepit 释放后核对通过：1,598 笔 × 4,000 枚）
const bbRows=s=>BB&&BB.rows?BB.rows.filter(r=>r.sym===s&&!r.diag_only&&!r.candidate&&!r.review&&!BB_HOLD[r.sym]&&nz(r.qty)&&(r.qty>0||!r.partial)):[];
const bbLine=s=>bbRows(s).map(r=>{const k=r.kind==='burn'?L('销毁','burned'):L('回购','bought back');
  const cov=r.partial?(r.seen_from?L(`，只覆盖 ${r.seen_from} 起`,`, covers from ${r.seen_from} only`):L('，没取全','; incomplete')):'';
  const tip=`${r.label}\n${L('窗口','Window')} ${BB.window[0]} → ${BB.window[1]}（UTC）· ${r.n} ${L('笔','transfers')} · ${L('最后一次','last')} ${r.last||'—'}${cov}\n${L('只数能逐笔对上的链上记录；不是全部回流。规则见 tools/core_mech/buyback.py','Only transfers that match one by one on-chain; not all value capture.')}`;
  return `<div class="sm" data-tip="${esc(tip)}">${L('链上 12 月','On-chain 12m')} ${k} <b>${fmtN(r.qty)}</b> ${L('枚','tokens')}${r.partial?' *':''}</div>`}).join('');
const bbHold=s=>(BB&&BB.rows||[]).filter(r=>r.sym===s&&nz(r.balance_now)).map(r=>`<div class="sm" data-tip="${esc(L('HyperCore 上 Assistance Fund 的 HYPE 余额，官方认定为已销毁。这是上线以来的累计，不是 12 个月的量；成交记录接口只给最近 1 万笔，12 个月数量没取全。','Assistance Fund HYPE balance on HyperCore, deemed burned by the docs. Cumulative since launch, not a 12-month figure.'))}">${L('累计销毁（上线以来）','Burned since launch')} <b>${fmtN(r.balance_now)}</b> ${L('枚','tokens')}</div>`).join('');
const FACT=[['liq',L('流动性前 50','Liquidity top 50'),L('近 90 天币安全口径成交额排名的中位数 ≤ 50','90-day median Binance full-scope volume rank ≤ 50')],
 ['rev',L('月收入 ≥ 100 万美元','Revenue ≥ $1M / 30d'),L('DefiLlama 近 30 天协议收入 ≥ 100 万美元','DefiLlama protocol revenue over the last 30 days ≥ $1M')],
 ['grow',L('收入在涨','Revenue growing'),L('近 30 天协议收入 > 再往前 30 天（且至少 10 万美元，避免小基数）','Last 30 days > the 30 days before (and ≥ $100k to avoid tiny bases)')],
 ['hold',L('持有人分到 ≥ 30%','Holders get ≥ 30%'),L('近 30 天持有人收入（回购 / 分红 / 销毁）÷ 协议收入 ≥ 30%','Holder revenue (buybacks / dividends / burns) ÷ protocol revenue ≥ 30% over 30 days')],
 ['cap',L('回购 / 分红已执行','Value capture live'),L('人工核对：回购、分红或销毁已经在执行（不是只承诺）','Manually checked: buybacks, dividends or burns are actually running, not just promised')]];
const factTip=it=>FACT.map(f=>`${it.cond&&it.cond[f[0]]?'✓':'·'} ${f[1]}`).join('\n');
const dots=it=>`<span class="fdots" data-tip="${esc(factTip(it))}">${FACT.map(f=>`<i class="${it.cond&&it.cond[f[0]]?'on':''}"></i>`).join('')}<b>${it.fact}</b></span>`;
const CL_SHORT={'共识储备型':L('共识','Reserve'),'主流公链型':L('公链','L1/L2'),'现金流有用型':L('现金流','Cash flow'),'博弈控盘型':L('博弈','Game'),'注意力情绪型':'Meme'};
const goOf=s=>MECH&&MECH.coins&&MECH.coins[s]?`mech/${s}`:C[s]?`coin/${s}`:'';
let hF='top',uSort='fact_rank',uDir=1;
const USORT={fact_rank:x=>x.fact_rank,med:x=>x.med,qv30:x=>x.qv30,rev30:x=>x.rev30,grow:x=>x.rev_prev30>0?(x.rev30/x.rev_prev30-1)*100:null,fut:x=>x.fut_share};
function home(){
  const gs=gates(), gOK=gs.filter(x=>x.k==='good').length;
  const al=autoAlerts().filter(a=>a.k==='serious'||a.k==='crit').length;
  if(!UNIV)return `<div class="ccard empty">${L('名单加载中…','Loading…')}</div>`;
  const by=Object.fromEntries(UNIV.items.map(x=>[x.sym,x])), inn=UNIV.items.filter(x=>x.in);
  const top=(UNIV.default||[]).map(s=>by[s]).filter(Boolean), extra=new Set(UNIV.default_extra||[]);
  const tile=(it,k)=>{const g=goOf(it.sym);return `<div class="ttile" ${g?`data-go="${g}"`:''}><div class="tn">${k+1}</div><div class="ts">${esc(it.sym)}${extra.has(it.sym)?`<span class="tg pool">${L('满分加入','Full marks')}</span>`:''}</div><div class="tc"><span class="tg">${CL_SHORT[it.class]||''}</span>${it.sub&&it.sub!=='Meme'?`<span class="tg" data-tip="${esc(TIP[it.sub]||'')}">${esc(tr(it.sub))}</span>`:''}</div>${dots(it)}</div>`};
  let h=`<div class="ccard hero"><div>
   <div class="hl">${L('默认观测 · 事实条件分前 10','Default watch · top 10 by fact score')} <span class="ii" data-tip="${esc(L('从选币名单里，按 5 条可以核实的事实打分（满足一条 1 分），取前 10；同分按流动性。满分但不在前 10 的也会加进来。\n这是“条件齐备度”，不是涨跌预测——评分研究 M2 / M3 / M3b 没有一个预测读数通过检验。','From the coin list, 5 verifiable facts give 1 point each; top 10 kept, ties broken by liquidity. Full-mark names outside the top 10 are added.\nThis measures how complete the conditions are, not a forecast: no predictive reading passed rounds M2 / M3 / M3b.'))}">i</span></div>
   <div class="tgrid">${top.map(tile).join('')}</div>
   <div class="sm" style="margin-top:8px">${FACT.map(f=>`<span class="fleg" data-tip="${esc(f[2])}">${f[1]}</span>`).join(' · ')}</div></div>
   <div class="hside">
    <div class="hk"><div class="l">${L('三道闸门','Three gates')} <span class="ii" data-tip="${esc(L('周期（L2 状态）、BTC 底线、净流动性。三道都过才说“环境允许”，只针对整个市场，不针对单个币。','Cycle (L2 state), BTC floor, net liquidity. All three must pass for the environment to allow entries; market-wide, not per coin.'))}">i</span></div><div class="v">${gOK} / 3</div><div class="s">${gs.map(x=>stat(x.k,x.id)).join(' ')}</div></div>
    <div class="hk"><div class="l">${L('名单','Coin list')}</div><div class="v">${UNIV.count}</div><div class="s">${CL_ORDER.map(c=>`${CL_SHORT[c]} ${UNIV.by_class[c]||0}`).join(' · ')}</div></div>
    <div class="hk"><div class="l">${L('需要关注的风险信号','Risk signals')}</div><div class="v">${al}</div><div class="s"><a data-go="alerts">${L('看风险提示 →','See alerts →')}</a></div></div>
    <div class="hk"><div class="l">${L('观测池 对 全市场（30 日中位）','Pool vs market (30d median)')}</div><div class="v ${cls(D.market&&D.market.bench.r30.pool_med)}" style="font-size:18px">${D.market?fmtP(D.market.bench.r30.pool_med)+' / '+fmtP(D.market.bench.r30.ew_med):'—'}</div></div>
   </div></div>`;
  const pill=(v,t,n)=>`<span class="pill ${hF===v?'on':''}" data-hf="${v}">${t}${n!=null?` <b>${n}</b>`:''}</span>`;
  h+=`<div class="ccard"><div class="filters">${pill('top',L('默认前 10','Default 10'))}${pill('all',L('全部名单','Whole list'),inn.length)}${CL_ORDER.map(c=>pill(c,L(c,CL_EN[c]),UNIV.by_class[c]||0)).join('')}${pill('pool',L('原观测池明细','Pool details'),SYMS.length)}</div>`;
  if(hF==='pool')return h+`<div class="sm" style="margin:6px 0">${L('原观测池 12 个协议 + 18 个观察标的的基本面、资金面、技术面读数。','Fundamentals, flows and technicals of the original 12 pool protocols + 18 watch names.')}</div></div>`+rank();
  let rows=hF==='top'?top:hF==='all'?inn:inn.filter(x=>x.class===hF);
  const f=USORT[uSort]; rows=[...rows].sort((a,b)=>{const x=f(a),y=f(b);if(!nz(x))return 1;if(!nz(y))return -1;return (x-y)*uDir});
  const th=(k,t,tip)=>`<th ${k?`data-us="${k}" class="${uSort===k?'sorted':''}"`:''} ${tip?`data-tip="${esc(tip)}"`:''}>${t}${uSort===k?(uDir<0?' ↓':' ↑'):''}</th>`;
  h+=`<div class="scroll"><table><thead><tr>${th('fact_rank','#',L('事实条件分排名','Fact-score rank'))}<th style="text-align:left">${L('标的','Asset')}</th><th style="text-align:left">${L('类别','Class')}</th>${th('',L('条件分','Fact score'),L('5 条事实满足几条；悬停圆点看明细','How many of 5 facts hold; hover the dots'))}${th('med',L('流动性排名','Liquidity rank'),L('近 90 天币安全口径成交额排名的中位数，越小越好','90-day median Binance volume rank; smaller is better'))}${th('qv30',L('30 日成交额','30d volume'))}${th('fut',L('合约占比','Futures share'),L('近 30 天成交额里永续 + 交割合约的占比；越高越像是合约在带价格','Share of perps + futures in 30-day volume'))}${th('rev30',L('30 日收入','Revenue 30d'),L('DefiLlama 协议收入','DefiLlama protocol revenue'))}${th('grow',L('收入环比','Rev vs prior'),L('近 30 天比再往前 30 天','Last 30d vs prior 30d'))}<th style="text-align:left">${L('价值回流','Value capture')}</th></tr></thead><tbody>`+
  rows.map(it=>{const g=goOf(it.sym),gr=USORT.grow(it);return `<tr ${g?`data-go="${g}"`:''}><td class="sm">${it.fact_rank||''}</td><td style="text-align:left"><b>${esc(it.sym)}</b>${(it.tags||[]).map(t=>`<span class="tg" data-tip="${esc(TIP[t]||'')}">${esc(tr(t))}</span>`).join('')}${g.startsWith('mech')?`<span class="tg pool">${L('机制卡','Mechanism')}</span>`:''}</td>
  <td style="text-align:left"><span class="tg">${CL_SHORT[it.class]||''}</span>${it.sub&&it.sub!=='Meme'?`<span class="tg" data-tip="${esc(TIP[it.sub]||'')}">${esc(tr(it.sub))}</span>`:''}</td><td>${dots(it)}</td><td>${nz(it.med)?it.med:'—'}</td><td>${nz(it.qv30)?'$'+fmtU(it.qv30,1):'—'}</td><td>${nz(it.fut_share)?it.fut_share.toFixed(0)+'%':'—'}</td>
  <td>${it.rev30>0?'$'+fmtU(it.rev30,1):'—'}</td><td class="${cls(gr)}">${fmtP(gr,0)}</td><td style="text-align:left"><span data-tip="${esc(TIP[it.capture]||'')}">${it.capture?stat(capCls(it.capture),esc(tr(it.capture))):'<span class="sm">—</span>'}</span>${bbLine(it.sym)}${bbHold(it.sym)}</td></tr>`}).join('')+`</tbody></table></div>
  <div class="sm" style="margin-top:8px">${L(`名单按《选币规则 v1》每天生成并冻结一份（数据日 ${esc(UNIV.data_day)}），事后和走势对账，错了改规则。点表头排序，点行看详情；有「机制卡」的点进去是机制拆解。只做观测，不是买卖建议。`,`Generated and frozen daily by rules v1 (data day ${esc(UNIV.data_day)}). Click headers to sort, rows for details. Observation only, not trade advice.`)}</div></div>`;
  const out=UNIV.items.filter(x=>!x.in&&x.class);
  h+=`<details class="ccard"><summary>${L(`落选的 ${out.length} 个（已归类，但排在本类前 3 之后）`,`${out.length} not picked (below the top 3 of their class)`)}</summary><div class="scroll" style="margin-top:8px"><table><tbody>${out.map(x=>`<tr><td style="text-align:left"><b>${esc(x.sym)}</b></td><td class="sm" style="text-align:left">${esc(x.class)}${x.sub?' · '+esc(x.sub):''}</td><td>${nz(x.med)?x.med:'—'}</td><td class="sm" style="text-align:left">${esc(x.miss||'')}</td></tr>`).join('')}</tbody></table></div></details>`;
  h+=`<div class="cgrid g2"><div class="ccard"><h2>${L('最新监控消息','Latest alerts')}</h2>${ALL().slice(0,5).map(alertHTML).join('')}<div style="margin-top:6px"><a data-go="alerts">${L('全部 →','All →')}</a></div></div>`;
  const fd=(MAN.findings||[])[0];
  h+=`<div class="ccard find"><h2>${L('重大发现 · 最新','Key findings · latest')} <span class="sm">${fd?esc(fd.d):''}</span></h2>${fd?`<h3>${esc(fd.title)}</h3><ul>${fd.items.slice(0,4).map(x=>`<li>${esc(x)}</li>`).join('')}</ul>`:''}<div style="margin-top:6px"><a data-go="docs/findings">${L('全部记录 →','All →')}</a></div></div></div>`;
  return h;
}
let sortKey='vr',sortDir=1,fTier='all',fTag='all';
const COLS=[['rev',L('收入 7v30','Rev 7v30'),c=>c.fees.revenue&&c.fees.revenue.d7v30],['mom',L('收入 30 日环比','Rev 30d'),c=>c.fees.revenue&&c.fees.revenue.mom30],
 ['phr',L('市值 / 年化持有人收入','Mcap / ann. holder rev'),c=>c.val&&c.val.p_hr],['hsh',L('持有人占比','Holder share'),c=>c.hshare],['r30',L('价格 30 日','Price 30d'),c=>c.price&&c.price.ret30],['dd',L('距 120 日高','vs 120d high'),c=>c.price&&c.price.dd120],['ma',L('距 MA200','vs MA200'),c=>c.price&&c.price.vsMA200],
 ['vol',L('量能 7v30','Volume 7v30'),c=>c.price&&c.price.vol7v30],['act',L('业务量 7v30','Activity 7v30'),c=>c.act&&c.act.d7v30],['vr',L('成交额排名','Volume rank'),c=>c.vrank&&c.vrank.cur]];
function rank(){
  let rows=SYMS.map(k=>C[k]).filter(c=>(fTier==='all'||c.tier===fTier)&&(fTag==='all'||c.tag===fTag));
  const col=COLS.find(x=>x[0]===sortKey); rows.sort((a,b)=>{const x=col[2](a),y=col[2](b);if(!nz(x))return 1;if(!nz(y))return -1;return (x-y)*sortDir});
  const pill=(g,v,t,cur)=>`<span class="pill ${cur===v?'on':''}" data-f="${g}:${v}">${t}</span>`;
  return `<div class="ccard"><div class="filters"><span class="sm">${L('分层','Tier')}</span>${pill('tier','all',L('全部','All'),fTier)}${['T1','T2','T3','W'].map(t=>pill('tier',t,TIER[t],fTier)).join('')}<span class="sm">${L('候选','Candidate')}</span>${pill('tag','all',L('全部','All'),fTag)}${pill('tag','ambush',L('埋伏仓候选','Ambush'),fTag)}${pill('tag','channelB',L('渠道B','Channel B'),fTag)}</div>
  <div class="scroll"><table><thead><tr><th>${L('标的','Asset')}</th>${COLS.map(c=>`<th data-s="${c[0]}" class="${sortKey===c[0]?'sorted':''}">${c[1]}${sortKey===c[0]?(sortDir<0?' ↓':' ↑'):''}</th>`).join('')}<th>${L('收入 30 日','Revenue 30d')}</th><th>${L('价格 90 日','Price 90d')}</th></tr></thead><tbody>`+
  rows.map(c=>{const r=c.fees.revenue,p=c.price;return `<tr data-go="coin/${c.sym}"><td><b>${c.sym}</b>${ldTag(c.sym)}${tagHTML(c)}</td>
  <td class="${cls(r&&r.d7v30)}">${fmtP(r&&r.d7v30)}</td><td class="${cls(r&&r.mom30)}">${fmtP(r&&r.mom30)}</td><td>${fmtX(c.val&&c.val.p_hr)}</td><td>${nz(c.hshare)?c.hshare.toFixed(0)+'%':'—'}</td>
  <td class="${cls(p&&p.ret30)}">${fmtP(p&&p.ret30)}</td><td class="${cls(p&&p.dd120)}">${fmtP(p&&p.dd120)}</td><td class="${cls(p&&p.vsMA200)}">${fmtP(p&&p.vsMA200)}</td><td class="${cls(p&&p.vol7v30)}">${fmtP(p&&p.vol7v30)}</td><td class="${cls(c.act&&c.act.d7v30)}">${fmtP(c.act&&c.act.d7v30)}</td><td>${c.vrank&&c.vrank.cur?'#'+c.vrank.cur:'—'}</td>
  <td>${spark(c.spark_rev)}</td><td>${spark(c.spark_px,90,24,'var(--s2)')}</td></tr>`}).join('')+`</tbody></table></div>
  <div class="sm" style="margin-top:8px">${L('点表头排序，点行进详情。NEAR 的收入口径是 NEAR Intents，不是整条链，P/收入仅作参考。观察标的（叙事 / 赛道）多数没有协议收入，只看价格、量能和叙事阶段。成交额排名 = 币安现货 + U 本位永续合并。','Click a header to sort, a row for details. NEAR revenue is NEAR Intents only. Watch items mostly have no protocol revenue: price, volume and narrative stage only. Volume rank = Binance spot + USDⓈ-M perps combined.')}</div></div>`;
}
let SER={};
function coin(k){
  const c=C[k]; if(!c)return `<div class="ccard">${L('没有这个标的','Unknown asset')}</div>`;
  const p=c.price,fr=c.fees.revenue,fh=c.fees.holders,ff=c.fees.fees,v=c.val,vd=verdict(c),man=(MAN.fals||{})[k]||[],rk=(MAN.risks||[]).filter(x=>x.s===k);
  let h=`<a class="back" data-go="rank">← ${L('全部标的','All assets')}</a><div class="ccard"><div style="display:flex;flex-wrap:wrap;gap:8px 18px;align-items:baseline"><h2 style="font-size:19px;margin:0">${c.sym} <span class="sm">${esc(c.name)}</span></h2>${tagHTML(c)}<span>${stat(vd.k,vd.t)} <span class="sm">${esc(vd.d)}</span></span></div>
  <div class="sm" style="margin-top:4px">${esc(c.sector||'')}${c.pos?' · '+esc(c.pos):''}${c.note?' · '+L('回购 / 销毁口径：','Buyback / burn: ')+esc(c.note):''}</div></div>`;
  h+=`<div class="cgrid g4">
  <div class="ccard kpi"><div class="l">${L('收盘','Close')}（${p?p.date:'—'}）</div><div class="v">${p?fmtPx(p.last):'—'}</div><div class="s ${cls(p&&p.ret30)}">${L('30 日','30d')} ${fmtP(p&&p.ret30)}${p&&nz(p.ret30vsBTC)?`（${L('对 BTC','vs BTC')} ${fmtP(p.ret30vsBTC)}pp）`:''}</div></div>
  <div class="ccard kpi"><div class="l">${L('协议收入 7 日均 vs 30 日均','Revenue 7d vs 30d avg')}</div><div class="v ${cls(fr&&fr.d7v30)}">${fmtP(fr&&fr.d7v30)}</div><div class="s">${L('30 日环比','30d change')} ${fmtP(fr&&fr.mom30)} · DefiLlama</div></div>
  <div class="ccard kpi"><div class="l">${L('市值 / FDV','Mcap / FDV')}</div><div class="v" style="font-size:20px">${v?fmtU(v.mcap):'—'} <span class="sm">/ ${v?fmtU(v.fdv):'—'}</span></div><div class="s">${v?esc(v.src):''}</div></div>
  <div class="ccard kpi"><div class="l">${L('30 日协议收入 / 持有人收入','30d revenue / holder revenue')}</div><div class="v" style="font-size:20px">${fr?fmtU(fr.sum30):'—'} <span class="sm">/ ${fh?fmtU(fh.sum30):'—'}</span></div><div class="s">${L('抽成率','Take rate')} ${nz(c.take)?c.take.toFixed(0)+'%':'—'} · ${L('持有人占比','holder share')} ${nz(c.hshare)?c.hshare.toFixed(0)+'%':'—'}</div></div></div>`;
  if(c.stage||c.basis)h+=`<div class="ccard"><h2>${L('叙事阶段','Narrative stage')} <span class="sm">${L('人工核对','manual check')} ${esc(c.asof||'')}</span></h2><div class="stage">${esc(c.stage||'—')}</div><div class="sm" style="color:var(--ink2);font-size:13px;line-height:1.65">${esc(c.basis||'')}</div></div>`;
  h+=`<div class="cgrid g2"><div class="ccard"><h2>${L('价格与 MA200（技术面）','Price & MA200 (technicals)')}</h2><div id="ch1"></div></div><div class="ccard"><h2>${L('代币成交额（资金面，USDT / 日）','Token volume (flows, USDT / day)')}</h2><div id="ch2"></div></div>
  <div class="ccard"><h2>${L('手续费 / 协议收入 / 持有人收入（基本面，日）','Fees / revenue / holder revenue (fundamentals, daily)')}</h2><div id="ch3"></div></div>
  <div class="ccard"><h2>${c.act?(c.act.label==='TVL'?'TVL':L('业务量：日成交额','Activity: daily volume'))+L('（基本面）',' (fundamentals)'):L('业务量','Activity')}</h2>${c.act?'<div id="ch4"></div>':`<div class="empty">${L('该标的没有可用的业务量口径。','No activity series for this asset.')}</div>`}</div>
  <div class="ccard"><h2>${L('成交额排名走势（资金面）','Volume-rank history (flows)')}</h2><div id="ch5"></div><div class="sm">${L('每天一点，从 2026-11-13 开始记录，不回填。','One point a day from 2026-11-13; never backfilled.')}</div></div>
  <div class="ccard"><h2>${L('资金面 · 币安成交额排名','Flows · Binance volume rank')}</h2>${volCard(c)}</div>
  <div class="ccard"><h2>${L('日活用户（基本面）','Daily active users (fundamentals)')}</h2><div id="ch6"></div>${c.users?`<div class="sm">${L('7 日均 / 30 日均','7d / 30d avg')} ${fmtU(c.users.avg7,1)} / ${fmtU(c.users.avg30,1)}（${fmtP(c.users.d7v30)}）· ${L('30 日环比','30d change')} ${fmtP(c.users.mom30)} · DefiLlama</div>`:''}</div>
  <div class="ccard"><h2>${L('上一轮 BTC 拉升里的表现（拉盘复盘）','In the last BTC rally (replay)')}</h2><div id="rotc">${rotCard(c)}</div></div></div>
  <div class="cgrid g2"><div class="ccard"><h2>${L('国库','Treasury')}</h2>${treasCard(c)}</div><div class="ccard"><h2>${L('核心开发者（GitHub）','Core developers (GitHub)')}</h2>${devCard(c)}</div></div>`;
  h+=`<div class="cgrid g2"><div class="ccard"><h2>${L('技术形态','Technicals')}</h2><table class="kv"><tbody>
  <tr><td>${L('形态','Pattern')}</td><td>${p?trend(p.trend):'—'}</td></tr><tr><td>MA20 / MA50</td><td>${p?fmtPx(p.ma20)+' / '+fmtPx(p.ma50):'—'}</td></tr><tr><td>MA200</td><td>${p&&p.ma200?fmtPx(p.ma200)+'（'+fmtP(p.vsMA200)+'）':L('历史不足 200 天','<200 days of history')}</td></tr>
  <tr><td>RSI14</td><td>${p&&nz(p.rsi14)?p.rsi14.toFixed(0):'—'}</td></tr><tr><td>${L('距 120 日高点','vs 120-day high')}</td><td class="${cls(p&&p.dd120)}">${fmtP(p&&p.dd120)}</td></tr><tr><td>${L('30 日区间位置','30-day range position')}</td><td>${p&&nz(p.pos30)?p.pos30.toFixed(0)+'%'+L('（0 = 区间低点）',' (0 = range low)'):'—'}</td></tr>
  <tr><td>${L('成交额 7 日均 / 30 日均','Volume 7d / 30d avg')}</td><td>${p?fmtU(p.vol7)+' / '+fmtU(p.vol30)+'（'+fmtP(p.vol7v30)+'）':'—'}</td></tr><tr><td>${L('30 日换手（成交额 / 市值）','30d turnover (volume / mcap)')}</td><td>${v&&nz(v.turnover30)?v.turnover30.toFixed(0)+'%':'—'}</td></tr></tbody></table>
  <div class="sm" style="margin-top:6px">${L('技术形态只展示，不进评分（规则 R4：近期强势不加分）。','Technicals are shown, not scored (rule R4).')}</div></div>
  <div class="ccard"><h2>${L('估值与收入质量','Valuation & revenue quality')}</h2><table class="kv"><tbody>
  <tr><td>${L('市值 / 年化协议收入','Mcap / ann. revenue')}</td><td>${fmtX(v&&v.p_rev)}</td></tr><tr><td>${L('FDV / 年化协议收入','FDV / ann. revenue')}</td><td>${fmtX(v&&v.p_rev_fd)}</td></tr><tr><td>${L('市值 / 年化持有人收入','Mcap / ann. holder revenue')}</td><td>${fmtX(v&&v.p_hr)}</td></tr><tr><td>${L('持有人收入年化收益率','Holder revenue yield')}</td><td>${v&&nz(v.hr_yield)?v.hr_yield.toFixed(1)+'%':'—'}</td></tr>
  <tr><td>${L('手续费 / 收入 / 持有人 7v30','Fees / rev / holders 7v30')}</td><td>${fmtP(ff&&ff.d7v30)} / ${fmtP(fr&&fr.d7v30)} / ${fmtP(fh&&fh.d7v30)}</td></tr>
  <tr><td>${L('供给侧收入（付给 LP / 存款人）30 日','Supply-side revenue 30d (to LPs / lenders)')}</td><td>${fmtU(c.fees.supply&&c.fees.supply.sum30)}${c.fees.supply&&nz(c.fees.supply.d7v30)?'（7v30 '+fmtP(c.fees.supply.d7v30)+'）':''}</td></tr>
  <tr><td>${L('代币激励 / 收益（收入 − 激励）','Incentives / earnings')}</td><td class="sm">${L('待接入：免费数据源没有协议激励排放（DefiLlama emissions、Token Terminal 都要付费）。替代看“30 日解锁价值 vs 持有人收入”。','Pending: no free source for token incentives (DefiLlama emissions and Token Terminal are paid). See unlock value vs holder revenue instead.')}</td></tr>
  ${c.unlock&&nz(c.unlock.usd)&&c.unlock.usd>0?`<tr><td>${L('30 日解锁价值 vs 持有人收入','30d unlock value vs holder revenue')}</td><td>${fmtU(c.unlock.usd)} vs ${fmtU(fh?fh.sum30:0)}${nz(c.unlock.cover_paper)?'（'+L('覆盖','cover')+' '+(c.unlock.cover_paper*100).toFixed(0)+'%）':''}</td></tr>`:''}</tbody></table>
  ${c.sym==='NEAR'?`<div class="sm" style="margin-top:6px">${L('NEAR：收入口径仅为 Intents，对整个 NEAR 市值的倍数偏高，仅作参考。','NEAR: revenue is Intents only, so multiples vs the whole NEAR cap read high.')}</div>`:''}</div></div>`;
  h+=supplyCard(c);
  h+=`<div class="cgrid g2"><div class="ccard"><h2>${L('基本面读数（不打分）','Fundamental readings (not scored)')}</h2>${c.sc.mods.map(m=>`<div class="mod" style="grid-template-columns:22px 92px 1fr"><span class="k">${m.k}</span><span>${esc(m.n)}<br>${btTag(m.k)}</span><span class="sm">${esc(m.why)}<details class="why"><summary>${L('这个读数是什么','What this reading is')}</summary>${MOD_WHY[m.k]||''}</details></span></div>`).join('')}
  <div class="sm" style="margin-top:6px">${L('原型给这些读数按 0–3 分打分再加总；第一轮回测里没有一项能区分之后谁跑得好，评分研究立项中，研究出结论前只摆读数，不打分、不排名。<a data-go=\"research\">看评分研究 →</a>','The prototype scored these 0–3 and summed them; none separated future winners in the backtest, so only the readings are shown.')}</div></div>
  <div class="ccard"><h2>${L('选币卡片（六问）','Pick card (six questions)')}</h2>${sixCard(c)}</div></div>
  <div class="cgrid g2"><div class="ccard"><h2>${L('建仓条件检查','Entry condition check')}</h2>${(()=>{const row=x=>`<div class="mod mod2"><b style="text-align:left">${x.id}</b><div>${stat(HARD.has(x.w)?x.k:(x.k==='good'?'good':'na'),esc(x.t))} ${gradeTag(x.w)}<div class="sm">${x.x}</div>${x.w&&WHY[x.w]?`<details class="why"><summary>${L('这条是什么、证据是什么','What it is and the evidence')}</summary>${WHY[x.w]}<br><b>${L('证据：','Evidence: ')}</b>${esc((GRADE[x.w]||[])[1]||'')}</details>`:''}</div></div>`;
   const all=checks(c);return `<h3>${L('进判定（已验证或流程规则）','Counted (verified or process rules)')}</h3>`+all.filter(x=>HARD.has(x.w)).map(row).join('')+`<h3 style="margin-top:10px">${L('只作提示（没验证过，不进判定）','Info only (unverified, not counted)')}</h3>`+all.filter(x=>!HARD.has(x.w)).map(row).join('')})()}
  <div class="sm" style="margin-top:6px">${L('判定只用上半部分：有一条不过就是“有硬条件未过”；没有不过但有一条没写或没数据，是“条件未齐”；都过了才是“条件齐备”——只代表可以进入人工建仓评估，不是买入信号。下半部分没验证过，只摆数据。','Only the upper block is counted: any failure → “hard condition failing”; something missing → “incomplete”; all pass → “conditions met” (ready for manual review, not a buy signal). The lower block is unverified and shown for information only.')}</div>
  <div class="sm" style="margin-top:6px">${L('失效规则（研究框架原文 · 作者自用规则，不是给读者的建议，不在此页判定）：90 天内无 T1 信号减半；较平均成本 −30% 清仓；BTC 收盘跌破本轮最低收盘停止加仓。埋伏仓不宜用窄止损（点火前回撤中位 −11.5%，最深 −23%）。','Exit rules (research framework, the author’s own rules — not advice to readers; not judged here): halve if no T1 signal within 90 days; exit at −30% vs average cost; stop adding if BTC closes below the cycle low. Ambush positions should not use tight stops (pre-ignition pullback median −11.5%, worst −23%).')}</div></div></div>`;
  h+=`<div class="cgrid g2"><div class="ccard"><h2>${L('风险提示 · 证伪 / 降级条件','Risk · falsification / downgrade')}</h2>${man.length?man.map(f=>`<div class="mod mod1"><div>${stat(f.k,esc(f.t))}<div class="sm">${esc(f.x)}</div></div></div>`).join(''):''}${rk.map(f=>`<div class="mod mod1"><div>${stat('serious',esc(f.cat)+'：'+esc(f.t))}<div class="sm">${L('人工登记','manual log')} ${esc(f.asof)}</div></div></div>`).join('')}${!man.length&&!rk.length?`<div class="empty">${L('尚未登记。','Nothing logged yet.')}</div>`:''}</div>
  <div class="ccard"><h2>${c.sym} ${L('相关消息','alerts')}</h2>${ALL(true).filter(e=>e.s===k).map(alertHTML).join('')||`<div class="empty">${L('暂无。','None.')}</div>`}</div></div>`;
  setTimeout(()=>drawCoin(c),0);
  if(!ROT)fetch(root.dataset.rot+'?v='+VER).then(r=>r.json()).then(x=>{ROT=x;const el=$('#rotc');if(el)el.innerHTML=rotCard(c)}).catch(()=>{});
  return h;
}
/* 选币卡片（《核心选币方法论》§5 末尾格式）：研究笔记里已有的自动带入，没有的写“未写”，不编 */
function cardFields(c){
  const today=D.last_complete_day, ev=(MAN.events||[]).filter(e=>e.s===c.sym&&e.d>today).sort((a,b)=>a.d.localeCompare(b.d));
  const u=c.unlock, fl=(MAN.fals||{})[c.sym]||[], card=(MAN.cards||{})[c.sym]||{};
  const f=(k,auto)=>card[k]?{v:card[k],ok:1}:auto?{v:auto,auto:1}:{v:''};
  return [
   ['one',L('一句话','One line'),'①',f('one',c.pos)],
   ['moat',L('卡位与对手','Position & rivals'),'②',f('moat','')],
   ['bear',L('反向逻辑','Bear case'),'②',f('bear','')],
   ['capture',L('价值捕获','Value capture'),'③',f('capture',c.note?(c.note+(nz(c.hshare)?L(`（DefiLlama：30 日持有人收入占协议收入 ${c.hshare.toFixed(0)}%）`,` (DefiLlama holder share ${c.hshare.toFixed(0)}%)`):'')):'')],
   ['supply',L('解锁与筹码日历','Unlocks & supply calendar'),'④',f('supply',[u?u.note:(c.under5?L('已查：30 日内无 ≥5% 解锁','checked: no ≥5% unlock in 30d'):''),...(MAN.risks||[]).filter(r=>r.s===c.sym&&r.cat==='资金 / 供给').map(r=>r.t)].filter(Boolean).join('；'))],
   ['driver',L('驱动类型与阶段','Driver type & stage'),'⑤',f('driver',c.stage?L(`叙事阶段：${c.stage}（还没按 1a / 1b / 1c、T0 / T1 / T2 归类）`,`Narrative stage: ${c.stage} (not yet classed 1a/1b/1c, T0/T1/T2)`):'')],
   ['catalyst',L('时间型催化剂','Dated catalysts'),'',f('catalyst',ev.map(e=>e.d+' '+e.t).join('；'))],
   ['t1',L('T1 触发','T1 trigger'),'',f('t1','')],
   ['fals',L('证伪条件','Falsification'),'',f('fals',fl.map(x=>x.t).join('；'))],
   ['next',L('下一检查日','Next check'),'',f('next','')],
   ['attention',L('注意力与认知差','Attention & perception gap'),'⑥',f('attention','')]];
}
function sixCard(c){
  const fs=cardFields(c), q=[...new Set(fs.filter(x=>x[2]).map(x=>x[2]))], done=q.filter(n=>fs.filter(x=>x[2]===n).every(x=>x[3].ok)), auto=fs.filter(x=>x[3].auto).length;
  const cell=v=>v.ok?esc(v.v):v.auto?`${esc(v.v)} <span class="tg" title="${L('从研究笔记自动带入，还没核对','pre-filled from notes, not reviewed')}">${L('自动带入','pre-filled')}</span>`:`<span class="sm" style="color:var(--warn)">${L('未写','not written')}</span>`;
  return `<table class="rt"><tbody>${fs.map(x=>`<tr><td style="width:34%">${x[2]?`<span class="sm">${x[2]}</span> `:''}${x[1]}</td><td>${cell(x[3])}</td></tr>`).join('')}</tbody></table>
  <div class="sm" style="margin-top:6px">${L(`六问核对过 ${done.length} / 6；另有 ${auto} 栏是从研究笔记自动带入的草稿（标“自动带入”），不算答完。带圈号的是六问对应的栏。核对后的答案写进 core/core_config.json 的 cards。`,`${done.length}/6 questions reviewed; ${auto} cells are drafts pre-filled from notes and do not count.`)}</div>`;
}
function treasCard(c){
  const t=c.treasury; if(!t)return `<div class="empty">${L('DefiLlama 没有这个协议的国库数据。','No treasury data on DefiLlama.')}</div>`;
  return `<table class="kv"><tbody><tr><td>${L('国库总额','Total')}</td><td><b>$${fmtU(t.total)}</b></td></tr><tr><td>${L('其中自家代币','Own token')}</td><td>$${fmtU(t.own)}（${nz(t.own_pct)?t.own_pct.toFixed(0)+'%':'—'}）</td></tr>
  <tr><td>${L('其余（稳定币 / 主流币等）','Other (stables / majors)')}</td><td>$${fmtU(t.other)}</td></tr>${c.val&&c.val.mcap?`<tr><td>${L('非自家代币部分 ÷ 市值','Non-own treasury ÷ mcap')}</td><td>${(t.other/c.val.mcap*100).toFixed(1)}%</td></tr>`:''}</tbody></table>
  <div class="sm" style="margin-top:6px">${L('自家代币占比高的国库，币价跌时会一起缩水；“其余”部分才是真正的弹药。DefiLlama，每周更新。','A treasury heavy in its own token shrinks with the price; the “other” part is the real buffer. DefiLlama, weekly.')}</div>`;
}
function devCard(c){
  const d=c.dev; if(!d)return `<div class="empty">${L('DefiLlama 没有登记这个协议的 GitHub。','No GitHub org listed on DefiLlama.')}</div>`;
  if(d.pending)return `<div class="empty">${L(`待接入：GitHub 组织 ${esc((d.orgs||[]).join('、'))}，下一次日更（Actions 带 GitHub 权限）开始取。`,`Pending: GitHub org ${esc((d.orgs||[]).join(', '))}; starts with the next daily run.`)}</div>`;
  return `<table class="kv"><tbody><tr><td>${L('近 30 天提交过代码的人','Developers with commits, 30d')}</td><td><b>${d.devs30}</b>（${L('前 30 天','prior 30d')} ${d.devs_prev30}）</td></tr><tr><td>${L('近 30 天提交数','Commits, 30d')}</td><td>${d.commits30}</td></tr>
  <tr><td>${L('统计范围','Scope')}</td><td class="sm">${esc((d.orgs||[]).join('、'))} · ${L(`最近活跃的 ${d.repos} 个公开仓库`,`${d.repos} most recently active public repos`)}</td></tr></tbody></table>
  <div class="sm" style="margin-top:6px">${L('按作者去重、剔除机器人；只看公开仓库，闭源开发看不到。每周更新。','Unique authors, bots removed; public repos only. Weekly.')}</div>`;
}
function volCard(c){
  const r=c.vrank; if(!r)return `<div class="empty">${L('不在币安成交额榜统计范围（或无现货 USDT 交易对）。','Not in the Binance volume universe.')}</div>`;
  const vb=D.market&&D.market.vol;
  return `<table class="kv"><tbody><tr><td>${L('合并排名（现货 + 永续）','Combined rank (spot + perps)')}</td><td><b>#${r.cur||'—'}</b>（${vb?vb.last_day:''}）</td></tr>
  <tr><td>${L('现货 / 永续 单独排名','Spot / perp rank')}</td><td>${r.spot?'#'+r.spot:'—'} / ${r.fut?'#'+r.fut:'—'}</td></tr>
  <tr><td>${L(`近 ${vb?vb.window_days:90} 天排名中位 / 最好`,`Median / best rank (${vb?vb.window_days:90}d)`)}</td><td>#${r.med} / #${r.best}</td></tr>
  <tr><td>${L('进前 30 的天数','Days in top 30')}</td><td>${r.d30} / ${vb?vb.window_days:90}</td></tr>
  <tr><td>${L('近 30 天永续成交占比','Perp share of volume (30d)')}</td><td>${nz(r.fut_share_30d)?r.fut_share_30d.toFixed(0)+'%':'—'}</td></tr></tbody></table>
  <div class="sm" style="margin-top:6px">${L('排名代表流动性与热度，不是买入信号。','Rank reflects liquidity and attention, not a buy signal.')}</div>`;
}
function drawCoin(c){
  const go=s=>{
    const ps=s.price;
    if(ps){lineChart($('#ch1'),ps.dates,[{n:L('收盘价','Close'),c:'var(--s1)',v:ps.close},{n:'MA200',c:'var(--s2)',v:ps.ma200,w:1.5,dash:true}],{yf:fmtPx,h:210,title:'price'});
      lineChart($('#ch2'),ps.dates,[{n:L('成交额','Volume'),c:'var(--s1)',v:ps.vol,w:1.1},{n:L('7 日均','7d avg'),c:'var(--s2)',v:sma(ps.vol,7),w:2}],{h:210,zero:true,title:'volume'})}
    else{$('#ch1').innerHTML=`<div class="empty">${L('无币安现货日线。','No Binance spot candles.')}</div>`;$('#ch2').innerHTML=''}
    const f=s.fees;
    if(f){const ser=[{n:L('手续费','Fees'),c:'var(--s1)',v:f.fees,w:1.6}];if(f.revenue.some(nz))ser.push({n:L('协议收入','Revenue'),c:'var(--s2)',v:f.revenue});if(f.holders.some(nz))ser.push({n:L('持有人收入','Holder revenue'),c:'var(--s3)',v:f.holders});if(f.supply&&f.supply.some(nz))ser.push({n:L('供给侧收入','Supply-side'),c:'var(--s7)',v:f.supply,w:1.2,dash:true});lineChart($('#ch3'),f.dates,ser,{h:210,zero:true,title:'fees'})}
    else $('#ch3').innerHTML=`<div class="empty">${L('没有协议收入数据（DefiLlama 无此协议的费用口径）。','No fee / revenue data on DefiLlama.')}</div>`;
    if($('#ch6')){if(s.users)lineChart($('#ch6'),s.users.dates,[{n:L('日活','DAU'),c:'var(--s1)',v:s.users.vals,w:1.3},{n:L('7 日均','7d avg'),c:'var(--s2)',v:sma(s.users.vals,7),w:2}],{h:190,zero:true,title:'users'});else $('#ch6').innerHTML=`<div class="empty">${L('DefiLlama 没有这个协议的日活数据。','No active-user data on DefiLlama.')}</div>`}
    if(s.act&&$('#ch4'))lineChart($('#ch4'),s.act.dates,[{n:s.act.label==='TVL'?'TVL':L('日成交额','Daily volume'),c:'var(--s1)',v:s.act.vals},{n:L('7 日均','7d avg'),c:'var(--s2)',v:sma(s.act.vals,7),w:1.8}],{h:210,title:'activity'});
  };
  if(SER[c.sym])go(SER[c.sym]); else fetch(`${sdir}${c.sym}.json?v=${VER}`).then(r=>r.json()).then(s=>{SER[c.sym]=s;if(location.hash.slice(1)==='coin/'+c.sym)go(s)}).catch(()=>{});
  const hd=()=>{const h=(HIST||[]).filter(x=>x.coins[c.sym]);const el=$('#ch5');if(!el)return;
    if(h.length<2){el.innerHTML=`<div class="empty">${L(`记录中：已有 ${h.length} 天，满 2 天出图。`,`Recording: ${h.length} day(s) so far; chart appears from day 2.`)}${h.length?` ${L('今天','Today')}：${L('合并成交额排名','volume rank')} #${h[0].coins[c.sym].vrank??'—'}`:''}</div>`;return}
    lineChart(el,h.map(x=>x.date),[{n:L('合并成交额排名','Volume rank'),c:'var(--s1)',v:h.map(x=>x.coins[c.sym].vrank),dot:true}],{h:170,inv:true,yf:v=>'#'+v.toFixed(0),title:'rank'})};
  if(HIST)hd(); else fetch(hsrc+'?v='+VER).then(r=>r.json()).then(x=>{HIST=x;hd()}).catch(()=>{});
}
function supplyCard(c){
  const s=c.supply,u=c.unlock,fh=c.fees.holders;
  let h=`<div class="ccard"><h2>${L('代币经济学 · 供给与解锁','Tokenomics · supply & unlocks')}</h2><div class="cgrid g2" style="gap:18px;margin:0"><div><h3>${L('供给结构','Supply')}</h3>`;
  if(s){h+=`<table class="kv"><tbody><tr><td>${L('流通量','Circulating')}</td><td>${fmtU(s.circ)}</td></tr><tr><td>${L('总量（扣除销毁）','Total (net of burns)')}</td><td>${fmtU(s.total)}</td></tr>${s.max&&s.max!==s.total?`<tr><td>${L('最大供给','Max')}</td><td>${fmtU(s.max)}</td></tr>`:''}
  <tr><td>${L('流通率','Circulating ratio')}</td><td>${nz(s.circ_ratio)?s.circ_ratio.toFixed(1)+'%':'—'}</td></tr><tr><td>${L('未流通余量 / 流通量','Locked overhang / circulating')}</td><td>${nz(s.overhang_pct)?s.overhang_pct.toFixed(1)+'%':'—'}</td></tr></tbody></table>
  <div class="sm" style="margin-top:6px">${L('未流通余量大，说明未来稀释空间大；它不等于马上会卖。数据：CoinGecko。','A large overhang means room for dilution, not an imminent sale. Source: CoinGecko.')}</div>`}
  else h+=`<div class="empty">${L('无供给数据。','No supply data.')}</div>`;
  h+=`</div><div><h3>${L('解锁 / 增发（30 日）','Unlocks / emissions (30d)')}</h3>`;
  if(u){h+=`<table class="kv"><tbody><tr><td>${L('按条款','Per schedule')}</td><td>${u.tokens?fmtU(u.tokens,2)+' · '+fmtU(u.usd)+(nz(u.pct_circ)?' · '+u.pct_circ.toFixed(2)+'%':''):L('无待解锁','none pending')}</td></tr>
  ${u.actual_tokens!=null?`<tr><td>${L('近月实际领取','Actual last month')}</td><td>${fmtU(u.actual_tokens)} · ${fmtU(u.actual_usd)}</td></tr>`:''}
  ${nz(u.cover_paper)?`<tr><td>${L('30 日持有人收入 ÷ 条款解锁价值','30d holder rev ÷ scheduled unlock')}</td><td>${(u.cover_paper*100).toFixed(0)}%</td></tr>`:''}
  ${u.actual_tokens!=null&&nz(u.cover)?`<tr><td>${L('30 日持有人收入 ÷ 实际领取价值','30d holder rev ÷ actual claim')}</td><td>${(u.cover*100).toFixed(0)}%</td></tr>`:''}</tbody></table>
  <div class="sm" style="margin-top:6px">${esc(u.note)}${u.actual_note?'<br>'+esc(u.actual_note):''}<br>${L('来源','Source')}：${esc(u.src)} · ${esc(u.lvl)}${u.dated?'':L(' · 日期未精确到天',' · date not exact')}</div>`}
  else h+=`<div class="empty">${c.under5?L('已查：30 日内未见 ≥5% 流通量解锁，具体日期和数量未取。','Checked: no ≥5% float unlock in 30 days; exact figures not fetched.'):L('未登记，不当作“没有”。','Not logged; not the same as “none”.')}</div>`;
  return h+`</div></div></div>`;
}
function alerts(){
  const today=D.last_complete_day; const ev=(MAN.events||[]).filter(e=>e.d>today).sort((a,b)=>a.d.localeCompare(b.d));
  const cats={}; (MAN.risks||[]).forEach(r=>{(cats[r.cat]=cats[r.cat]||[]).push(r)});
  return `<div class="ccard"><h2>${L('未来催化剂 / 解锁日历','Upcoming catalysts / unlocks')}</h2>${ev.map(alertHTML).join('')||`<div class="empty">${L('暂无。','None.')}</div>`}<div class="sm" style="margin-top:6px">${L('月度循环的解锁（HYPE 约每月 6 日、PUMP 约每月 12 日、MORPHO 约每月 21 日、ETHFI 每日线性）见各标的详情页。','Monthly unlocks (HYPE ~6th, PUMP ~12th, MORPHO ~21st, ETHFI daily) are on each asset page.')}</div></div>
  <div class="ccard"><h2>${L('风险提示 · 自动规则 + 人工登记','Risk alerts · rules + manual log')}</h2><div class="sm" style="margin-bottom:6px">${L('自动规则：收入、量能、回撤、RSI、业务量、R3（价格跑在收入前面）、解锁覆盖。人工登记：治理、升级、解锁日历。每条标来源和证据等级。','Rules: revenue, volume, drawdown, RSI, activity, R3 (price ahead of revenue), unlock coverage. Manual: governance, upgrades, unlocks. Each line shows source and evidence grade.')}</div>${ALL().map(alertHTML).join('')}</div>
  <div class="ccard"><h2>${L('长期风险记录（团队 / 法律 / 安全 / 资金）','Standing risks (team / legal / security / supply)')}</h2>${Object.keys(cats).map(k=>`<h3 style="margin-top:8px">${esc(k)}</h3>`+cats[k].map(r=>`<div class="alert"><div class="d">${esc(r.asof)}</div><div><a data-go="coin/${esc(r.s)}"><b>${esc(r.s)}</b></a> <span class="sm" style="color:var(--ink2)">${esc(r.t)}</span></div></div>`).join('')).join('')}</div>`;
}
function findings(){
  return `<div class="ccard find"><h2>${L('重大发现看板','Key findings')}</h2><div class="sm" style="margin-bottom:8px">${L('滚动更新，只放“会改变判断”的信号，全部为事实记录，不含买卖建议。','Rolling log of signals that would change a view; facts only, no trade advice.')}${EN?' Entries are in Chinese.':''}</div>
  ${(MAN.findings||[]).map(f=>`<h3 style="margin-top:14px">${esc(f.d)} · ${esc(f.title)}</h3><ul>${f.items.map(x=>`<li>${esc(x)}</li>`).join('')}</ul>`).join('')}</div>`;
}
let mSort='qv30',mDir=-1,mF='all';
function market(){
  const M=D.market; if(!M)return `<div class="ccard empty">${L('全市场数据未取到。','Market data missing.')}</div>`;
  const B=M.bench,R=M.rows;
  const MCOLS=[['r7',L('7 日','7d'),x=>x.r7],['r30',L('30 日','30d'),x=>x.r30],['r90',L('90 日','90d'),x=>x.r90],['dd120',L('距 120 日高','vs 120d high'),x=>x.dd120],['vsMA200',L('距 MA200','vs MA200'),x=>x.vsMA200],['vol7v30',L('量能 7v30','Vol 7v30'),x=>x.vol7v30],['qv30',L('30 日均现货成交额','30d avg spot volume'),x=>x.qv30],['vrank',L('合并成交额排名','Volume rank'),x=>x.vrank]];
  const kp=(l,k)=>`<div class="ccard kpi"><div class="l">${l}</div><div class="v ${cls(B[k].ew_med)}">${fmtP(B[k].ew_med)}</div><div class="s">BTC ${fmtP(B[k].btc)} · ${L('等权均值','EW mean')} ${fmtP(B[k].ew_mean)}</div></div>`;
  let rows=R.filter(x=>x.sym!=='BTC'&&(mF==='all'||(mF==='pool'&&x.pool)||(mF==='watch'&&x.watch)||(mF==='non'&&!x.pool&&!x.watch)));
  const col=MCOLS.find(c=>c[0]===mSort); rows.sort((a,b)=>{const x=col[2](a),y=col[2](b);if(!nz(x))return 1;if(!nz(y))return -1;return (x-y)*(mSort==='vrank'?-mDir:mDir)});
  const pill=(v,t)=>`<span class="pill ${mF===v?'on':''}" data-mf="${v}">${t}</span>`;
  const chip=s=>{const x=R.find(r=>r.sym===s);return `<span class="chip ${x&&x.pool?'in':''}" ${C[s]?`data-go="coin/${esc(s)}"`:''}>${esc(s)} ${x?fmtP(x.r30,0):''}</span>`};
  const ms=M.miss, np=R.filter(x=>x.pool).length;
  const bs=M.basket_src||{};
  const bnote=bs.src==='leg'?L(`等权篮子 = 宏观页「山寨整体」同一个篮子（${M.n_basket} 个币：币安成交额前 50 名进篮、跌出 75 名出篮，每月 1 日重排，不含 BTC / ETH / 稳定币 / 代币化股票）。<a href="/macro/">去宏观页看山寨整体涨跌腿 →</a>`,`Equal-weight basket = the same basket as “Altcoins overall” on the Macro page (${M.n_basket} coins: enter at Binance volume top 50, leave below 75, rebalanced monthly; ex BTC/ETH/stables/tokenized stocks). <a href="/en/macro/">Macro page →</a>`)
    :bs.src==='fallback'?L('今天日更读宏观页山寨篮子（data/leg/leg_latest.json）失败，临时用 USDT 现货成交额前 50 代替，失败原因见“口径与规则”底部。','The macro basket file failed to load in today’s run; fell back to the top 50 by USDT spot volume.'):'';
  return `${bnote?`<div class="note" style="background:var(--cool-bg);border-color:var(--cool-bd)">${bnote}</div>`:''}<div class="cgrid g4">${kp(L(`等权篮子 7 日（中位，${M.n_basket} 个币）`,`EW basket 7d (median, ${M.n_basket} coins)`),'r7')}${kp(L('等权篮子 30 日（中位）','EW basket 30d (median)'),'r30')}${kp(L('等权篮子 90 日（中位）','EW basket 90d (median)'),'r90')}
  <div class="ccard kpi"><div class="l">${L('观测池 对 篮子里的池外（中位）','Pool vs non-pool in basket (median)')}</div><div class="v" style="font-size:15px;line-height:1.55">30${L('日','d')} ${fmtP(B.r30.pool_med)} / ${fmtP(B.r30.non_med)}<br>90${L('日','d')} ${fmtP(B.r90.pool_med)} / ${fmtP(B.r90.non_med)}</div><div class="s">${L(`篮子里有 ${B.r30.n_pool} 个池内币；池是事后选的，90 日差距含后视偏差`,`${B.r30.n_pool} pool coins in basket; the pool was picked after the fact`)}</div></div></div>
  <div class="ccard"><h3>${L('错过记录：篮子里近 30 日最强前 15（看相对强弱）','Missed list: top 15 in the basket by 30d return')}</h3><div class="chips" style="margin:6px 0 8px">${ms.top15_30d.map(chip).join('')}</div>
  <div class="sm">${L(`前 15 里在观测池的：${ms.in_pool.join('、')||'无'}。绿框 = 观测池。近 7 日最强前 10：`,`In the pool: ${ms.in_pool.join(', ')||'none'}. Green border = pool. Top 10 over 7d: `)}${ms.top10_7d.map(esc).join('、')}。${L('每天重算；连续几周看，才能回答“只盯有收入的币会不会漏涨幅”。','Recomputed daily; only weeks of data can tell whether the pool misses the movers.')}</div></div>
  <div class="ccard"><div class="filters"><span class="sm">${L('范围','Scope')}</span>${pill('all',L('全部','All'))}${pill('pool',L('观测池','Pool'))}${pill('watch',L('观察标的','Watch'))}${pill('non',L('池外','Others'))}<span class="sm">${L(`现货成交额前 ${R.length} · 币安日线 · ${M.date}`,`Top ${R.length} by spot volume · Binance daily · ${M.date}`)}</span></div>
  <div class="scroll"><table><thead><tr><th>${L('标的','Asset')}</th><th>${L('收入线索（30 日）','Revenue clue (30d)')}</th>${MCOLS.map(c=>`<th data-ms="${c[0]}" class="${mSort===c[0]?'sorted':''}">${c[1]}${mSort===c[0]?(mDir<0?' ↓':' ↑'):''}</th>`).join('')}</tr></thead><tbody>`+
  rows.map(x=>`<tr ${C[x.sym]?`data-go="coin/${esc(x.sym)}"`:''}><td><b>${esc(x.sym)}</b>${ldTag(x.sym)}${x.pool?`<span class="tg pool">${L('观测池','Pool')}</span>`:x.watch?`<span class="tg">${L('观察','Watch')}</span>`:''}</td><td class="sm">${nz(x.rev30)&&x.rev30>0?'$'+fmtU(x.rev30,1):'—'}</td>
  <td class="${cls(x.r7)}">${fmtP(x.r7)}</td><td class="${cls(x.r30)}">${fmtP(x.r30)}</td><td class="${cls(x.r90)}">${fmtP(x.r90)}</td><td class="${cls(x.dd120)}">${fmtP(x.dd120)}</td><td class="${cls(x.vsMA200)}">${fmtP(x.vsMA200)}</td><td class="${cls(x.vol7v30)}">${fmtP(x.vol7v30)}</td><td>${fmtU(x.qv30,1)}</td><td>${x.vrank?'#'+x.vrank:'—'}</td></tr>`).join('')+`</tbody></table></div>
  <div class="sm" style="margin-top:8px">${L('币安现货 USDT 交易对，按 30 日均成交额取前列；已剔除稳定币、黄金、包装币和代币化美股 / ETF。收入线索 = DefiLlama 协议名单按代币符号匹配的近 30 日协议收入，待核；链本身的手续费（如 TRX）不等于持币人收入。近期涨幅不加分（规则 R4），这页用来防漏和对照基准，不是追涨清单。',
  'Binance USDT spot pairs ranked by 30-day average volume; stablecoins, gold, wrapped tokens and tokenized stocks/ETFs removed. Revenue clue = DefiLlama protocol revenue matched by ticker (unverified); chain fees (e.g. TRX) are not holder revenue. Recent gains earn no points (R4): this page is a benchmark and a miss-check, not a momentum list.')}</div></div>`;
}
const VTAG={regular:[L('常客','Regular'),L('近 90 天里至少 80% 的日子在前 30','top 30 on ≥80% of the last 90 days')],
 entrant:[L('新进榜','New entrant'),L('之前很少进前 30（≤ 3 天），最近 7 天进了 ≥ 2 次，现在在前 50','rarely top 30 before (≤3 days), ≥2 times in the last 7, now top 50')],
 exit:[L('掉榜','Dropped'),L('之前一半以上日子在前 30，最近 7 天一次没进','top 30 on half the earlier days, none in the last 7')],
 new:[L('新上','New listing'),L('90 天窗口内才开始有成交','started trading inside the 90-day window')]};
const vtagHTML=ts=>(ts||[]).map(t=>`<span class="tg vt-${t}" title="${esc(VTAG[t][1])}">${VTAG[t][0]}</span>`).join('');
let vF='all',vSort='cur',vDir=1,vN=100;
function volume(){
  const V=D.market&&D.market.vol; if(!V)return `<div class="ccard empty">${L('成交额榜未取到。','Volume board missing.')}</div>`;
  const VC=[['cur',L('合并排名','Rank'),x=>x.cur,1],['spot',L('现货排名','Spot'),x=>x.spot,1],['fut',L('合约排名','Futures'),x=>x.fut,1],['med',L('90 天中位','90d median'),x=>x.med,1],
   ['d30',L('进前 30 天数','Days top-30'),x=>x.d30,-1],['fs',L('合约占比 30 日','Futures share 30d'),x=>x.fut_share_30d,-1],['qv',L('当日成交额','Day volume'),x=>x.qv_today,-1],['qv30',L('30 日日均','30d avg'),x=>x.qv30,-1]];
  let rows=V.rows.filter(x=>vF==='all'?x.cur&&x.cur<=150:vF==='pool'?C[x.sym]:(x.tags||[]).includes(vF));
  const col=VC.find(c=>c[0]===vSort); rows.sort((a,b)=>{const x=col[2](a),y=col[2](b);if(!nz(x))return 1;if(!nz(y))return -1;return (x-y)*vDir});
  const more=rows.length>vN; rows=rows.slice(0,vN);
  const cnt=V.counts||{}; const pill=(v,t,n)=>`<span class="pill ${vF===v?'on':''}" data-vf="${v}">${t}${n!=null?` <b>${n}</b>`:''}</span>`;
  const cov=V.coverage||{};
  return `<div class="cgrid g4"><div class="ccard kpi"><div class="l">${L('币安全市场当日成交额（现货 + 合约）','Binance total volume (spot + futures, day)')}</div><div class="v">$${fmtU(V.total_today)}</div><div class="s">${V.last_day}（UTC）</div></div>
  <div class="ccard kpi"><div class="l">${L('其中合约占比','Futures share')}</div><div class="v">${nz(V.market_fut_share_pct)?V.market_fut_share_pct.toFixed(1)+'%':'—'}</div><div class="s">${L(`覆盖 ${V.universe.coins} 个币`,`${V.universe.coins} coins covered`)}</div></div>
  <div class="ccard kpi"><div class="l">${L('新进榜 / 掉榜','Entrants / dropped')}</div><div class="v">${cnt.entrant||0} / ${cnt.exit||0}</div><div class="s">${L(`常客 ${cnt.regular||0} 个 · 窗口 ${V.window_days} 天`,`${cnt.regular||0} regulars · ${V.window_days}-day window`)}</div></div>
  <div class="ccard kpi"><div class="l">${L('观测池在榜','Pool coins on the board')}</div><div class="v">${V.rows.filter(x=>C[x.sym]&&x.cur&&x.cur<=50).length} / ${SYMS.length}</div><div class="s">${L('进合并前 50 的观测 / 观察标的','pool / watch names in the top 50')}</div></div></div>
  <div class="ccard"><div class="filters"><span class="sm">${L('筛选','Filter')}</span>${pill('all',L('前 150','Top 150'))}${pill('regular',VTAG.regular[0],cnt.regular)}${pill('entrant',VTAG.entrant[0],cnt.entrant)}${pill('exit',VTAG.exit[0],cnt.exit)}${pill('new',VTAG.new[0],cnt.new)}${pill('pool',L('观测池 + 观察','Pool + watch'))}</div>
  <div class="scroll"><table><thead><tr><th>${L('币','Coin')}</th><th style="text-align:left">${L('标签','Tags')}</th>${VC.map(c=>`<th data-vs="${c[0]}" class="${vSort===c[0]?'sorted':''}">${c[1]}${vSort===c[0]?(vDir>0?' ↑':' ↓'):''}</th>`).join('')}<th>${L('近 30 天排名','Rank 30d')}</th></tr></thead><tbody>`+
  rows.map(x=>`<tr ${C[x.sym]?`data-go="coin/${esc(x.sym)}"`:''}><td><b>${esc(x.sym)}</b>${ldTag(x.sym)}${C[x.sym]?`<span class="tg ${C[x.sym].track==='pool'?'pool':''}">${C[x.sym].track==='pool'?L('观测池','Pool'):L('观察','Watch')}</span>`:''}</td><td style="text-align:left">${vtagHTML(x.tags)}</td>
  <td><b>${x.cur?'#'+x.cur:'—'}</b></td><td>${x.spot?'#'+x.spot:'—'}</td><td>${x.fut?'#'+x.fut:'—'}</td><td>#${x.med}</td><td>${x.d30}</td><td>${nz(x.fut_share_30d)?x.fut_share_30d.toFixed(0)+'%':'—'}</td><td>${fmtU(x.qv_today,1)}</td><td>${fmtU(x.qv30,1)}</td><td>${spark((x.spark||[]).map(r=>r?-r:null),90,24,'var(--s3)')}</td></tr>`).join('')+`</tbody></table></div>
  ${more?`<div style="margin-top:8px"><span class="pill" data-vmore="1">${L('显示更多','Show more')}</span></div>`:''}
  <details class="why" style="margin-top:10px"><summary>${L('这张榜怎么算的','How this board is built')}</summary>
  ${L(`<p>一个币的成交额 = 币安上这个币<b>所有市场</b>当天（UTC）成交额之和，折成美元：</p><ul class="plain"><li>现货：全部计价对（${(cov.quotes||[]).join('、')}），计价币按当天收盘折美元，稳定币也按它自己对 USDT 的价格折；</li><li>合约：U 本位（USDT、USDC 保证金，永续 + 交割，共 ${(cov.contracts||{}).um||'—'} 个）+ 币本位（${(cov.contracts||{}).cm||'—'} 个，按标的币数 × 当天收盘折美元）；1000PEPE 这类按 1 枚口径并回原币。</li></ul><p>和币安 App 里的“成交额榜”不完全一样：App 是按<b>单个交易对</b>、滚动 24 小时排的；这里按<b>币</b>把所有交易对加起来、按 UTC 自然日算，才能连续比 90 天。已剔除稳定币、法币、黄金、包装币和代币化美股 / ETF；合约公开归档不带标的类型，所以只算币安现货有交易对的币（只有合约、没有现货的币不进榜）。合约数据比现货晚一天，榜单日期取两者都有的最近一天。排名代表流动性与热度，不是买入信号。</p>`,
  `<p>A coin’s volume = the sum of <b>all its Binance markets</b> for the UTC day, in USD: spot across every quote (${(cov.quotes||[]).join(', ')}), converted at that day’s close; USDⓈ-M futures (USDT and USDC margined, perpetual + delivery) and COIN-M (base volume × close); 1000PEPE-style contracts merged back. Unlike the Binance app ranking (per trading pair, rolling 24h), this is per coin and per UTC day so 90 days can be compared. Stablecoins, fiat, gold, wrapped tokens and tokenized stocks/ETFs are removed; only coins with a Binance spot market are ranked. Rank reflects liquidity and attention, not a buy signal.</p>`)}</details></div>`;
}
let rF='all',rSort='r30',rDir=-1;
const RCLS={lead:[L('龙头','Leader'),'var(--chart-1)'],fade:[L('先行后掉队','Early, faded'),'var(--warn)'],follow:[L('后发跟涨','Late follower'),'var(--cool)'],lag:[L('落后','Laggard'),'var(--muted)']};
function rotation(){
  if(!ROT){fetch(root.dataset.rot+'?v='+VER).then(r=>r.json()).then(x=>{ROT=x;if(location.hash.startsWith('#rotation'))render()}).catch(()=>{});return `<div class="ccard empty">${L('加载中…','Loading…')}</div>`}
  const M=ROT.meta,R=ROT.coins.filter(x=>x.sym!=='BTC');
  const cnt=k=>R.filter(x=>x.cls===k).length; const pc=x=>fmtP(nz(x)?x*100:null,0);
  const med=a=>{a=a.filter(nz).sort((x,y)=>x-y);return a.length?a[Math.floor(a.length/2)]:null};
  // scatter: x = 锚点前相对 BTC，y = 锚点后 30 天
  const W=640,H=330,pl=46,pr=12,pt=10,pb=30; const xs=R.map(x=>x.pre_rel*100),ys=R.map(x=>x.r30*100);
  const clip=(v,a,b)=>Math.max(a,Math.min(b,v)); const xlo=-60,xhi=60,ylo=-40,yhi=200;
  const X=v=>pl+(clip(v,xlo,xhi)-xlo)/(xhi-xlo)*(W-pl-pr), Y=v=>pt+(1-(clip(v,ylo,yhi)-ylo)/(yhi-ylo))*(H-pt-pb);
  let g='';[ylo,0,50,100,150,yhi].forEach(v=>{g+=`<line x1="${pl}" x2="${W-pr}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--grid)"/><text x="${pl-5}" y="${Y(v)+4}" text-anchor="end" font-size="10" fill="var(--muted)">${v}%</text>`});
  [-60,-30,0,30,60].forEach(v=>{g+=`<text x="${X(v)}" y="${H-12}" text-anchor="middle" font-size="10" fill="var(--muted)">${v>0?'+':''}${v}pp</text>`});
  g+=`<line x1="${X(10)}" x2="${X(10)}" y1="${pt}" y2="${H-pb}" stroke="var(--muted)" stroke-dasharray="4 3"/><line x1="${pl}" x2="${W-pr}" y1="${Y(M.btc_r30*100)}" y2="${Y(M.btc_r30*100)}" stroke="var(--muted)" stroke-dasharray="4 3"/>`;
  g+=R.map(x=>`<circle cx="${X(x.pre_rel*100).toFixed(1)}" cy="${Y(x.r30*100).toFixed(1)}" r="${C[x.sym]?5:3.6}" fill="${RCLS[x.cls][1]}" opacity=".8" stroke="${C[x.sym]?'var(--ink)':'none'}"><title>${esc(x.sym)}｜${RCLS[x.cls][0]}｜${L('锚点前相对 BTC','pre-anchor vs BTC')} ${fmtP(x.pre_rel*100,0)}pp｜${L('锚点后 30 天','30d after')} ${fmtP(x.r30*100,0)}</title></circle>`).join('');
  const RC=[['r30',L('锚点后 30 天','30d after'),x=>x.r30],['pre_rel',L('锚点前相对 BTC','Pre vs BTC'),x=>x.pre_rel],['ret_end',L('区间收益','Window return'),x=>x.ret_end],['max_rally',L('区间最大涨幅','Max rally'),x=>x.max_rally],['from_peak',L('高点至今','From peak'),x=>x.from_peak],['comp',L('综合分','Composite'),x=>x.comp],['rank',L('市值排名','Mcap rank'),x=>x.rank]];
  let rows=R.filter(x=>rF==='all'||x.cls===rF||(rF==='pool'&&C[x.sym]));
  const col=RC.find(c=>c[0]===rSort); rows.sort((a,b)=>{const x=col[2](a),y=col[2](b);if(!nz(x))return 1;if(!nz(y))return -1;return (x-y)*rDir});
  const pill=(v,t)=>`<span class="pill ${rF===v?'on':''}" data-rf="${v}">${t}</span>`;
  const grp=(lo,hi)=>{const a=R.filter(x=>x.rank>=lo&&x.rank<=hi);return {n:a.length,up:a.filter(x=>x.up50).length,ret:med(a.map(x=>x.ret_end)),mx:med(a.map(x=>x.max_rally))}};
  const G=[[L('市值前 30','Top 30'),grp(1,30)],[L('31–100 名','31–100'),grp(31,100)],[L('101 名以后','101+'),grp(101,9999)]];
  return `<div class="note" style="background:var(--cool-bg);border-color:var(--cool-bd)">${L(`研究快照（大叔 ${esc(M.generated)} 生成，不每天更新）：${esc(M.start)} → ${esc(M.end)}，锚点 = BTC 拉升起点 <b>${esc(M.anchor)}</b>，数据到 ${esc(M.last_bar)}。下面的分类计数不含 BTC 自己（原报告把 BTC 算进“后发跟涨”，所以这里少 1 个）。名单：${esc(M.universe_note)}`,`Research snapshot (not updated daily): ${esc(M.start)} → ${esc(M.end)}, anchor = BTC rally start <b>${esc(M.anchor)}</b>. Universe: top ~125 by market cap with Binance USDT perps.`)}</div>
  <div class="cgrid g4">${['lead','fade','follow','lag'].map(k=>`<div class="ccard kpi"><div class="l"><span style="color:${RCLS[k][1]}">●</span> ${RCLS[k][0]}</div><div class="v">${cnt(k)}</div><div class="s">${L('锚点后 30 天中位','30d-after median')} ${pc(med(R.filter(x=>x.cls===k).map(x=>x.r30)))}</div></div>`).join('')}</div>
  <div class="cgrid g2"><div class="ccard"><h2>${L('先行、跟涨、掉队：每个点是一个币','Leaders, followers, laggards: one dot per coin')}</h2><div class="chart"><svg viewBox="0 0 ${W} ${H}">${g}</svg></div>
  <div class="sm">${L(`横轴 = 锚点前比 BTC 多涨多少（竖虚线 = +10 个百分点，先行门槛）；纵轴 = 锚点后 30 天收益（横虚线 = BTC 同期 ${pc(M.btc_r30)}，续强门槛）。右上 = 龙头。带白边的是观测台里的币。超出图框的贴边显示。`,`x = return vs BTC before the anchor (dashed = +10pp, “early” threshold); y = 30-day return after (dashed = BTC ${pc(M.btc_r30)}). Top-right = leaders. Outlined dots are monitored coins.`)}</div></div>
  <div class="ccard"><h2>${L('大币和小币谁先动','Large vs small caps')}</h2><table class="kv"><tbody><tr><td></td><td>${L('涨到低点 +50% 的占比','Reached low +50%')}</td><td>${L('区间收益中位','Median return')}</td><td>${L('最大涨幅中位','Median max rally')}</td></tr>${G.map(([n,v])=>`<tr><td>${n}（${v.n}）</td><td>${v.n?Math.round(v.up/v.n*100)+'%':'—'}</td><td>${pc(v.ret)}</td><td>${pc(v.mx)}</td></tr>`).join('')}</tbody></table>
  <h3 style="margin-top:14px">${L('怎么分类','How coins are classed')}</h3><ul class="plain"><li>${L('龙头 = 锚点前比 BTC 多涨 10 个百分点以上，且锚点后 30 天收益不低于 BTC','Leader = ≥10pp ahead of BTC before the anchor and ≥BTC over the next 30 days')}</li><li>${L('先行后掉队 = 只满足前一条；后发跟涨 = 只满足后一条；落后 = 都不满足','Early, faded = first only; late follower = second only; laggard = neither')}</li><li>${L('综合分 = 0.3×启动早晚 + 0.3×区间收益 + 0.2×均线 + 0.2×周线 MACD，只是排序','Composite = 0.3×start timing + 0.3×return + 0.2×MAs + 0.2×weekly MACD; sorting only')}</li></ul>
  <div class="sm">${L(`回测结论（原件）：区间收益前 25 名里没有一个比 BTC 更早启动；前 30 名 / 31–100 / 101 名以后的收益中位相近，小币最大涨幅更大但更晚。这条和观测台规则 R4“近期强势不加分”方向一致。`,`From the study: none of the top 25 by return started before BTC; R4 (“recent strength earns nothing”) points the same way.`)}</div></div></div>
  <div class="ccard"><div class="filters"><span class="sm">${L('筛选','Filter')}</span>${pill('all',L('全部','All'))}${['lead','fade','follow','lag'].map(k=>pill(k,RCLS[k][0])).join('')}${pill('pool',L('观测池 + 观察','Pool + watch'))}</div>
  <div class="scroll"><table><thead><tr><th>${L('币','Coin')}</th><th style="text-align:left">${L('分类','Class')}</th><th style="text-align:left">${L('启动批次','Batch')}</th>${RC.map(c=>`<th data-rs="${c[0]}" class="${rSort===c[0]?'sorted':''}">${c[1]}${rSort===c[0]?(rDir<0?' ↓':' ↑'):''}</th>`).join('')}<th style="text-align:left">${L('现在结构','Structure now')}</th><th>${L('周线走势','Weekly path')}</th></tr></thead><tbody>`+
  rows.map(x=>`<tr ${C[x.sym]?`data-go="coin/${esc(x.sym)}"`:''}><td><b>${esc(x.sym)}</b>${ldTag(x.sym)}${C[x.sym]?`<span class="tg pool">${L('观测','Pool')}</span>`:''}${x.low_act?`<span class="tg" title="${L('窗口内日成交额中位数低于 500 万美元','median daily volume < $5M')}">${L('低活跃','thin')}</span>`:''}</td><td style="text-align:left"><span style="color:${RCLS[x.cls][1]}">●</span> ${RCLS[x.cls][0]}</td><td style="text-align:left">${esc(x.queue||'')}</td>
  <td class="${cls(x.r30)}">${pc(x.r30)}</td><td class="${cls(x.pre_rel)}">${fmtP(nz(x.pre_rel)?x.pre_rel*100:null,0)}pp</td><td class="${cls(x.ret_end)}">${pc(x.ret_end)}</td><td>${pc(x.max_rally)}</td><td class="${cls(x.from_peak)}">${pc(x.from_peak)}</td><td>${nz(x.comp)?(x.comp*100).toFixed(0):'—'}</td><td>${x.rank||'—'}</td><td style="text-align:left">${esc(x.structure)}</td><td>${spark((x.path||[]).map(p=>p[1]),90,24,RCLS[x.cls][1])}</td></tr>`).join('')+`</tbody></table></div>
  <div class="sm" style="margin-top:8px">${L(`未纳入：${(ROT.skipped||[]).map(x=>esc(x.symbol)+'（'+esc(x.skipped)+'）').join('；')}。收益按币安永续日收盘；只是复盘描述，不是选币名单。`,`Excluded: ${(ROT.skipped||[]).map(x=>esc(x.symbol)).join(', ')}. Returns use Binance perpetual daily closes; a replay, not a pick list.`)}</div></div>`;
}
function rotCard(c){
  if(!ROT)return `<div class="empty">${L('加载中…','Loading…')}</div>`;
  const x=ROT.coins.find(r=>r.sym===c.sym); const M=ROT.meta;
  if(!x)return `<div class="empty">${L(`不在这期复盘名单里（市值前 125、有币安 USDT 永续）。`,`Not in this replay’s universe.`)}</div>`;
  return `<div class="stage"><span style="color:${RCLS[x.cls][1]}">●</span> ${RCLS[x.cls][0]} <span class="sm">· ${esc(x.queue||'')}</span></div><table class="kv"><tbody>
  <tr><td>${L(`锚点（${M.anchor}）前比 BTC`,`Before the anchor (${M.anchor}) vs BTC`)}</td><td class="${cls(x.pre_rel)}">${fmtP(x.pre_rel*100,0)}pp</td></tr>
  <tr><td>${L('锚点后 30 天','30 days after')}</td><td class="${cls(x.r30)}">${fmtP(x.r30*100,0)}（BTC ${fmtP(M.btc_r30*100,0)}）</td></tr>
  <tr><td>${L('区间收益 / 最大涨幅','Window return / max rally')}</td><td>${fmtP(x.ret_end*100,0)} / ${fmtP(x.max_rally*100,0)}</td></tr>
  <tr><td>${L('高点日 · 高点至今','Peak · from peak')}</td><td>${esc(x.peak_date||'—')} · ${fmtP(nz(x.from_peak)?x.from_peak*100:null,0)}</td></tr>
  <tr><td>${L('现在结构','Structure now')}</td><td>${esc(x.structure)}</td></tr></tbody></table>
  <div class="sm" style="margin-top:6px"><a data-go="rotation">${L('看整期复盘 →','Full replay →')}</a></div>`;
}
function btTable(){
  if(!BT)return `<div class="empty">${L('回测结果加载中或未生成。','Backtest results not available.')}</div>`;
  const nm={R:L('R 收入趋势','R revenue trend'),C:L('C 价值捕获','C value capture'),V:L('V 估值','V valuation'),D:L('D 价格×收入','D price × revenue'),T:L('合计（R/C/V/D 平均）','Total (avg of R/C/V/D)')};
  const cell=x=>x?`${x.ic>0?'+':''}${x.ic.toFixed(3)}<span class="sm">（t ${x.t==null?'—':x.t.toFixed(1)}）</span>`:'—';
  return `<div class="scroll"><table><thead><tr><th>${L('模块','Module')}</th><th>${L('结论','Verdict')}</th><th>${L('30 天 IC','IC 30d')}</th><th>${L('60 天 IC','IC 60d')}</th><th>${L('90 天 IC','IC 90d')}</th><th>${L('30 天 IC>0 的月份','Months IC>0 (30d)')}</th><th>${L('高 1/3 减低 1/3（30 天超额）','Top − bottom third (30d)')}</th><th>${L('月数 / 每月币数','Months / coins per month')}</th></tr></thead><tbody>`+
  Object.keys(nm).map(k=>{const m=BT.modules[k]||{},a=m['30'];return `<tr><td>${nm[k]}</td><td style="text-align:left">${btTag(k)}</td><td>${cell(m['30'])}</td><td>${cell(m['60'])}</td><td>${cell(m['90'])}</td><td>${a?a.hit+'%':'—'}</td><td class="${cls(a&&a.spread)}">${a?fmtP(a.spread):'—'}</td><td>${a?a.n_dates+' / '+a.avg_n:'—'}</td></tr>`}).join('')+`</tbody></table></div>
  <div class="sm" style="margin-top:6px">${L(`样本 ${BT.n_coins} 个有协议收入、在币安有现货的代币（${esc((BT.coins||[]).join('、'))}），${BT.dates[0]} 起每月 1 日打一次分，看之后 30 / 60 / 90 天相对同批中位数的超额。B（业务量）和 S（解锁）没有历史数据，未检验。生成于 ${esc(BT.generated)}。`,
  `${BT.n_coins} revenue-earning tokens with Binance spot markets, scored on the 1st of each month from ${BT.dates[0]}; outcome = excess return vs the cross-sectional median over the next 30/60/90 days. B and S have no history and are untested.`)}</div>
  <details class="why"><summary>${L('IC、t 值怎么看；判定标准（跑之前定的）','How to read IC and t; pass/fail rules (set before running)')}</summary>${L(`<p>IC = 每个月把“模块分数”和“之后相对收益”分别排名，算两者的相关系数（−1 到 +1）。正数说明分数高的币之后确实跑得更好；0.05 以上在选币里就算有用，但要稳定。t 值 = 平均 IC ÷ 波动 × √月数，绝对值 ≥ 2 才算不是运气。</p><p>判定：30 天、60 天 IC 都 > 0 且 30 天 t ≥ 2 → 方向有效；30 天 IC < 0 且 t ≤ −1 → 已证伪；其余 → 未通过（方向对但不显著，或方向反但不显著）。60 / 90 天的月份互相重叠，t 值偏高，只作参考。</p><p>局限：只能拿到今天还活着的协议（幸存者偏差，结果偏乐观）；每月只有 20 来个币，统计力有限；DefiLlama 的收入口径会回改。</p>`,
  `<p>IC = rank correlation between the module score and the subsequent relative return each month (−1..+1); above ~0.05 is useful if stable. t = mean IC ÷ sd × √months; |t| ≥ 2 means unlikely to be luck.</p><p>Rules: IC > 0 at 30 and 60 days with t ≥ 2 at 30 days → works; IC < 0 with t ≤ −1 → falsified; otherwise not significant. Survivorship bias applies; ~20 coins per month.</p>`)}</details>`;
}
function research(){
  const t=document.getElementById('core-research');
  const tp=id=>{const x=document.getElementById(id);return x?x.innerHTML:''};
  return `<div class="ccard"><h2>${L('结论（2026-11-14）','Conclusion (2026-11-14)')}</h2><div style="color:var(--ink2);font-size:13px;line-height:1.8">${L('M2（38 个币）、M3（样本外 + Coin Metrics 子集）、M3b（不限交易所，219 个代币）三轮检验，10 个读数和 R3 规则<b>没有一个通过</b>：收入增速、持有人收入占比、抽成率、技术面都分不出之后谁涨得好。所以页面不用预测分；默认观测改用「事实条件分」（条件齐备度，不是预测）。研究继续按立项书做，样本外数据攒够再检验。','Three rounds (M2: 38 coins; M3: out-of-sample + Coin Metrics subset; M3b: 219 tokens, any exchange): none of the 10 readings or rule R3 passed. So no predictive score; the default watch uses a fact score (condition completeness, not a forecast). Research continues per the charter.')}</div></div>
  <details class="ccard find"><summary>${L('M3b 结果（扩大样本）','M3b results (wider sample)')}</summary>${tp('core-res-m3b')}</details><details class="ccard find"><summary>${L('M3 结果（样本外）','M3 results (out of sample)')}</summary>${tp('core-res-m3')}</details><details class="ccard find"><summary>${L('M1–M2 结果','M1–M2 results')}</summary>${tp('core-res-m1m2')}</details>
  <details class="ccard find"><summary>${L('立项书','Research charter')}</summary>${t?t.innerHTML:''}</details>`+`<div class="ccard"><h2>${L('第一轮回测结果（2026-11-14，立项的起点）','Round-one backtest (2026-11-14), the starting point')}</h2>${btTable()}</div>`;
}
function method(){
  const g=k=>`<li><b>${{g1:L('闸门 1 · 周期','Gate 1 · cycle'),g2:L('闸门 2 · BTC 底线','Gate 2 · BTC floor'),g3:L('闸门 3 · 流动性','Gate 3 · liquidity'),R1:L('R1 · 六问卡','R1 · six-question card'),R2:L('R2 · 解锁','R2 · unlocks'),R3:L('R3 · 价格不跑在收入前面','R3 · price vs revenue'),R4:L('R4 · 近期强势不加分','R4 · no points for strength'),R6:L('R6 · 渠道 B','R6 · channel B')}[k]}</b>：${WHY[k]}</li>`;
  const rt=document.getElementById('core-rules');
  return `${rt?`<div class="ccard find" id="rules">${rt.innerHTML}<div class="sm" style="margin-top:8px">${L('选币规则逐条和大叔确认过，改动会写进更新日志和更正记录；名单由规则每天产出、冻结记录，事后对账。','Selection rules agreed item by item; changes go to the changelog and corrections log.')}</div></div>`:''}<div class="ccard"><h2>${L('口径与规则','Method & rules')}</h2>${EN?'<div class="note">Manual notes (narrative stage, unlocks, risks, findings) come from the research log and are in Chinese.</div>':''}
  <h3 style="margin-top:12px">${L('三个维度的数据从哪来','Where the data comes from')}</h3><ul class="plain">
  <li><b>${L('基本面','Fundamentals')}</b>：${L('手续费 / 协议收入 / 持有人收入 / 供给侧收入、日活用户、国库：DefiLlama（UTC 整天）；业务量 = DEX 成交额或 TVL；流通量和 FDV：CoinGecko，按币安收盘折市值；核心开发者：GitHub 公开仓库提交记录（每周）。不同协议“收入”的定义可以相差数倍，先看口径再比较。','Fees / revenue / holder and supply-side revenue, active users, treasury: DefiLlama (UTC days); activity = DEX volume or TVL; supply and FDV: CoinGecko; developers: public GitHub commits (weekly).')}</li>
  <li><b>${L('资金面','Flows')}</b>：${L('成交额 = 币安这个币所有现货交易对 + U 本位 + 币本位合约，按币汇总成美元（见“成交额榜”的说明）；等权篮子 = 宏观页“山寨整体”同一个篮子。','Volume = all Binance spot pairs + USDⓈ-M + COIN-M futures per coin, in USD; the equal-weight basket is the Macro page’s “Altcoins overall” basket.')}</li>
  <li><b>${L('技术面','Technicals')}</b>：${L('币安现货已收盘日线：MA20 / 50 / 200、RSI14（Wilder）、距 120 日高点、30 日区间位置。只展示，不计分。','Closed Binance spot daily candles: MA20/50/200, RSI14, drawdown from 120-day high, 30-day range position. Shown, not scored.')}</li>
  <li><b>${L('人工登记','Manual')}</b>：${L(`叙事阶段、回购口径、解锁、事件、证伪条件、风险记录、重大发现来自研究笔记（最近核对 ${MAN.asof}）；未登记的标“未核”，不当作“没有”。`,`Narrative stage, unlocks, events, risks and findings from the research log (last checked ${MAN.asof}); not logged ≠ none.`)}</li></ul>
  <h3>${L('评分：研究立项中（2026-11-14 起）','Scoring: under research (since 2026-11-14)')}</h3><div class="note">${L('原型的 R / C / V / D / B / S 评分是拍出来的阈值，没有检验过。回测（下表）一项都没通过，所以研究期间页面不打分、不按分数排名，只摆每个读数和它的回测结论；怎么评分由“评分研究”这一轮研究来定（立项书见“评分研究”页签）。分数仍在后台每天记录，用作样本外检验。','The prototype’s 0–3 thresholds were never tested; none passed the backtest below, so the page no longer scores or ranks. Scores are still logged daily for out-of-sample testing, not shown.')}</div><ul class="plain">${['R','C','V','D','B','S'].map(k=>`<li><b>${k}</b> ${btTag(k)}：${MOD_WHY[k]}</li>`).join('')}</ul>
  <h3>${L('评分回测：这些模块到底有没有用','Score backtest: do the modules work?')}</h3>${btTable()}
  <h3 style="margin-top:14px">${L('建仓条件检查：每条是什么、证据是什么','Entry checklist: what each line means and its evidence')}</h3><ul class="plain">${['g1','g2','g3','R1','R4','R2','R3','R6'].map(k=>g(k).replace('</li>',` ${gradeTag(k)}<br><span class="sm">${L('证据：','Evidence: ')}${esc(GRADE[k][1])}</span></li>`)).join('')}
  <li>${L('只有“已验证”和“流程”规则进判定；“假设”“回测未通过”的规则只摆数据，不影响“条件齐备 / 未齐 / 有硬条件未过”。','Only verified and process rules count; hypotheses are shown for information only.')}</li>
  <li>${L('“条件齐备”只表示可以进入人工建仓评估，不是买入信号；风险提示同理，不是卖出指令。','“Conditions met” means ready for manual review, not a buy signal; risk alerts are not sell orders.')}</li></ul>
  <h3>${L('待补维度进度','Pending dimensions')}</h3><ul class="plain">
  <li>${L('已接入（11-14）：供给侧收入、日活用户、国库（总额 / 自家代币占比）、核心开发者（GitHub，近 30 天提交过代码的人数，从下一次 Actions 日更开始有数）。','Added (11-14): supply-side revenue, active users, treasury, core developers (GitHub, from the next Actions run).')}</li>
  <li>${L('还接不了：代币激励 / 收益（收入 − 激励）——协议激励排放只有付费源（DefiLlama emissions、Token Terminal）；解锁日历同理，目前人工登记。','Not yet: token incentives / earnings — only paid sources (DefiLlama emissions, Token Terminal); unlock calendars stay manual.')}</li></ul>
  ${D.errors&&D.errors.length?`<h3>${L('本次取数问题','Fetch issues this run')}</h3><ul class="plain">${D.errors.slice(0,20).map(e=>`<li>${esc(e)}</li>`).join('')}</ul>`:''}</div>`;
}

/* ---------- 选币名单（规则 v1，data/core/universe.json）+ 机制拆解卡（data/core/mech.json） ---------- */
const CL_ORDER=['共识储备型','主流公链型','现金流有用型','博弈控盘型','注意力情绪型'];
const CL_EN={'共识储备型':'Consensus reserve','主流公链型':'Major L1/L2','现金流有用型':'Cash-flow utility','博弈控盘型':'Game / controlled float','注意力情绪型':'Attention / meme'};
const CL_WHY={'共识储备型':L('有美国现货 ETF、协议收入相对市值很小：价格靠机构共识和资金流，全列。','US spot ETF and little revenue relative to size: priced on institutional consensus and flows. All listed.'),
 '主流公链型':L('没有 ETF 的主流公链原生币，按流动性取前 3。','Major chain tokens without a US ETF; top 3 by liquidity.'),
 '现金流有用型':L('协议有可核实收入，按子类各取流动性前 3，原观测池全保留；回购 / 分红状态只标注、不作剔除条件。','Protocols with verifiable revenue; top 3 per sub-class plus the original pool. Value-capture status is labelled, not used to exclude.'),
 '博弈控盘型':L('价格主要靠叙事、反身性或筹码控制，没有回流持币人的收入。每个子类取前 3，配机制拆解卡。','Priced mostly on narrative, reflexivity or float control, no revenue back to holders. Top 3 per sub-class, with mechanism cards.'),
 '注意力情绪型':L('Meme，只看注意力和流动性，取前 3。','Memes: attention and liquidity only; top 3.')};
const capCls=c=>!c?'na':/^已执行/.test(c)?'good':/承诺未执行|暂停/.test(c)?'serious':/未核/.test(c)?'warn':'na';
const univRow=it=>{const sc=nz(it.scissors)?`<span class="${it.scissors>=0?'pos':'neg'}">${it.scissors>=0?'+':'−'}$${fmtU(Math.abs(it.scissors),1)}</span>`:'—';
  const go=MECH&&MECH.coins&&MECH.coins[it.sym]?`mech/${esc(it.sym)}`:C[it.sym]?`coin/${esc(it.sym)}`:'';
  return `<tr ${go?`data-go="${go}"`:''}><td><b>${esc(it.sym)}</b>${(it.tags||[]).map(t=>`<span class="tg" data-tip="${esc(TIP[t]||'')}">${esc(tr(t))}</span>`).join('')}${go.startsWith('mech')?`<span class="tg pool">${L('机制卡','Mechanism')}</span>`:''}</td>
  <td class="sm" style="text-align:left">${esc(it.sub||'—')}</td><td>${nz(it.med)?it.med:'—'}</td><td>${nz(it.cur)?it.cur:'—'}</td><td>${nz(it.qv30)?'$'+fmtU(it.qv30,1):'—'}</td><td>${nz(it.fut_share)?it.fut_share.toFixed(0)+'%':'—'}</td>
  <td>${it.rev30>0?'$'+fmtU(it.rev30,1):'—'}</td><td style="text-align:left" data-tip="${esc(TIP[it.capture]||'')}">${it.capture?stat(capCls(it.capture),esc(tr(it.capture))):'—'}${it.capture_note?` <span class="sm">${esc(it.capture_note)}</span>`:''}</td><td>${sc}</td>
  <td class="sm" style="text-align:left">${esc(it.pick||'')}</td></tr>`};
function univSummary(){
  if(!UNIV)return `<div class="ccard"><h2>${L('选币名单（规则 v1）','Coin list (rules v1)')}</h2><div class="sm">${L('加载中…','Loading…')}</div></div>`;
  const inn=UNIV.items.filter(x=>x.in);
  return `<div class="ccard"><h2>${L('选币名单（规则 v1）','Coin list (rules v1)')} · ${UNIV.count}</h2><div class="sm" style="margin-bottom:8px">${L(`按规则每天自动生成并冻结一份，事后和走势对账，错了改规则。数据日 ${esc(UNIV.data_day)}。`,`Generated and frozen daily by the rules, reconciled later; wrong → change the rules. Data day ${esc(UNIV.data_day)}.`)} <a data-go="list">${L('看完整名单 →','Full list →')}</a></div>
  <div class="cgrid g4" style="grid-template-columns:repeat(auto-fit,minmax(170px,1fr))">${CL_ORDER.map(c=>`<div class="ccard kpi" data-go="list" style="cursor:pointer"><div class="l">${L(c,CL_EN[c])}</div><div class="v">${UNIV.by_class[c]||0}</div><div class="s">${inn.filter(x=>x.class===c).slice(0,8).map(x=>esc(x.sym)).join(' · ')}${(UNIV.by_class[c]||0)>8?' …':''}</div></div>`).join('')}</div></div>`;
}
function listView(){
  if(!UNIV)return `<div class="ccard empty">${L('名单加载中…（还没有生成时，说明当天的名单任务还没跑）','Loading… (not generated yet if today\'s run has not finished)')}</div>`;
  const inn=UNIV.items.filter(x=>x.in), out=UNIV.items.filter(x=>!x.in&&x.class);
  const th=`<thead><tr><th>${L('标的','Asset')}</th><th>${L('子类','Sub-class')}</th><th>${L('90 日排名中位','90d median rank')}</th><th>${L('当前排名','Rank now')}</th><th>${L('近 30 日成交额','30d volume')}</th><th>${L('合约占比','Futures share')}</th><th>${L('近 30 日协议收入','Revenue 30d')}</th><th>${L('价值回流','Value capture')}</th><th title="${L('近 12 个月回流持有人金额 − 未来 12 个月解锁市值（按现价）','Holder revenue last 12m − unlocks next 12m at spot')}">${L('剪刀差','Scissors')}</th><th>${L('入选理由','Why in')}</th></tr></thead>`;
  let h=`<div class="ccard"><h2>${L('选币名单（规则 v1）','Coin list (rules v1)')} · ${UNIV.count} ${L('个','assets')}</h2><div class="sm" style="line-height:1.7">${L(`入场 = 币安上市 + 近 90 天币安全口径成交额排名中位数 ≤ ${UNIV.liquidity_med_max}；五大类按价格的真实驱动力判，每类（子类）按流动性取前 3，共识储备型全列，原观测池保留。名单每天冻结一份，不回改。只做观测范围，不是买卖建议。规则全文见「口径与规则」。`,`Entry = listed on Binance + 90-day median full-scope volume rank ≤ ${UNIV.liquidity_med_max}; five classes by the real price driver; top 3 by liquidity per (sub-)class, consensus reserve all listed, original pool kept. Frozen daily. An observation scope, not trade advice.`)} ${L('数据日','Data day')} ${esc(UNIV.data_day)}。</div></div>`;
  for(const c of CL_ORDER){const xs=inn.filter(x=>x.class===c);if(!xs.length)continue;
    h+=`<div class="ccard"><h2>${L(c,CL_EN[c])} · ${xs.length}</h2><div class="sm" style="margin-bottom:6px">${CL_WHY[c]}</div><div class="scroll"><table>${th}<tbody>${xs.map(univRow).join('')}</tbody></table></div></div>`}
  h+=`<div class="ccard"><h2>${L('落选（已归类，但排在本类前 3 之后）','Not picked (classified, below top 3)')} · ${out.length}</h2><div class="scroll"><table><thead><tr><th>${L('标的','Asset')}</th><th>${L('大类 / 子类','Class / sub')}</th><th>${L('90 日排名中位','90d median rank')}</th><th>${L('原因','Reason')}</th></tr></thead><tbody>${out.map(x=>`<tr><td><b>${esc(x.sym)}</b></td><td class="sm" style="text-align:left">${esc(x.class)}${x.sub?' · '+esc(x.sub):''}</td><td>${nz(x.med)?x.med:'—'}</td><td class="sm" style="text-align:left">${esc(x.miss||'')}</td></tr>`).join('')}</tbody></table></div></div>`;
  const mid=UNIV.items.filter(x=>!x.class).length;
  if(mid)h+=`<div class="ccard"><div class="sm">${L(`另有 ${mid} 个流动性达标的币是“中间态”（没有 ETF、没有可核实收入、不是公链或 meme、也没有人工归类），不观测。`,`${mid} other liquid tokens are "in-between" (no ETF, no verifiable revenue, not a chain or meme, not manually classed) and not observed.`)}</div></div>`;
  return h;
}
function mechView(sym){
  const m=MECH&&MECH.coins&&MECH.coins[sym];
  if(!MECH)return `<div class="ccard empty">${L('加载中…','Loading…')}</div>`;
  if(!m)return `<div class="ccard empty">${L(`${esc(sym)} 还没有机制拆解卡。`,`No mechanism card for ${esc(sym)} yet.`)} <a data-go="home">${L('回排行榜','Back')}</a></div>`;
  return `<div class="ccard"><div class="sm"><a data-go="home">${L('排行榜','Leaderboard')}</a> › ${esc(sym)}</div><h2 style="margin-top:6px">${esc(sym)} · ${L('机制拆解卡','Mechanism card')}</h2><div style="color:var(--ink2);font-size:13px;line-height:1.7">${esc(m.summary)}</div>
  <div class="sm" style="margin-top:6px">${L('数据日','As of')} ${esc(m.asof)}${m.stale?` <b style="color:var(--warn)">${L('（这次没取到，沿用上次）','(stale: last good fetch)')}</b>`:''} · ${L('来源','Sources')}：${esc(m.source)}</div></div>`+
  `<div class="cgrid g2">${m.sections.map(sec=>`<div class="ccard"><h3>${esc(sec.title)}</h3><table style="table-layout:fixed;width:100%"><tbody>${sec.rows.map(r=>`<tr><td style="text-align:left;white-space:normal;width:42%">${esc(r[0])}</td><td style="text-align:right;white-space:normal;word-break:break-word"><b>${esc(r[1])}</b></td></tr><tr><td colspan="2" class="sm" style="text-align:left;border-top:0;padding-top:0;white-space:normal">${esc(r[2]||'')}</td></tr>`).join('')}</tbody></table></div>`).join('')}</div>`+
  `<div class="ccard"><h3>${L('要看穿的地方','What to see through')}</h3>${m.flags.map(f=>`<div class="alert"><div>${stat('warn','')}</div><div style="color:var(--ink2)">${esc(f)}</div></div>`).join('')}<div class="sm" style="margin-top:6px">${L('只摆机制和数据，不是买卖建议。拿不到的写「未取到 / 未查到」，不估算。','Mechanism and data only, not trade advice. Missing data is marked, never estimated.')}</div></div>`;
}

let dF='rules';
function docs(sub){
  if(sub)dF=sub;
  const pill=(v,t)=>`<span class="pill ${dF===v?'on':''}" data-go="docs/${v}">${t}</span>`;
  const head=`<div class="ccard"><div class="filters">${pill('rules',L('选币规则与口径','Rules & definitions'))}${pill('research',L('评分研究','Score research'))}${pill('findings',L('重大发现','Key findings'))}</div><div class="sm">${L('规则怎么定、为什么不用预测分、发现了什么，都在这里；改动会写进更新日志和更正记录。','How the rules are set, why there is no predictive score, and what we found. Changes go to the changelog and corrections.')}</div></div>`;
  return head+(dF==='research'?research():dF==='findings'?findings():method());
}

/* ---------- 悬停说明（大叔 11-15：任何标签都要有 hover） ---------- */
const TIP={
 'T1':L('原观测池第一档：收入和回购最确定的协议','Pool tier 1: the most certain revenue and buybacks'),'T2':L('原观测池第二档','Pool tier 2'),'T3':L('原观测池第三档：有收入但回流不确定','Pool tier 3: revenue, uncertain capture'),
 '观察':L('观察标的：叙事 / 赛道代表，多数没有协议收入','Watch name: narrative / sector proxy, mostly no protocol revenue'),'埋伏候选':L('原型里的埋伏候选（来自大叔的研究笔记，不是规则选出）','Ambush candidate from the prototype notes, not rule-picked'),
 '渠道B':L('原型里的渠道 B 候选（研究笔记）','Channel-B candidate from the prototype notes'),'观测池':L('原观测池 12 个协议之一','One of the 12 original pool protocols'),'观测':L('在龙头选币的观测范围里','In the leader-picks scope'),
 'ETF':L('有美国现货 ETF 获批','Has an approved US spot ETF'),'ETF 申请中':L('美国现货 ETF 在申请中，还没批','US spot ETF filed, not approved'),'流动性不足':L('90 日成交额排名中位 > 100，按原观测池例外保留','90-day median rank > 100; kept as an original-pool exception'),
 '子类待复核':L('有收入但 DefiLlama 类别没映射到子类，暂归卖水人，等人工复核','Revenue but unmapped category; parked under toll-takers pending review'),
 '机制卡':L('有机制拆解卡：能卖的有多少、排放 vs 收入、是不是合约在带价格','Has a mechanism card: sellable float, emissions vs revenue, futures-driven or not'),
 '满分加入':L('5 条事实全满足，但不在前 10，按规则加进默认观测','All 5 facts hold but outside the top 10; added by rule'),
 '交易所平台币':L('交易所发行的平台币，价值来自交易所业务','Exchange token; value from the exchange business'),'公链':L('本身是一条公链的原生币','Native token of a chain'),
 '预言机':L('给链上提供价格等外部数据的服务','Provides external data such as prices on-chain'),'合成美元':L('用对冲仓位合成的美元稳定币','A dollar stablecoin built from hedged positions'),
 '加密卡':L('收入主要来自加密借记卡','Revenue mainly from crypto debit cards'),'聚合器':L('把多个交易场所的流动性聚合到一起','Aggregates liquidity across venues'),
 '空投激励':L('代币大量用于用户发放 / 空投','Large token share goes to user grants / airdrops'),'解锁抛压':L('未来有大量团队 / 投资人代币解锁','Large team / investor unlocks ahead'),
 'AI 叙事':L('价格主要跟 AI 叙事走','Price mainly follows the AI narrative'),'挖矿排放':L('新币持续通过挖矿 / 质押排放出来','New tokens keep coming from mining / staking emissions'),
 'AI':L('AI 相关','AI-related'),'AI Agent':L('AI Agent 发行 / 交易平台','AI agent launch / trading platform'),'RWA':L('现实资产上链（美债、股票等）','Real-world assets on-chain'),
 '企业互操作':L('面向企业 / 银行的跨链互操作','Enterprise / bank interoperability'),'再质押':L('把已质押的资产再质押换收益','Restaking staked assets for extra yield'),
 '发射台收入':L('收入来自代币发射平台','Revenue from a token launchpad'),'数据可用性':L('给 Rollup 提供数据可用性层','Data-availability layer for rollups'),
 '游戏':L('链游 / 元宇宙','Gaming / metaverse'),'稳定币 USD1':L('关联稳定币 USD1','Linked to the USD1 stablecoin'),'跨链':L('跨链消息 / 桥','Cross-chain messaging / bridge'),'隐私计算':L('隐私计算 / 加密计算','Privacy / encrypted compute'),
 '共识储备型':L('有美国现货 ETF、协议收入相对市值很小：价格靠机构共识和资金流，全列','US spot ETF and little revenue: priced on consensus and flows; all listed'),
 '主流公链型':L('没有 ETF 的主流公链原生币，取流动性前 3','Major chain tokens without an ETF; top 3 by liquidity'),
 '现金流有用型':L('协议有可核实的收入，按子类各取流动性前 3','Protocols with verifiable revenue; top 3 per sub-class'),
 '博弈控盘型':L('价格靠叙事、反身性或筹码控制，没有回流持币人的收入','Priced on narrative, reflexivity or float control; no revenue to holders'),
 '注意力情绪型':L('Meme：只看注意力和流动性','Memes: attention and liquidity only'),
 '共识':L('共识储备型：有美国现货 ETF、收入相对市值很小','Consensus reserve: US spot ETF, little revenue'),'现金流':L('现金流有用型：协议有可核实的收入','Cash-flow utility: verifiable protocol revenue'),
 '博弈':L('博弈控盘型：靠叙事 / 反身性 / 控盘，没有回流持币人的收入','Game / controlled float: narrative, reflexivity or float control'),'Meme':L('注意力情绪型：Meme','Attention / meme'),
 '交易所和DEX':L('子类：交易所、DEX 的手续费收入','Sub-class: exchange / DEX fee revenue'),'借贷与抵押':L('子类：借贷、抵押、质押、收益','Sub-class: lending, collateral, staking, yield'),
 '衍生品':L('子类：永续 / 期权交易','Sub-class: perps / options'),'发射台':L('子类：代币发射平台','Sub-class: token launchpad'),'现实摩擦解决':L('子类：支付、稳定币、卡这类解决现实问题的','Sub-class: payments, stablecoins, cards'),
 'AI新兴需求':L('子类：AI 带来的新需求（算力、Agent）','Sub-class: new demand from AI (compute, agents)'),'卖水人过路费':L('子类：给别人提供基础服务收过路费（预言机、跨链、意图）','Sub-class: toll-takers (oracles, bridges, intents)'),
 '叙事':L('子类：价格主要靠叙事','Sub-class: narrative-driven'),'反身性':L('子类：价格涨 → 激励更值钱 → 更多人参与，循环放大；反过来也一样','Sub-class: reflexive loop between price and incentives'),'控盘':L('子类：筹码高度集中','Sub-class: concentrated float'),
 '已执行·回购销毁':L('用收入买回代币并销毁，已在执行','Revenue buys back and burns tokens; live'),'已执行·直接销毁':L('收入 / 手续费直接销毁代币，已在执行','Fees burn tokens directly; live'),
 '已执行·回购持有':L('用收入买回代币后由协议持有（没有销毁）','Revenue buys tokens that the protocol holds (not burned)'),'已执行·回购分给质押者':L('买回的代币分给质押者','Bought-back tokens go to stakers'),
 '已执行·分红':L('收入直接分给质押 / 锁仓的持币人','Revenue paid to staked / locked holders'),'已执行·储备':L('收入买成代币放进储备','Revenue buys tokens into a reserve'),
 '承诺未执行':L('说过要回购 / 开费用开关，但还没执行','Buybacks / fee switch promised, not live'),'暂停中':L('回购曾执行过，现在暂停','Buybacks ran before, now paused'),
 'DefiLlama 有记录·未核':L('DefiLlama 记了持有人收入，我们还没人工核对','DefiLlama records holder revenue; not yet checked by us'),'无 / 未核':L('没查到持有人能分到的东西，或还没核对','No holder capture found, or not yet checked'),
 '闸门1':L('周期闸门：L2 状态在熊底区或熊末→牛初才算过','Cycle gate: passes only in L2 bear-bottom or late-bear → early-bull'),'闸门2':L('BTC 底线：收盘没跌破本轮最低点','BTC floor: no close below the cycle low'),'闸门3':L('流动性闸门：L1 净流动性 × 美元方向','Liquidity gate: L1 net liquidity × dollar direction')};
const tipKey=t=>t.replace(/\s+\d+$/,'').replace(/^[✓!✕?]\s*/,'').trim();
function tipify(el){
  el.querySelectorAll('[title]').forEach(x=>{if(!x.dataset.tip)x.dataset.tip=x.getAttribute('title');x.removeAttribute('title')});
  el.querySelectorAll('.tg,.st,.pill,.chip').forEach(x=>{if(x.dataset.tip||x.closest('[data-tip]')!==x&&x.closest('[data-tip]'))return;const k=tipKey(x.textContent);if(TIP[k])x.dataset.tip=TIP[k]});
}
let TB=null;
document.addEventListener('mouseover',e=>{const t=e.target.closest&&e.target.closest('#core [data-tip]');if(!TB){TB=document.createElement('div');TB.className='core-tipbox';document.body.appendChild(TB)}
  if(!t){TB.style.display='none';return}
  TB.textContent=t.dataset.tip;TB.style.display='block';const r=t.getBoundingClientRect(),w=Math.min(320,window.innerWidth-24);TB.style.maxWidth=w+'px';
  const x=Math.max(12,Math.min(r.left,window.innerWidth-TB.offsetWidth-12)),y=r.bottom+6+TB.offsetHeight>window.innerHeight?r.top-TB.offsetHeight-6:r.bottom+6;
  TB.style.left=x+'px';TB.style.top=(y+window.scrollY)+'px'});
const VIEWS={home,docs:()=>docs(),list:listView,rank,market,volume,rotation,alerts,findings,research,method};
const TABS=[['home',L('排行榜','Leaderboard')],['volume',L('成交额榜','Volume board')],['market',L('全市场','Market')],['rotation',L('拉盘复盘','Rally replay')],['alerts',L('风险提示','Risk alerts')],['docs',L('研究与规则','Research & rules')]];
function render(){
  if(root.hidden||(location.hash||'').startsWith('#leaders'))return;
  const h=(location.hash||'#home').slice(1); const [p,arg]=h.split('/');
  root.querySelectorAll('.ctabs a').forEach(a=>a.classList.toggle('on',a.dataset.p===(['coin','mech','rank','list'].includes(p)?'home':['method','research','findings'].includes(p)?'docs':p)));
  if(p==='rank')hF='pool'; if(p==='list')hF='all';
  const OLD={method:'rules',research:'research',findings:'findings'};
  const V=$('#cview');V.innerHTML=p==='coin'?coin(decodeURIComponent(arg||'')):p==='mech'?mechView(decodeURIComponent(arg||'')):p==='docs'?docs(arg):OLD[p]?docs(OLD[p]):(VIEWS[p]||home)();;
  tipify(V)
}
root.addEventListener('click',e=>{
  if(e.target.closest('a.core-ld-tag'))return;   // 「已建决策台」直达链接：走默认跳转
  const g=e.target.closest('[data-go]');if(g){location.hash='#'+g.dataset.go;window.scrollTo(0,root.offsetTop-10);return}
  const n=e.target.closest('.ctabs a');if(n){e.preventDefault();location.hash='#'+n.dataset.p;return}
  const hf=e.target.closest('[data-hf]');if(hf){hF=hf.dataset.hf;render();return}
  const us=e.target.closest('th[data-us]');if(us){const k=us.dataset.us;if(uSort===k)uDir*=-1;else{uSort=k;uDir=['fact_rank','med','fut'].includes(k)?1:-1}render();return}
  const mf=e.target.closest('[data-mf]');if(mf){mF=mf.dataset.mf;render();return}
  const vf=e.target.closest('[data-vf]');if(vf){vF=vf.dataset.vf;vN=100;render();return}
  const vm=e.target.closest('[data-vmore]');if(vm){vN+=100;render();return}
  const vs=e.target.closest('th[data-vs]');if(vs){const k=vs.dataset.vs;if(vSort===k)vDir*=-1;else{vSort=k;vDir=['cur','spot','fut','med'].includes(k)?1:-1}render();return}
  const rf=e.target.closest('[data-rf]');if(rf){rF=rf.dataset.rf;render();return}
  const rs=e.target.closest('th[data-rs]');if(rs){const k=rs.dataset.rs;if(rSort===k)rDir*=-1;else{rSort=k;rDir=-1}render();return}
  const ms=e.target.closest('th[data-ms]');if(ms){const k=ms.dataset.ms;if(mSort===k)mDir*=-1;else{mSort=k;mDir=-1}render();return}
  const f=e.target.closest('[data-f]');if(f){const [a,b]=f.dataset.f.split(':');if(a==='tier')fTier=b;else fTag=b;render();return}
  const s=e.target.closest('th[data-s]');if(s){const k=s.dataset.s;if(sortKey===k)sortDir*=-1;else{sortKey=k;sortDir=k==='vr'?1:-1}render()}
});
function boot(){
fetch(src).then(r=>r.json()).then(d=>{
  D=d;C=d.coins;SYMS=Object.keys(C);MAN=d.manual||{};GT=d.gates||{};VER=String(d.generated||d.last_complete_day).replace(/\D/g,'');
  fetch(root.dataset.bt+'?v='+VER).then(r=>r.ok?r.json():null).then(x=>{BT=x;if(x)render()}).catch(()=>{});
  if(root.dataset.univ)fetch(root.dataset.univ+'?v='+VER).then(r=>r.ok?r.json():null).then(x=>{UNIV=x;if(x)render()}).catch(()=>{});
  if(root.dataset.bb)fetch(root.dataset.bb+'?v='+VER).then(r=>r.ok?r.json():null).then(x=>{BB=x;if(x)render()}).catch(()=>{});
  if(root.dataset.mech)fetch(root.dataset.mech+'?v='+VER).then(r=>r.ok?r.json():null).then(x=>{MECH=x;if(x)render()}).catch(()=>{});
  const stale=(Date.now()-Date.parse(d.last_complete_day+'T00:00:00Z'))/864e5>3.5;
  root.innerHTML=`<div class="sm">${L('数据日','Data day')} ${d.last_complete_day}（UTC）· ${L('生成于','built')} ${esc(d.generated)}${stale?` · <b style="color:var(--warn)">${L('停更：数据超过 3 天没更新','Stale: no update for 3+ days')}</b>`:''}</div>
  <nav class="ctabs">${TABS.map(t=>`<a href="#${t[0]}" data-p="${t[0]}">${t[1]}</a>`).join('')}</nav><div id="cview"></div>`;
  window.addEventListener('hashchange',render); render();
}).catch(()=>{root.innerHTML=`<div class="empty">${L('数据加载失败，稍后刷新。','Failed to load data; refresh later.')}</div>`});
}
/* 龙头选币 Tab 2：切到「海选排行榜」才拉 100 个币的大表（leaders.js 发 core:start）；没有 Tab 1 时照旧直接启动 */
if(root.dataset.lazy)window.addEventListener('core:start',boot,{once:true});else boot();
})();
