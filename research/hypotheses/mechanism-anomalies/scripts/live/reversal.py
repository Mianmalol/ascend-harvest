import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'order-flow', 'scripts'))

import load
from scipy import stats
def mids(day):
    df=load.prices(day); return df.pivot(index='timestamp', columns='product', values='mid_price')
P={d:mids(d) for d in (1,2,3,19,20,21)}
B={d:pd.read_parquet(f'day_{d}.parquet') for d in range(22,37)}
def vr(x,h):
    x=np.asarray(x); return np.var(x[h:]-x[:-h])/(h*np.var(np.diff(x)))
def vr2(x,h,base=100):   # relative to the 100-tick variance, so quote noise does not enter
    x=np.asarray(x); return (np.var(x[h:]-x[:-h])/h)/(np.var(x[base:]-x[:-base])/base)
def pc(x,N=200,H=300):
    p=pd.Series(np.asarray(x)); dev=p-p.ewm(span=N,adjust=False).mean(); y=p.shift(-H)-p; ok=~y.isna(); ok.iloc[:N]=False
    return np.corrcoef(dev[ok],y[ok])[0,1]
rows=[]
for col in ('BROCCOLI','CARROT','POTATO','VEGGIE_BASKET'):
    for kind,src in (('bot',B),('player',P)):
        for d in src:
            x=src[d][col].values
            rows.append((col,kind,d,vr(x,300),vr(x,1000),vr2(x,1000),pc(x,200,300),np.std(x[100:]-x[:-100])))
df=pd.DataFrame(rows,columns=['sym','kind','day','vr300','vr1000','vr1000_rel100','corr_dev200_h300','sd100'])
df.to_csv('vr_by_day.csv',index=False)
pd.set_option('display.width',200)
for col in ('BROCCOLI','CARROT','POTATO','VEGGIE_BASKET'):
    a=df[(df.sym==col)&(df.kind=='bot')]; b=df[(df.sym==col)&(df.kind=='player')]
    print(col)
    for m in ('vr300','vr1000','vr1000_rel100','corr_dev200_h300','sd100'):
        u=stats.mannwhitneyu(a[m],b[m])
        print('  %-18s bot: mean %.2f min %.2f max %.2f | player: mean %.2f min %.2f max %.2f | player values %s | rank test p %.3f'%(m,a[m].mean(),a[m].min(),a[m].max(),b[m].mean(),b[m].min(),b[m].max(),b[m].round(2).tolist(),u.pvalue))
