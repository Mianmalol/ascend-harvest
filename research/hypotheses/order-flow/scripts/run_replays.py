"""Replay traders over the 15 bot days and the 6 player days; one CSV row per trader, day and fill assumption.

usage: run_replays.py OUT.csv name=path[@HIDDEN,SYMBOLS] [name=path ...]
Symbols after @ are hidden from that trader (hybrid v2 and options v1 raise on Round 1's SUNLIGHT_INDEX every
tick, so they are replayed with it hidden, as in the player-day stress test). Data root: $HARVEST_DATA (see
load.py). Fill assumptions on player days:
  us      a print at our price fills us before other players; prints at the bots' quotes fill us when we are better
  others  a print at our price fills us only after the players who traded
  inside  as us, but prints at the bots' quotes never fill us
Bot days have no other players, so only "us" is run. Our fills are removed from the next tick's tape.
"""
import csv, os, sys
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("HARVEST_REPLAY", os.path.join(HERE, "..", "..", "..", "execution", "player-days")))
import replay
from load import raw_path, round_of, DATAMODEL_DIR

SCEN = {"us": ("us", 1.0, True), "others": ("others", 1.0, True), "inside": ("us", 1.0, False)}
BOT = list(range(22, 37)); PLAYER = [1, 2, 3, 19, 20, 21]


def one(job):
    name, path, hidden, day, scen = job
    ties, share, touch = SCEN[scen]
    rnd = round_of(day)
    res = replay.run(path, raw_path("prices", rnd, day), raw_path("trades", rnd, day), raw_path("observations", rnd, day),
                     DATAMODEL_DIR, ties, share, hidden, None, touch, True)
    g = {"crops": 0.0, "basket": 0.0, "futures": 0.0, "options": 0.0}
    vol = 0
    for sym, v in res["by_product"].items():
        k = "futures" if replay.FUT_RE.match(sym) else "options" if replay.OPT_RE.match(sym) else "basket" if sym == "VEGGIE_BASKET" else "crops"
        g[k] += v["pnl"]; vol += v["volume"]
    return [name, ",".join(hidden), rnd, day, scen, round(res["pnl"], 1)] + [round(g[k], 1) for k in ("crops", "basket", "futures", "options")] + [vol, res["errors"], res["rejected"], round(res["cpu_us_mean"], 1)]


def main():
    out = sys.argv[1]
    traders = []
    for a in sys.argv[2:]:
        name, rest = a.split("=", 1)
        path, _, hidden = rest.partition("@")
        traders.append((name, path, tuple(h for h in hidden.split(",") if h)))
    jobs = [(n, p, h, d, "us") for n, p, h in traders for d in BOT] + [(n, p, h, d, s) for n, p, h in traders for d in PLAYER for s in SCEN]
    with ProcessPoolExecutor(4) as ex:
        rows = list(ex.map(one, jobs))
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["trader", "hidden", "round", "day", "fills", "pnl", "crops", "basket", "futures", "options", "lots", "errors", "rejected", "cpu_us_local"])
        w.writerows(rows)


if __name__ == "__main__":
    main()
