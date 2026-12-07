import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'order-flow', 'scripts'))

import load
LIM={'CARROT':80,'POTATO':100,'BROCCOLI':40,'VEGGIE_BASKET':30}
def book(day, sym):
    df=load.prices(day); x=df[df['product']==sym].sort_values('timestamp')
    return x['bid_price_1'].values, x['bid_volume_1'].values, x['ask_price_1'].values, x['ask_volume_1'].values, x['mid_price'].values
def run(day, sym, N=200, k=1.0, sd=None, sign=-1):
    bb,bv,ba,av,mid=book(day,sym); n=len(mid); a=2/(N+1)
    e=mid[0]; pos=0; cash=0.0; tgt=0; lots=0; L=LIM[sym]
    v=sd*sd if sd else 25.0
    for t in range(n-1):
        e+=a*(mid[t]-e); dev=mid[t]-e
        if sd is None: v+=0.0005*(dev*dev-v)
        s=sd if sd else np.sqrt(v)
        if t<N: continue
        if dev>k*s: tgt=sign*L
        elif dev<-k*s: tgt=-sign*L
        elif (tgt>0 and sign*dev<=0 and False): pass
        # exit when dev crosses zero
        if tgt!=0 and ((tgt==sign*L and dev<=0) or (tgt==-sign*L and dev>=0)): tgt=0
        need=tgt-pos
        if need>0 and not np.isnan(ba[t]):
            q=int(min(need, av[t])); pos+=q; cash-=q*ba[t]; lots+=q
        elif need<0 and not np.isnan(bb[t]):
            q=int(min(-need, bv[t])); pos-=q; cash+=q*bb[t]; lots+=q
    return cash+pos*mid[-1], lots
if __name__=='__main__':
    # dev sd on bot days 22-29 per symbol at N=200
    for sym in ('BROCCOLI','CARROT','POTATO','VEGGIE_BASKET'):
        sds=[]
        for d in range(22,30):
            m=pd.Series(book(d,sym)[4]); sds.append((m-m.ewm(span=200,adjust=False).mean()).std())
        sd=float(np.mean(sds))
        print(sym, 'dev sd on days 22-29: %.2f'%sd)
        for label,days in (('bot 22-29',range(22,30)),('bot 30-36',range(30,37)),('players R1',(1,2,3)),('players R2',(19,20,21))):
            r=[run(d,sym,200,1.0,sd,-1) for d in days]
            print('   fade  %-11s'%label, 'per day', [round(x[0]) for x in r], 'mean %.0f'%np.mean([x[0] for x in r]), 'lots/day %.0f'%np.mean([x[1] for x in r]))
        for label,days in (('bot 22-29',range(22,30)),('bot 30-36',range(30,37)),('players R1',(1,2,3)),('players R2',(19,20,21))):
            r=[run(d,sym,200,1.0,sd,+1) for d in days]
            print('   trend %-11s'%label, 'per day', [round(x[0]) for x in r], 'mean %.0f'%np.mean([x[0] for x in r]))
