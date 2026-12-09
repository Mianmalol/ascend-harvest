import sys
sys.path.insert(0, "/tmp/review7")
import numpy as np, pandas as pd
o = pd.read_csv("/home/user/data/raw/day38/observations_day_38.csv", sep=";")
S = o.temperature.astype(float).ewm(span=50, adjust=False).mean().values
i = np.arange(200, 9750, 50)
hot = i[S[i] > 25]
print("hot samples", len(hot), "ticks", hot.min(), "-", hot.max(), " contiguous runs:", np.split(hot, np.where(np.diff(hot) > 50)[0] + 1).__len__())
print([ (r[0], r[-1]) for r in np.split(hot, np.where(np.diff(hot) > 50)[0] + 1)])
