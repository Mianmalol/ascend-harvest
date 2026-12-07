import sys, os, re
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'order-flow', 'scripts'))

import load
OPT = re.compile(r"^([A-Z]+)_([CP])(\d*)_(\d+)$")
FUT = re.compile(r"^([A-Z]+)_F(\d+)$")
def build(day):
    df = load.prices(day)
    mid = df.pivot(index='timestamp', columns='product', values='mid_price')
    out = {}
    series = {}
    for s in mid.columns:
        m = OPT.match(s)
        if m:
            exp = int(m.group(3)) if m.group(3) else 33
            series.setdefault((m.group(1), exp), {}).setdefault(float(m.group(4)), {})[m.group(2)] = s
    for (crop, exp), ks in series.items():
        K = np.array(sorted(k for k, v in ks.items() if 'C' in v and 'P' in v))
        if len(K) < 3 or exp - day < 1: continue
        Y = np.column_stack([(mid[ks[k]['C']] - mid[ks[k]['P']]).values for k in K])
        ok = ~np.isnan(Y).any(axis=1)
        n = len(K); sk = K.sum(); skk = (K*K).sum()
        sy = Y.sum(axis=1); sky = (Y*K).sum(axis=1)
        b = (n*sky - sk*sy)/(n*skk - sk*sk); a = (sy - b*sk)/n
        f = -a/b; f[~ok] = np.nan
        out[f'fwd_{crop}_{exp}'] = f
        out[f'df_{crop}_{exp}'] = -b
        # ATM straddle time value proxy
        j = np.abs(K[None,:] - np.nan_to_num(f, nan=K.mean())[:,None]).argmin(axis=1)
        C = np.column_stack([mid[ks[k]['C']].values for k in K]); P = np.column_stack([mid[ks[k]['P']].values for k in K])
        r = np.arange(len(f))
        out[f'str_{crop}_{exp}'] = C[r,j] + P[r,j] - np.abs(f - K[j])*(-b)
    o = pd.DataFrame(out, index=mid.index)
    for s in mid.columns:
        if FUT.match(s) or s in ('CARROT','POTATO','BROCCOLI','VEGGIE_BASKET'):
            o[s] = mid[s]
    o.to_parquet(f'day_{day}.parquet')
    return o
if __name__ == '__main__':
    for d in range(22, 37):
        o = build(d)
        print(d, [c for c in o.columns if c.startswith('fwd_')], flush=True)
