import os
import numpy as np, pandas as pd
pd.set_option('display.width',250); pd.set_option('display.max_columns',40)
R=os.environ['HARVEST_DATA']+'/raw/round_3_x/round_3'
mk=pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'derivatives', 'futures-curve', 'results', 'close-marks.csv'))
far=mk[mk.days_to_expiry>=7].copy(); far['off']=far.close_mark-far.close_mid
g=far.groupby(['day','crop']).agg(off=('off','mean'), mark=('close_mark','mean'), mid=('close_mid','mean'), fwdmark=('options_forward_mark','first'), fwdmid=('options_forward_mid','first')).reset_index()
D={d: pd.read_parquet(f'day_{d}.parquet') for d in range(22,37)}
O={d: pd.read_csv(f'{R}/observations_round_3_day_{d}.csv', sep=';').set_index('timestamp') for d in range(22,37)}
wx=['sunshine','rainfall','temperature','humidity','wind_speed','soil_moisture']
rows=[]
for _,r in g.iterrows():
    d=int(r.day); c=r.crop; x=D[d]; o=O[d]
    row=dict(day=d,crop=c,off=r.off,mark=r.mark,farmid=r.mid,spot_close=x[c].iloc[-1],spot_open=x[c].iloc[0],
             mark_minus_spot=r.mark-x[c].iloc[-1], farmid_minus_spot=r.mid-x[c].iloc[-1], fwd_minus_far=r.fwdmid-r.mid)
    for w in wx:
        row[w+'_end']=o[w].iloc[-200:].mean(); row[w+'_day']=o[w].mean()
    if d<36:
        y=D[d+1]; row['next_open_spot']=y[c].iloc[0]; row['next_close_spot']=y[c].iloc[-1]
        nf=[s for s in y.columns if s.startswith(c+'_F') and int(s.split('_F')[1])-(d+1)>=7]
        row['next_open_far']=y[nf].iloc[0].mean(); row['gap_far']=row['next_open_far']-r.mid
    rows.append(row)
df=pd.DataFrame(rows)
df.to_csv('offsets.csv',index=False)
print(df[['day','crop','off','mark','farmid','spot_close','mark_minus_spot','farmid_minus_spot','gap_far','temperature_end','temperature_day']].round(1).to_string())
print('\ncorrelations of the shared offset (mark - far mid at close) with close-time observables, all 45 crop-days and by crop')
cols=[c for c in df.columns if c not in ('day','crop','off','mark','farmid','next_open_spot','next_close_spot','next_open_far')]
print(pd.DataFrame({'all':df[cols].corrwith(df.off), **{c:df[df.crop==c][cols].corrwith(df[df.crop==c].off) for c in ('CARROT','POTATO','BROCCOLI')}}).round(2).to_string())
