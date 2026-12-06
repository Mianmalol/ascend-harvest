"""Option-market diagnostics for Harvest III days 22-36.

Stage 1 of the options gallery: reads the frozen market archive, fits put-call parity across strikes on every
tick (implied forward and discount factor), computes Black-76 implied volatilities, and writes compact CSV
summaries next to the figures. plot.py draws the figures from those CSVs.

    python3 research/plots/options/analyze.py data/raw/ascend_algo_round_3_data.zip --work /tmp/harvest-options --out-dir research/plots/options
"""
import argparse, hashlib, io, re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from scipy.stats import norm

ARCHIVE_SHA = "dbacf4b5c8d9ed980f30dacd706b81cb3aeb60d2dbecd79fdfca7bbe74837e04"
DAYS = range(22, 37)
OPT = re.compile(r"^(CARROT|POTATO|BROCCOLI)_([CP])(\d*)_(\d+)$")
OLD_EXPIRY = 33  # Round 2 series without an expiry in the symbol expires at the end of day 33 (exchange rules)
MAIN = {"CARROT": 45, "POTATO": 49, "BROCCOLI": 53}
# Option series whose expiry matches a listed future, and the days on which both trade.
MATCHED = [("CARROT", 33, range(22, 34), "CARROT_F33"), ("CARROT", 45, range(31, 37), "CARROT_F45"),
           ("POTATO", 49, range(35, 37), "POTATO_F49")]


def b76(F, K, T, sig, DF, call):
    sd = sig * np.sqrt(T)
    d1 = np.log(F / K) / sd + 0.5 * sd
    c = DF * (F * norm.cdf(d1) - K * norm.cdf(d1 - sd))
    return np.where(call, c, c - DF * (F - K))


def implied_vol(price, F, K, T, DF, call, lo=0.01, hi=6.0):
    a, b = np.full(price.shape, lo), np.full(price.shape, hi)
    for _ in range(60):
        m = (a + b) / 2
        up = b76(F, K, T, m, DF, call) < price
        a, b = np.where(up, m, a), np.where(up, b, m)
    out = (a + b) / 2
    intrinsic = DF * np.maximum(np.where(call, F - K, K - F), 0)
    out[(price <= intrinsic + 1e-9) | (out > hi - 1e-3)] = np.nan
    return out


def load_day(archive, d, work):
    cols = ["timestamp", "product", "bid_price_1", "bid_volume_1", "ask_price_1", "ask_volume_1"]
    with ZipFile(archive) as z:
        p = pd.read_csv(z.open(f"round_3/prices_round_3_day_{d}.csv"), sep=";", usecols=cols)
        o = pd.read_csv(z.open(f"round_3/observations_round_3_day_{d}.csv"), sep=";",
                        usecols=["timestamp", "weather", "pest_alert", "temperature"])
    ok = (p.bid_price_1 < p.ask_price_1) & (p.bid_volume_1 > 0) & (p.ask_volume_1.abs() > 0)
    p["mid"] = ((p.bid_price_1 + p.ask_price_1) / 2).where(ok)
    p["spr"] = (p.ask_price_1 - p.bid_price_1).where(ok)
    p["tick"] = p.timestamp // 100
    o["tick"] = o.timestamp // 100
    return p, o


def day_stage(args):
    archive, d, work = args
    p, obs = load_day(archive, d, work)
    under = p[~p["product"].str.match(OPT)]
    mids = under.pivot(index="tick", columns="product", values="mid")
    quotes = under.pivot(index="tick", columns="product", values=["bid_price_1", "ask_price_1"])

    o = p[p["product"].str.match(OPT)].copy()
    parts = o["product"].str.extract(OPT)
    o["crop"], o["kind"], o["K"] = parts[0], parts[1], parts[3].astype(int)
    o["exp"] = parts[2].replace("", str(OLD_EXPIRY)).astype(int)
    w = o.pivot_table(index=["tick", "crop", "exp", "K"], columns="kind",
                      values=["mid", "spr", "bid_price_1", "ask_price_1"])
    w.columns = [f"{a}_{c}" for a, c in w.columns]
    w = w.dropna(subset=["mid_C", "mid_P"]).reset_index()

    # Put-call parity across strikes: C - P = DF*F - DF*K, fitted by least squares on each tick and series.
    w["y"] = w.mid_C - w.mid_P
    keys = [w.tick, w.crop, w.exp]
    dk = w.K - w.groupby(keys).K.transform("mean")
    dy = w.y - w.groupby(keys).y.transform("mean")
    fit = pd.DataFrame({"slope": (dk * dy).groupby(keys).sum() / (dk ** 2).groupby(keys).sum(),
                        "kbar": w.groupby(keys).K.mean(), "ybar": w.groupby(keys).y.mean(),
                        "n": w.groupby(keys).size()}).reset_index()
    fit = fit[fit.n >= 3]
    fit["DF"] = -fit.slope
    fit["F"] = (fit.ybar + fit.DF * fit.kbar) / fit.DF
    fit["T"] = (fit.exp + 1 - d - fit.tick / 10_000) / 365
    fit["rate"] = -np.log(fit.DF) / fit["T"]
    w = w.merge(fit[["tick", "crop", "exp", "DF", "F", "T"]], on=["tick", "crop", "exp"])
    n = len(w)
    for k in "CP":
        w[f"iv_{k}"] = implied_vol(w[f"mid_{k}"].values, w.F.values, w.K.values.astype(float), w["T"].values,
                                   w.DF.values, np.full(n, k == "C"))
    w["m"] = np.log(w.K / w.F) / np.sqrt(w["T"])           # standardised moneyness
    w["iv"] = np.where(w.K >= w.F, w.iv_C, w.iv_P)          # out-of-the-money leg

    # Quadratic smile in m per tick and series; residual = quoted mid minus smile price.
    v = w.dropna(subset=["iv"])
    X = np.stack([np.ones(len(v)), v.m.values, v.m.values ** 2], 1)
    key = v.groupby(["tick", "crop", "exp"]).ngroup().values
    G = key.max() + 1
    XtX = np.zeros((G, 3, 3)); Xty = np.zeros((G, 3))
    for i in range(3):
        Xty[:, i] = np.bincount(key, X[:, i] * v.iv.values, G)
        for j in range(3):
            XtX[:, i, j] = np.bincount(key, X[:, i] * X[:, j], G)
    good = np.bincount(key, minlength=G) >= 5
    coef = np.full((G, 3), np.nan)
    coef[good] = np.linalg.solve(XtX[good], Xty[good][..., None])[..., 0]
    v = v.assign(ivfit=(X * coef[key]).sum(1))
    for k in "CP":
        v[f"res_{k}"] = v[f"mid_{k}"] - b76(v.F.values, v.K.values.astype(float), v["T"].values, v.ivfit.values,
                                           v.DF.values, np.full(len(v), k == "C"))
    out = {}

    # 1. Smile: median IV by strike for the day.
    out["smile"] = v.groupby(["crop", "exp", "K"]).agg(m=("m", "median"), iv=("iv", "median"),
                                                       n=("iv", "size")).reset_index().assign(day=d)
    # 2. Rates implied by parity.
    out["rates"] = fit.groupby(["crop", "exp"]).agg(rate=("rate", "median"), DF=("DF", "median"),
                                                    F_open=("F", "first"), F_close=("F", "last")).reset_index().assign(day=d)
    # 3. ATM IV vs realised volatility of the implied forward and spot.
    def rv(s, h):
        s = s.reindex(range(10_000)).ffill()
        r = np.log(s).diff(h)[::h].dropna()
        return float(np.sqrt((r ** 2).mean() * 10_000 / h * 365))
    rows = []
    atm = v.assign(am=v.m.abs()).sort_values("am").drop_duplicates(["tick", "crop", "exp"])
    for (crop, exp), g in fit.groupby(["crop", "exp"]):
        a = atm[(atm.crop == crop) & (atm.exp == exp)]
        rows.append(dict(day=d, crop=crop, exp=exp, atm_iv=a.ivfit.median(),
                         rv_forward=rv(g.set_index("tick").F, 100), rv_spot=rv(mids[crop], 100)))
    out["ivrv"] = pd.DataFrame(rows)
    # 4. Residual reversion per option.
    rows = []
    for (crop, exp, K), g in v.groupby(["crop", "exp", "K"]):
        g = g.set_index("tick").reindex(range(10_000))
        for k in "CP":
            r, mid, spr = g[f"res_{k}"], g[f"mid_{k}"], g[f"spr_{k}"]
            for h in (1, 5, 20, 100, 500):
                dr, dm = r.shift(-h) - r, mid.shift(-h) - mid
                ok = r.notna() & dr.notna() & dm.notna()
                if ok.sum() < 500:
                    continue
                rows.append(dict(day=d, crop=crop, exp=exp, K=K, kind=k, h=h, n=int(ok.sum()),
                                 beta_res=np.polyfit(r[ok], dr[ok], 1)[0], beta_mid=np.polyfit(r[ok], dm[ok], 1)[0],
                                 sd_res=r[ok].std(), mean_abs_res=r[ok].abs().mean(), half_spread=spr[ok].median() / 2))
    out["residual"] = pd.DataFrame(rows)
    # 5. Executable box spreads (adjacent strikes) and conversions against the same-expiry future.
    rows = []
    for (crop, exp), g in w.groupby(["crop", "exp"]):
        DF = g.DF.median()
        g = g.sort_values(["tick", "K"])
        nxt = g.groupby("tick")[["K", "bid_price_1_C", "ask_price_1_C", "bid_price_1_P", "ask_price_1_P"]].shift(-1)
        width = nxt.K - g.K
        long_box = DF * width - (g.ask_price_1_C - nxt.bid_price_1_C + nxt.ask_price_1_P - g.bid_price_1_P)
        short_box = (g.bid_price_1_C - nxt.ask_price_1_C + nxt.bid_price_1_P - g.ask_price_1_P) - DF * width
        box = np.maximum(long_box, short_box).dropna()
        row = dict(day=d, crop=crop, exp=exp, box_obs=len(box), box_positive=int((box > 0).sum()), box_best=box.max())
        fut = next((f for c, e, ds, f in MATCHED if c == crop and e == exp and d in ds), None)
        if fut:
            fb = quotes[("bid_price_1", fut)].rename("fb"); fa = quotes[("ask_price_1", fut)].rename("fa")
            j = g.join(fb, on="tick").join(fa, on="tick").dropna(subset=["fb", "fa"])
            conv = DF * (j.fb - j.K) - (j.ask_price_1_C - j.bid_price_1_P)   # buy call, sell put, sell future
            rev = (j.bid_price_1_C - j.ask_price_1_P) - DF * (j.fa - j.K)    # sell call, buy put, buy future
            best = np.maximum(conv, rev).groupby(j.tick).max()
            row.update(conv_ticks=len(best), conv_ticks_positive=int((best > 0).sum()),
                       conv_median_positive=best[best > 0].median(), conv_best=best.max())
        rows.append(row)
    out["arbitrage"] = pd.DataFrame(rows)
    # 6. Options-implied forward vs futures: basis, lead-lag and reversion.
    rows, lags, bins = [], [], []
    for crop, exp, ds, fut in MATCHED:
        if d not in ds:
            continue
        x = fit[(fit.crop == crop) & (fit.exp == exp)].set_index("tick")[["F"]].reindex(range(10_000))
        x["fut"], x["spot"] = mids[fut], mids[crop]
        x["fut_spread"] = quotes[("ask_price_1", fut)] - quotes[("bid_price_1", fut)]
        x["basis"] = x.F - x.fut
        if d == 31 and exp == 45:
            blocks = x.groupby(x.index // 50)[["F", "fut", "spot", "basis"]].mean()
            blocks.index = blocks.index * 50
            out["day31"] = blocks.reset_index().rename(columns={"tick": "block_start"})
        rows.append(dict(day=d, crop=crop, exp=exp, basis_mean=x.basis.mean(), basis_sd=x.basis.std(),
                         fut_half_spread=x.fut_spread.median() / 2,
                         share_beyond_half_spread=float((x.basis.abs() > x.fut_spread / 2).mean()),
                         basis_autocorr_100=x.basis.autocorr(100)))
        dF, dU, dS = x.F.diff(), x.fut.diff(), x.spot.diff()
        for lag in range(-10, 11):
            lags.append(dict(day=d, crop=crop, exp=exp, lag=lag, forward_vs_future=dF.corr(dU.shift(lag)),
                             forward_vs_spot=dF.corr(dS.shift(lag)), future_vs_spot=dU.corr(dS.shift(lag))))
        for h in (1, 5, 20, 100, 500):
            y = pd.DataFrame({"basis": x.basis, "dfut": x.fut.shift(-h) - x.fut, "dfwd": x.F.shift(-h) - x.F}).dropna()
            bins.append(dict(day=d, crop=crop, exp=exp, h=h, n=len(y), basis_sd=y.basis.std(),
                             future_slope=np.polyfit(y.basis, y.dfut, 1)[0], forward_slope=np.polyfit(y.basis, y.dfwd, 1)[0]))
    out["basis"] = pd.DataFrame(rows); out["leadlag"] = pd.DataFrame(lags)
    out["basis_reversion"] = pd.DataFrame(bins)
    # 7. Weather: ATM IV and forward / spot moves around temperature, by pest alert.
    rows = []
    for crop, exp in MAIN.items():
        a = atm[(atm.crop == crop) & (atm.exp == exp)].set_index("tick").reindex(range(10_000))
        a = a.join(obs.set_index("tick")[["temperature", "pest_alert", "weather"]], rsuffix="_o")
        temp = a.temperature.ffill().ewm(span=20).mean()
        lF, lS = np.log(a.F.ffill()), np.log(mids[crop].reindex(range(10_000)).ffill())
        idx = np.arange(400, 9_800, 25)
        dT = temp.diff(50).iloc[idx]
        r = dict(day=d, crop=crop)
        r["corr_forward_same"] = dT.corr(lF.diff(50).iloc[idx]); r["corr_spot_same"] = dT.corr(lS.diff(50).iloc[idx])
        for f in (10, 50, 200):
            r[f"corr_forward_next{f}"] = dT.corr((lF.shift(-f) - lF).iloc[idx])
            r[f"corr_spot_next{f}"] = dT.corr((lS.shift(-f) - lS).iloc[idx])
        iv = a.ivfit - a.ivfit.mean()
        for state in ("none", "low", "high"):
            r[f"iv_dev_pest_{state}"] = iv[a.pest_alert == state].mean(); r[f"n_pest_{state}"] = int((a.pest_alert == state).sum())
        rows.append(r)
    out["weather"] = pd.DataFrame(rows)
    # 8. Which futures move in lockstep with the options-implied forward, and how the crops' forwards co-move.
    rows, fwd = [], {}
    for crop, exp in MAIN.items():
        f = fit[(fit.crop == crop) & (fit.exp == exp)].set_index("tick").F.reindex(range(10_000))
        fwd[crop] = np.log(f)
        for sym in mids.columns:
            m = re.fullmatch(crop + r"_F(\d+)", sym)
            if m:
                r = np.log(mids[sym]) - fwd[crop]
                rows.append(dict(day=d, crop=crop, future=sym, days_to_expiry=int(m.group(1)) - d,
                                 log_ratio_mean=r.mean(), log_ratio_sd=r.std(), log_ratio_autocorr_100=r.autocorr(100)))
    out["anchor"] = pd.DataFrame(rows)
    L = pd.DataFrame(fwd)
    S = np.log(mids[list(MAIN)].reindex(range(10_000)))
    rows = []
    for h in (1, 10, 100):
        a, b = L.diff(h).iloc[::h], S.diff(h).iloc[::h]
        for x, y in (("CARROT", "POTATO"), ("CARROT", "BROCCOLI"), ("POTATO", "BROCCOLI")):
            rows.append(dict(day=d, h=h, pair=f"{x}-{y}", forward_corr=a[x].corr(a[y]), spot_corr=b[x].corr(b[y])))
    out["crosscrop"] = pd.DataFrame(rows)
    for name, frame in out.items():
        frame.to_parquet(Path(work) / f"{name}_{d}.parquet")
    return d


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("archive", type=Path)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    with a.archive.open("rb") as s:
        if hashlib.file_digest(s, "sha256").hexdigest() != ARCHIVE_SHA:
            ap.error("Expected the frozen Harvest III market archive")
    a.work.mkdir(parents=True, exist_ok=True); a.out_dir.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(a.jobs) as ex:
        list(ex.map(day_stage, [(a.archive, d, a.work) for d in DAYS]))
    names = ["smile", "rates", "ivrv", "residual", "arbitrage", "basis", "leadlag", "basis_reversion", "weather", "day31", "anchor", "crosscrop"]
    for name in names:
        files = sorted(a.work.glob(f"{name}_[0-9][0-9].parquet"))
        frame = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
        if name == "residual":   # keep it compact: one row per series, horizon and day
            frame = frame.groupby(["day", "crop", "exp", "h"], as_index=False).median(numeric_only=True).drop(columns="K")
        frame.round(6).to_csv(a.out_dir / f"{name}.csv", index=False)
        print(f"{name}: {len(frame):,} rows")


if __name__ == "__main__":
    main()
