"""An unknown spot product, a future or option on an unknown crop, a derivative without an expiry day, a one-sided,
missing or zero-volume book and malformed traderData must not raise.

usage: HARVEST_DATAMODEL=<folder with datamodel.py> python3 check_unknown_products.py TRADER.py [TRADER.py ...]
"""
import importlib.util, sys
import os
sys.path.insert(0, os.environ.get("HARVEST_DATAMODEL", "."))
import datamodel as dm

def load(path):
    spec = importlib.util.spec_from_file_location("t", path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m.Trader()

def depth(bids, asks):
    d = dm.OrderDepth(); d.buy_orders = dict(bids); d.sell_orders = {p: -v for p, v in asks}; return d

L = dm.Listing
listings = {
    "CARROT": L("CARROT", "CARROT", "X"), "PUMPKIN": L("PUMPKIN", "PUMPKIN", "X"),
    "CARROT_F39": L("CARROT_F39", "CARROT_F39", "X", "CARROT", "future", None, 39),
    "CARROT_F42": L("CARROT_F42", "CARROT_F42", "X", "CARROT", "future", None, 42),
    "CARROT_F45": L("CARROT_F45", "CARROT_F45", "X", "CARROT", "future", None, 45),
    "CARROT_F48": L("CARROT_F48", "CARROT_F48", "X", "CARROT", "future", None, 48),
    "PUMPKIN_F40": L("PUMPKIN_F40", "PUMPKIN_F40", "X", "PUMPKIN", "future", None, 40),
    "CARROT_C45_1100": L("CARROT_C45_1100", "CARROT_C45_1100", "X", "CARROT", "call", 1100, 45),
    "CARROT_P45_1100": L("CARROT_P45_1100", "CARROT_P45_1100", "X", "CARROT", "put", 1100, 45),
    "PUMPKIN_C50_10": L("PUMPKIN_C50_10", "PUMPKIN_C50_10", "X", "PUMPKIN", "call", 10, 50),
    "CARROT_C_1200": L("CARROT_C_1200", "CARROT_C_1200", "X", "CARROT", "call", 1200, None),   # no expiry day
    "CARROT_FX": L("CARROT_FX", "CARROT_FX", "X", "CARROT", "future", None, None),
}
def books(t):
    b = {
        "CARROT": depth([(1110, 20), (1107, 30)], [(1116, 20), (1119, 30)]),
        "PUMPKIN": depth([(50, 5)], [(60, 5)]),
        "CARROT_F39": depth([(1100, 10)], [(1108, 10)]), "CARROT_F42": depth([(1102, 10)], [(1110, 10)]),
        "CARROT_F45": depth([(1104, 10)], [(1112, 10)]), "CARROT_F48": depth([(1105, 10)], [(1113, 10)]),
        "PUMPKIN_F40": depth([(55, 5)], [(65, 5)]),
        "CARROT_C45_1100": depth([(60, 10)], [(68, 10)]), "CARROT_P45_1100": depth([(40, 10)], [(48, 10)]),
        "PUMPKIN_C50_10": depth([(40, 10)], [(48, 10)]),
        "CARROT_C_1200": depth([(20, 10)], [(26, 10)]), "CARROT_FX": depth([(1101, 10)], [(1109, 10)]),
    }
    if t == 2: b["CARROT_P45_1100"] = depth([], [(48, 10)])          # one-sided option
    if t == 3: b["CARROT_F42"] = depth([(1102, 10)], [])              # one-sided future
    if t == 4: del b["CARROT_F45"]                                    # missing book
    if t == 5: b["CARROT"] = depth([(1110, 20)], [])                  # one-sided spot
    if t == 6: b["CARROT"] = depth([(1110, 0), (1107, 0)], [(1116, 0), (1119, 0)])   # zero-volume levels
    return b
for path in sys.argv[1:]:
    tr = load(path); td = ""; errs = 0; seen = set()
    for t in range(8):
        own = {"CARROT": [dm.Trade("CARROT", 1112, 3, "SUBMISSION", "B07", (t - 1) * 100)], "CARROT_C45_1100": [dm.Trade("CARROT_C45_1100", 61, 2, "B66", "SUBMISSION", (t - 1) * 100)]} if t else {}
        mkt = {"CARROT": [dm.Trade("CARROT", 1116, 4, "", "", (t - 1) * 100)], "PUMPKIN": [dm.Trade("PUMPKIN", 60, 1, "", "", 0)], "CARROT_F42": [dm.Trade("CARROT_F42", 1110, 2, "", "", 0)], "CARROT_P45_1100": [dm.Trade("CARROT_P45_1100", 48, 2, "", "", 0)]} if t else {}
        for k in listings: own.setdefault(k, []); mkt.setdefault(k, [])
        if t == 7: td = '{"fair": null}'                              # malformed traderData
        st = dm.TradingState(td, t * 100, listings, books(t), own, mkt, {"CARROT": 5}, dm.Observation({"day": 37}, {}))
        try:
            res, _, td = tr.run(st)
            seen |= {s for s, o in res.items() if o}
        except Exception as e:
            errs += 1; print("  tick", t, type(e).__name__, e)
    print(path.split("/")[-1], "errors", errs, "| quoted:", sorted(seen))
