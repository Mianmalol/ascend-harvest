"""Run replay.py for several traders, days and fill scenarios in parallel; write one CSV row per run.

Usage: python3 run_days.py OUT.csv --data DIR --datamodel DIR --days 22,23 --round 3
           --trader NAME=PATH [--trader NAME=PATH ...] [--scenario NAME:TIES:SHARE ...] [--exclude SYM,...]
           [--fills-dir DIR]

DIR holds prices_round_{R}_day_{D}.csv, trades_round_{R}_day_{D}.csv and observations_round_{R}_day_{D}.csv.
Scenario NAME:TIES:SHARE[:notouch]. Default tape:us:1.0 (ties go to us, every eligible print can fill us in full).
notouch: prints at or past the recorded touch cannot fill us (see replay.py).
"""
import argparse
import csv
import os
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import replay  # noqa: E402

GROUPS = (("spot_crops", lambda s: s in ("CARROT", "POTATO", "BROCCOLI")),
          ("basket", lambda s: s == "VEGGIE_BASKET"),
          ("futures", lambda s: replay.FUT_RE.match(s) is not None),
          ("options", lambda s: replay.OPT_RE.match(s) is not None))


def one(job):
    name, path, rnd, day, scen, ties, share, touch, data, dm, exclude, fills_dir = job
    stem = f"round_{rnd}_day_{day}.csv"
    fills = os.path.join(fills_dir, f"{name}_{scen}_r{rnd}_d{day}.csv") if fills_dir else None
    res = replay.run(path, os.path.join(data, "prices_" + stem), os.path.join(data, "trades_" + stem),
                     os.path.join(data, "observations_" + stem), dm, ties, share, exclude, fills, touch)
    row = {"trader": name, "scenario": scen, "round": rnd, "day": day, "pnl": round(res["pnl"], 2)}
    for g, f in GROUPS:
        items = [v for s, v in res["by_product"].items() if f(s)]
        row[f"{g}_pnl"] = round(sum(v["pnl"] for v in items), 2)
        row[f"{g}_volume"] = sum(v["volume"] for v in items)
        row[f"{g}_abs_end_pos"] = sum(abs(v["position"]) for v in items)
    row["rejected"] = res["rejected"]
    row["errors"] = res["errors"]
    row["cpu_us_mean"] = round(res["cpu_us_mean"], 1)
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--data", required=True)
    ap.add_argument("--datamodel", required=True)
    ap.add_argument("--round", type=int, required=True)
    ap.add_argument("--days", required=True)
    ap.add_argument("--trader", action="append", required=True)
    ap.add_argument("--scenario", action="append")
    ap.add_argument("--exclude", default="")
    ap.add_argument("--fills-dir")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    scen = [(s.split(":") + ["touch"])[:4] for s in (a.scenario or ["tape:us:1.0"])]
    excl = tuple(s for s in a.exclude.split(",") if s)
    jobs = [(n, p, a.round, int(d), sn, t, float(sh), tc != "notouch", a.data, a.datamodel, excl, a.fills_dir)
            for n, p in (t.split("=", 1) for t in a.trader)
            for d in a.days.split(",") for sn, t, sh, tc in scen]
    with ProcessPoolExecutor(a.workers) as ex:
        rows = list(ex.map(one, jobs))
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r["trader"], r["scenario"], r["day"], r["pnl"], r["errors"], r["rejected"])


if __name__ == "__main__":
    main()
