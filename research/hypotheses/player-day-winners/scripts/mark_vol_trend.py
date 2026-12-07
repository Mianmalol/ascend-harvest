"""Does the option close mark follow the last stretch of the market's own implied volatility?

For each crop, series and bot day: the at-the-money implied volatility of the market every 10 ticks (three nearest
strikes, forward from put-call parity), its last value, and its average over the last 1,000 ticks. The close mark's
volatility comes from the one-lot probe of the options study (options-mm/results/option-close-marks.txt).

usage: mark_vol_trend.py ROUND3_DIR   -> results/mark-vol-trend.csv
"""
import sys
from pathlib import Path
from common import *
sys.path.insert(0, os.path.join(HERE, "..", "..", "derivatives", "options-mm"))
import analyze_marks as am

if __name__ == "__main__":
    data = Path(sys.argv[1])
    marks = am.load_marks(os.path.join(HERE, "..", "..", "derivatives", "options-mm", "results", "option-close-marks.txt"))
    per = am.mark_vs_close(marks, data)
    rows = []
    for day in sorted(per.day.unique()):
        px = pd.read_csv(data / f"prices_round_3_day_{day}.csv", sep=";", usecols=["timestamp", "product", "mid_price"])
        px = px[(px.timestamp % 1000 == 900) | (px.timestamp == px.timestamp.max())]
        opt = px[px["product"].str.contains(OPTION)].copy()
        pr = opt["product"].str.extract(r"([A-Z]+)_([CP])(\d*)_(\d+)")
        opt["crop"], opt["cp"], opt["exp"], opt["K"] = pr[0], pr[1], pr[2].replace("", "33").astype(int), pr[3].astype(int)
        for (crop, e), g in opt.groupby(["crop", "exp"]):
            if e <= day:
                continue
            w = g.pivot_table(index=["timestamp", "K"], columns="cp", values="mid_price").dropna().reset_index()
            T = (e + 1 - day - w.timestamp / 1e6) / 365
            DF = np.exp(-am.RATE * T)
            w["F"] = w.timestamp.map((w.K + (w.C - w.P) / DF).groupby(w.timestamp).median())
            call = (w.K >= w.F).values
            w["iv"] = am.ivv(np.where(call, w.C, w.P).astype(float), w.F.values, w.K.values.astype(float), T.values, DF.values, call)
            w["dist"] = (w.K - w.F).abs()
            a = w.sort_values(["timestamp", "dist"]).groupby("timestamp").head(3).groupby("timestamp").iv.mean()
            pm = per[(per.day == day) & (per.crop == crop) & (per.exp == e)].assign(dist=lambda x: (x.K - x.F_mark).abs()).sort_values("dist").head(3)
            rows.append(dict(day=day, crop=crop, expiry=e, mark_vol=pm.iv_mark.mean(), last_vol=a.iloc[-1], avg_vol_last_1000=a.iloc[-100:].mean()))
    Z = pd.DataFrame(rows)
    Z["mark_minus_last"] = Z.mark_vol - Z.last_vol
    Z["last_minus_avg"] = Z.last_vol - Z.avg_vol_last_1000
    Z.round(4).to_csv(f"{RESULTS}/mark-vol-trend.csv", index=False)
    for name, g in [("days 22-29", Z[Z.day <= 29]), ("days 30-36", Z[Z.day >= 30]), ("all", Z)]:
        print(name, "series-days", len(g), "corr", round(np.corrcoef(g.last_minus_avg, g.mark_minus_last)[0, 1], 2),
              "slope", round((g.last_minus_avg * g.mark_minus_last).sum() / (g.last_minus_avg ** 2).sum(), 2),
              "sd of mark minus last", round(g.mark_minus_last.std(), 3), "after the rule", round((g.mark_minus_last - g.last_minus_avg).std(), 3))
