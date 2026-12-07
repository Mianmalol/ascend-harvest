"""Probe, not a strategy: do our own marketable orders move the bots' prices, how fast, and does it last?

Not yet run. One official bot-only backtest per TARGET. The probe stays flat for 1,000 ticks, then every 1,000
ticks swings between +limit and -limit by taking only the bots' best quote. Every 10 ticks it records the
two-level fair of the four spot products and prints them in blocks. Three readings answer the question:
  1. recorded fairs minus the same day's fairs in the price file (the day without us) = our effect on prices;
  2. our fill prices against the file's quotes at the same ticks = how the quotes moved while we were taking;
  3. official P&L minus what the same swings earn against the file's unchanged prices = what the effect is worth.
"""
import json
from datamodel import Order

TARGET = "VEGGIE_BASKET"          # run once each for VEGGIE_BASKET, POTATO, CARROT, BROCCOLI
LIMIT = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40, "VEGGIE_BASKET": 30}[TARGET]
WATCH = ("CARROT", "POTATO", "BROCCOLI", "VEGGIE_BASKET")
SWING = 1000


class Trader:
    def __init__(self):
        self.rows = []

    def run(self, state):
        t = state.timestamp // 100
        depths = state.order_depths
        if t % 10 == 0:
            row = [t]
            for s in WATCH:
                d = depths.get(s)
                if d and d.buy_orders and d.sell_orders:
                    b = sorted(d.buy_orders, reverse=True)
                    a = sorted(d.sell_orders)
                    m = (b[0] + a[0]) / 2
                    if len(b) > 1 and len(a) > 1:
                        m = (m + (b[1] + a[1]) / 2) / 2
                    row.append(round(m, 2))
                else:
                    row.append(None)
            self.rows.append(row)
        if t % 500 == 499:
            print(json.dumps(self.rows, separators=(",", ":")))
            self.rows = []
        out = {}
        phase = t // SWING
        if phase >= 1:
            target = LIMIT if phase % 2 else -LIMIT
            pos = state.position.get(TARGET, 0)
            d = depths.get(TARGET)
            if d and target > pos and d.sell_orders:
                p = min(d.sell_orders)
                out[TARGET] = [Order(TARGET, p, min(target - pos, -d.sell_orders[p]))]
            elif d and target < pos and d.buy_orders:
                p = max(d.buy_orders)
                out[TARGET] = [Order(TARGET, p, -min(pos - target, d.buy_orders[p]))]
        return out, 0, ""
