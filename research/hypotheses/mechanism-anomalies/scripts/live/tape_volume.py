import sys, os, re
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'order-flow', 'scripts'))

import load
def grp(s):
    if re.search(r'_[CP]\d*_', s): return 'opt_'+s.split('_')[0]
    if re.search(r'_F\d', s): return 'fut_'+s.split('_')[0]
    return s
def day(d):
    p=load.prices(d)[['timestamp','product','bid_price_1','ask_price_1']]; t=load.trades(d)
    m=t.merge(p, left_on=['timestamp','symbol'], right_on=['timestamp','product'], how='left')
    m['g']=m['symbol'].map(grp)
    m['touch']=(m.price>=m.ask_price_1)|(m.price<=m.bid_price_1)
    return m.groupby('g').apply(lambda x: pd.Series({'lots':x.quantity.sum(),'touch_pct':100*x.quantity[x.touch].sum()/x.quantity.sum()}))
bot=pd.concat([day(d) for d in (34,35,36)]).groupby(level=0).mean().round(0)
pl=pd.concat([day(d) for d in (19,20,21)]).groupby(level=0).mean().round(0)
print('bot days 34-36 mean per day'); print(bot.T.to_string())
print('player days 19-21 mean per day'); print(pl.T.to_string())
