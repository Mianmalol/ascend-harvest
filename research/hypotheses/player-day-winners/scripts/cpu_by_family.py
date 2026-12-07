"""Where flow v1's CPU goes: replay day 36 with product families hidden and time Trader.run locally.

Local Python is not the exchange's (flow v1 measured about 100 microseconds there on 65-product days); read the
shares, not the levels.

usage: cpu_by_family.py   -> results/cpu-by-family.csv
"""
import re
import tempfile
from common import *
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "execution", "player-days"))
import replay

DAY = 36
TRADER = os.path.join(HERE, "..", "..", "..", "..", "strategies", "forward-test", "harvest_flow_v1.py")


def cut(kind, hidden, tag):
    src = raw_path(kind, 3, DAY)
    if not hidden:
        return src
    df = pd.read_csv(src, sep=";", dtype=str, keep_default_na=False)
    dst = os.path.join(tempfile.gettempdir(), f"{kind}_{DAY}_{tag}.csv")
    df[~df["product" if kind == "prices" else "symbol"].isin(hidden)].to_csv(dst, sep=";", index=False)
    return dst


if __name__ == "__main__":
    syms = pd.read_csv(raw_path("prices", 3, DAY), sep=";", usecols=["product"])["product"].unique().tolist()
    fut = [s for s in syms if re.search(r"_F\d+$", s)]
    opt = [s for s in syms if re.search(OPTION, s)]
    rows = []
    for name, hidden in (("all 65 products", ()), ("without options", tuple(opt)), ("without futures", tuple(fut)), ("spot only", tuple(opt + fut))):
        best = None
        for _ in range(3):
            res = replay.run(TRADER, cut("prices", hidden, name.replace(" ", "_")), cut("trades", hidden, name.replace(" ", "_")),
                             raw_path("observations", 3, DAY), DATAMODEL_DIR, "us", 1.0, hidden, None, True, True)
            best = res["cpu_us_mean"] if best is None else min(best, res["cpu_us_mean"])
        rows.append(dict(case=name, products=len(syms) - len(hidden), local_cpu_us=round(best, 1), replay_pnl=round(res["pnl"])))
        print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv(f"{RESULTS}/cpu-by-family.csv", index=False)
