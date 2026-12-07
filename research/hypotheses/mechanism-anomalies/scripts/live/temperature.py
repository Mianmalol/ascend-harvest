import os
import numpy as np, pandas as pd
np.set_printoptions(linewidth=220, precision=3, suppress=True)
R=os.environ['HARVEST_DATA']+'/raw/round_3_x/round_3'
D = {d: pd.read_parquet(f'day_{d}.parquet') for d in range(22, 37)}
O = {d: pd.read_csv(f'{R}/observations_round_3_day_{d}.csv', sep=';').set_index('timestamp') for d in range(22, 37)}
main = {'CARROT': 'fwd_CARROT_45', 'POTATO': 'fwd_POTATO_49', 'BROCCOLI': 'fwd_BROCCOLI_53'}
T = {d: O[d]['temperature'].reindex(D[d].index).values for d in D}
print('temperature by day: start, end, mean, sd, sd of 1-tick change')
for d in D: t=T[d]; print(d, round(t[0],2), round(t[-1],2), round(t.mean(),2), round(t.std(),2), round(np.std(np.diff(t)),3))
def ac(x, lags):
    x = x - x.mean(); v=(x*x).mean()
    return [float((x[l:]*x[:-l]).mean()/v) for l in lags]
lags=[1,5,20,50,100,200,500,1000,2000]
print('\ntemperature autocorrelation (level, within day), mean days 22-29, lags', lags)
print(np.mean([ac(T[d], lags) for d in range(22,30)], axis=0))
print('autocorr of 1-tick temp changes at lags 1..5:', np.mean([ac(np.diff(T[d]), [1,2,3,4,5]) for d in range(22,30)], axis=0))
print('\nslope and corr: change in fwd over h vs change in temperature over h (same window), days 22-29 pooled')
for c, col in main.items():
    for h in (1, 5, 20, 100, 500, 2000):
        xs=[]; ys=[]; ss=[]
        for d in range(22,30):
            f=D[d][col].values; s=D[d][c].values; t=T[d]
            xs.append(t[h::h]-t[:-h:h][:len(t[h::h])]); ys.append(f[h::h]-f[:-h:h][:len(f[h::h])]); ss.append(s[h::h]-s[:-h:h][:len(s[h::h])])
        x=np.concatenate(xs); y=np.concatenate(ys); s=np.concatenate(ss)
        ok=~np.isnan(y)
        A=np.column_stack([x[ok], s[ok], np.ones(ok.sum())]); coef=np.linalg.lstsq(A, y[ok], rcond=None)[0]
        r2=1-((y[ok]-A@coef)**2).sum()/((y[ok]-y[ok].mean())**2).sum()
        print(c, 'h', h, 'beta_temp %.2f beta_spot %.2f R2 %.3f corr(dy,dtemp) %.3f corr(dy,dspot) %.3f' % (coef[0], coef[1], r2, np.corrcoef(x[ok],y[ok])[0,1], np.corrcoef(s[ok],y[ok])[0,1]))
print('\ntick lead-lag: corr of d5 fwd at t with d5 temp at t+k*5 (k<0: temp earlier)')
for c, col in main.items():
    out=[]
    for k in range(-6,7):
        cs=[]
        for d in range(22,30):
            f=pd.Series(D[d][col].values).iloc[::5].diff(); t=pd.Series(T[d]).iloc[::5].diff().shift(-k)
            cs.append(f.corr(t))
        out.append(np.mean(cs))
    print(c, np.array(out))
