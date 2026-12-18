import json, sys, statistics as st, datetime as dt
c=json.load(open(sys.argv[1]))
D={k:dict(c['d_'+k]) for k in ['BTCUSDT','SOLUSDT','NEARUSDT']}
days=sorted(D['BTCUSDT'])
# weekly closes: Sunday close (week Mon-Sun), Binance weekly kline close = Sunday 23:59 UTC
def wk(sym):
    out={}
    for d in days:
        x=dt.date.fromisoformat(d)
        if x.weekday()==6: out[d]=D[sym][d]
    return out
W={k:wk(k) for k in D}
wd=sorted(W['BTCUSDT'])
def rets(s): return {wd[i]:W[s][wd[i]]/W[s][wd[i-1]]-1 for i in range(1,len(wd))}
R={k:rets(k) for k in D}
def beta(sym, thr=-0.05, start='2023-01-01'):
    ks=[k for k in R['BTCUSDT'] if k>=start and R['BTCUSDT'][k]<thr]
    b=[R['BTCUSDT'][k] for k in ks]; y=[R[sym][k] for k in ks]
    mr=st.mean(y)/st.mean(b)
    mb,my=st.mean(b),st.mean(y); ols=sum((bi-mb)*(yi-my) for bi,yi in zip(b,y))/sum((bi-mb)**2 for bi in b)
    # through-origin OLS
    ols0=sum(bi*yi for bi,yi in zip(b,y))/sum(bi*bi for bi in b)
    return dict(n=len(ks),mean_coin=my,mean_btc=mb,mean_ratio=mr,ols=ols,ols_origin=ols0)
def pct(vals,p):
    v=sorted(vals); i=(len(v)-1)*p; lo=int(i); hi=min(lo+1,len(v)-1); return v[lo]+(v[hi]-v[lo])*(i-lo)
out={}
for s in ['SOLUSDT','NEARUSDT']:
    rat=[D[s][d]/D['BTCUSDT'][d] for d in days if d>='2023-01-01']
    cur=D[s][days[-1]]/D['BTCUSDT'][days[-1]]
    out[s]=dict(beta=beta(s), ratio={f"P{int(p*100)}":pct(rat,p) for p in (.1,.25,.5,.75,.9)}, ratio_now=cur,
       ratio_pctile_now=sum(1 for r in rat if r<=cur)/len(rat), ratio_min=min(rat), n_days=len(rat),
       close=D[s][days[-1]])
    # pctile last 730d
    r2=[D[s][d]/D['BTCUSDT'][d] for d in days[-730:]]; out[s]['pctile_24m']=sum(1 for r in r2 if r<=cur)/len(r2)
out['BTC_close']=D['BTCUSDT'][days[-1]]; out['asof']=days[-1]
# NEAR 2026 low, yearly highs
nd={d:v for d,v in D['NEARUSDT'].items()}
for y in ['2023','2024','2025','2026']:
    ys={d:v for d,v in nd.items() if d.startswith(y)}
    hi=max(ys,key=ys.get); lo=min(ys,key=ys.get); out[f'NEAR_{y}']=dict(high=(hi,ys[hi]),low=(lo,ys[lo]))
    ss={d:v for d,v in D['SOLUSDT'].items() if d.startswith(y)}
    hi=max(ss,key=ss.get); lo=min(ss,key=ss.get); out[f'SOL_{y}']=dict(high=(hi,ss[hi]),low=(lo,ss[lo]))
print(json.dumps(out,indent=1))
json.dump(out,open('/home/claude/work/beta_ratio_out.json','w'),indent=1)
