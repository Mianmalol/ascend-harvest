"""Which part of flow v1's spot logic does the work? Spot-only replays with the parts switched on one at a time.

Writes results/ablation.csv. The four flow v1 rows share its spot sizes (10/12/5/4 lots) and quote distances;
hybrid v2 as published is the reference (20-tick average center, one tick inside the bots, the same sizes). Spot-only
copies of the day files are written to a scratch folder so each run reads four books instead of up to 107.
"""
import csv, json, os, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("HARVEST_REPLAY", os.path.join(HERE, "..", "..", "..", "execution", "player-days")))
import replay
from load import DATAMODEL_DIR, SPOT, raw_path, round_of

STRAT = os.path.join(HERE, "..", "..", "..", "..", "strategies", "forward-test")
SCEN = {"us": ("us", 1.0, True), "others": ("others", 1.0, True), "inside": ("us", 1.0, False)}
ZERO = {s: 0.0 for s in SPOT}
NOBOOK = {s: [0.0, 0.0, 0.0, 0.0] for s in SPOT}
OFF = {s: 99.0 for s in SPOT}
STEPS = [
    ("hybrid v2 (20-tick average, one tick inside the bots)", "harvest_hybrid_v2.py", None),
    ("two-level fair only", "harvest_flow_v1.py", {"FLOW_BETA": ZERO, "BOOK_BETA": NOBOOK, "SPOT_GUARD": OFF}),
    ("+ order-book terms", "harvest_flow_v1.py", {"FLOW_BETA": ZERO, "SPOT_GUARD": OFF}),
    ("+ scaled flow drift", "harvest_flow_v1.py", {"SPOT_GUARD": OFF}),
    ("+ one-directional-flow guard (flow v1)", "harvest_flow_v1.py", {}),
]
SCRATCH = tempfile.mkdtemp(prefix="spot_only_")


def subset(day):
    rnd = round_of(day)
    out = {}
    for kind, col in (("prices", "product"), ("trades", "symbol")):
        dst = os.path.join(SCRATCH, f"{kind}_{day}.csv")
        if not os.path.exists(dst):
            df = pd.read_csv(raw_path(kind, rnd, day), sep=";", dtype=str, keep_default_na=False)
            df[df[col].isin(SPOT)].to_csv(dst, sep=";", index=False)
        out[kind] = dst
    return out


def one(job):
    label, path, day, scen, files = job
    ties, share, touch = SCEN[scen]
    res = replay.run(path, files["prices"], files["trades"], raw_path("observations", round_of(day), day), DATAMODEL_DIR,
                     ties, share, (), None, touch, True)
    basket = res["by_product"].get("VEGGIE_BASKET", {}).get("pnl", 0.0)
    return [label, round_of(day), day, scen, round(res["pnl"], 1), round(res["pnl"] - basket, 1), round(basket, 1)]


def main():
    days = list(range(22, 37)) + [1, 2, 3, 19, 20, 21]
    files = {d: subset(d) for d in days}
    jobs = []
    for label, name, over in STEPS:
        path = os.path.join(STRAT, name)
        if over:
            src = open(path).read() + f"\nfor _k, _v in json.loads({json.dumps(json.dumps(over))}).items():\n    globals()[_k] = _v\n"
            path = os.path.join(SCRATCH, f"variant_{len(jobs)}.py")
            open(path, "w").write(src)
        for d in days:
            for scen in (("us",) if d >= 22 else tuple(SCEN)):
                jobs.append((label, path, d, scen, files[d]))
    with ProcessPoolExecutor(4) as ex:
        rows = list(ex.map(one, jobs))
    with open(os.path.join(HERE, "..", "results", "ablation.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["step", "round", "day", "fills", "pnl", "crops", "basket"])
        w.writerows(rows)
    d = pd.DataFrame(rows, columns=["step", "round", "day", "fills", "pnl", "crops", "basket"])
    print((d.groupby(["step", "round", "fills"], sort=False).pnl.sum() / 1000).round(1).unstack(["round", "fills"]).to_string())


if __name__ == "__main__":
    main()
