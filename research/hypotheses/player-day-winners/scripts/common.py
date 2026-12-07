"""Shared loading for this topic: reuses the order-flow study's loaders (data root $HARVEST_DATA, see its load.py)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "order-flow", "scripts"))
RESULTS = os.path.join(HERE, "..", "results")

import numpy as np                      # noqa: E402
import pandas as pd                     # noqa: E402
from load import SPOT, book, prices, trades, raw_path, DATAMODEL_DIR   # noqa: E402,F401
from features import fair_book, prints, per_tick, frame               # noqa: E402,F401

BOT_FIT, BOT_CHECK = tuple(range(22, 30)), tuple(range(30, 37))
ROUND1, ROUND2 = (1, 2, 3), (19, 20, 21)
OPEN_DAYS = (1, 19)          # the two player days studied print by print
WEIGHTS = {"CARROT": 2, "POTATO": 3, "BROCCOLI": 1}   # basket = 2 CARROT + 3 POTATO + 1 BROCCOLI + premium
OPTION = r"_[CP]\d*_"


def quotes(day, prod):
    """Arrays of the two-level fair and the bots' best quotes and sizes for one product."""
    b = book(day, prod).ffill().bfill()
    m1 = (b.bid_price_1 + b.ask_price_1) / 2
    m2 = (b.bid_price_2 + b.ask_price_2) / 2
    fair = ((m1 + m2) / 2).where(m2.notna(), m1)
    return dict(fair=fair.values, bid=b.bid_price_1.values, ask=b.ask_price_1.values,
                bv=b.bid_volume_1.values, av=b.ask_volume_1.values)
