"""Local no-impact reference for impact.py: the same swings replayed against the day's unchanged price file.

usage: impact_local.py [DAY]   prints the table (the published comparison is results/impact-probe.csv; data root $HARVEST_DATA)
"""
import contextlib, io, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "order-flow", "scripts"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "execution", "player-days"))
import pandas as pd          # noqa: E402
import replay                # noqa: E402
from load import raw_path, DATAMODEL_DIR   # noqa: E402

TARGETS = ("VEGGIE_BASKET", "POTATO", "CARROT", "BROCCOLI")


def local(target, day=36):
    src = open(os.path.join(HERE, "impact.py")).read().replace('TARGET = "VEGGIE_BASKET"', f'TARGET = "{target}"')
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "impact_probe.py")
        open(path, "w").write(src)
        with contextlib.redirect_stdout(io.StringIO()):
            return replay.run(path, raw_path("prices", 3, day), raw_path("trades", 3, day), raw_path("observations", 3, day),
                              DATAMODEL_DIR, "us", 1.0, (), None, True, True)


if __name__ == "__main__":
    day = int(sys.argv[1]) if len(sys.argv) > 1 else 36
    rows = []
    for t in TARGETS:
        r = local(t, day)
        p = r["by_product"][t]
        rows.append(dict(day=day, target=t, local_pnl=round(r["pnl"], 1), local_lots=p["volume"], local_end_position=p["position"]))
    out = pd.DataFrame(rows)
    print(out.to_string())
