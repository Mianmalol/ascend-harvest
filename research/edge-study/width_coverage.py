"""Measure the frozen width trigger on training-day two-sided quoting opportunities."""
import csv
from pathlib import Path
import sys
from zipfile import ZipFile

import pandas as pd

crops = ["CARROT", "POTATO", "BROCCOLI"]
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["day", "product", "eligible", "triggered"])
with ZipFile(Path(sys.argv[1]).expanduser()) as archive:
    for day in range(22, 30):
        quotes = pd.read_csv(archive.open(f"round_3/prices_round_3_day_{day}.csv"),
                             sep=";", usecols=["timestamp", "product", "bid_price_1", "ask_price_1"])
        for crop in crops:
            book = quotes.loc[quotes["product"] == crop].set_index("timestamp").reindex(range(0, 1000000, 100))
            mid = (book.ask_price_1 + book.bid_price_1) / 2
            spread = book.ask_price_1 - book.bid_price_1
            travel = mid.diff().shift(1).abs().rolling(5).sum()
            eligible = (spread > 2) & travel.notna()
            writer.writerow([day, crop, eligible.sum(), (eligible & (travel > spread / 2)).sum()])
