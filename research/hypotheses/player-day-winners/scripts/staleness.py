"""How quickly do the bots' best quotes change? Measures what re-sending an order priced k ticks ago would cost.

For each product family on bot days 34-36: the share of ticks where the bots' best bid and ask are both unchanged
from k ticks earlier, and the share where a quote placed one tick inside the bots' best k ticks ago would now cross
the bots' other side (an unintended trade at a bad price). For futures and options the last two columns repeat
the crossing share on the ticks where the crop's own spot fair moved less than QUIET since the order was priced,
which a trader that reads spot every tick can check for free.

usage: staleness.py   -> results/quote-staleness.csv
"""
import re
from common import *

DAYS = (34, 35, 36)
LAGS = (1, 2, 4, 8, 16)
QUIET = 2.0


def family(sym):
    crop = sym.split("_")[0]
    if sym in SPOT:
        return "spot crops and basket"
    return ("options, " if re.search(OPTION, sym) else "futures, ") + crop


if __name__ == "__main__":
    import re
    acc = {}
    for day in DAYS:
        spot = {c: quotes(day, c)["fair"] for c in WEIGHTS}
        for sym in sorted(prices(day)["product"].unique()):
            b = book(day, sym)
            bid, ask = b.bid_price_1.values, b.ask_price_1.values
            s = spot.get(sym.split("_")[0])
            for k in LAGS:
                ok = ~(np.isnan(bid[k:]) | np.isnan(ask[k:]) | np.isnan(bid[:-k]) | np.isnan(ask[:-k]))
                same = (bid[k:] == bid[:-k]) & (ask[k:] == ask[:-k])
                cross = (bid[:-k] + 1 >= ask[k:]) | (ask[:-k] - 1 <= bid[k:])
                quiet = ok if s is None or sym in SPOT else ok & (np.abs(s[k:] - s[:-k]) < QUIET)
                a = acc.setdefault((family(sym), k), [0, 0, 0, 0, 0])
                a[0] += ok.sum(); a[1] += (same & ok).sum(); a[2] += (cross & ok).sum()
                a[3] += quiet.sum(); a[4] += (cross & quiet).sum()
    out = pd.DataFrame([dict(family=f, ticks_old=k, share_quotes_unchanged=a[1] / a[0], share_would_cross=a[2] / a[0],
                             share_ticks_spot_quiet=a[3] / a[0], share_would_cross_when_spot_quiet=a[4] / max(a[3], 1))
                        for (f, k), a in sorted(acc.items())])
    out.to_csv(os.path.join(RESULTS, "quote-staleness.csv"), index=False, float_format="%.4f")
    print(out.pivot(index="family", columns="ticks_old", values="share_quotes_unchanged").round(3).to_string())
    for col in ("share_would_cross", "share_ticks_spot_quiet", "share_would_cross_when_spot_quiet"):
        print(col); print(out.pivot(index="family", columns="ticks_old", values=col).round(4).to_string())
