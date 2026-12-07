"""Shared pieces: the two-level fair, signed prints, and the trader's flow features rebuilt from the files."""
import numpy as np
import pandas as pd

from load import book, trades

A_SLOW, A_FAST, A_VAR = 0.03, 0.1, 0.002     # as in strategies/forward-test/harvest_flow_v1.py


def fair_book(day, prod):
    """Mean of the two bot levels' midpoints (level 1 alone where level 2 is missing), and the book."""
    b = book(day, prod)
    m1 = (b.bid_price_1 + b.ask_price_1) / 2
    m2 = (b.bid_price_2 + b.ask_price_2) / 2
    return ((m1 + m2) / 2).where(m2.notna(), m1).ffill().bfill(), b


def prints(day, prod):
    """Each print with the book its taker saw: touch = at or through a bot quote, side = +1 buy, -1 sell."""
    f, b = fair_book(day, prod)
    tr = trades(day)
    t = tr[tr.symbol == prod].copy()
    t["tick"] = t.timestamp // 100
    bb = b.bid_price_1.reindex(t.tick).values
    ba = b.ask_price_1.reindex(t.tick).values
    fv = f.reindex(t.tick).values
    t["touch"] = (t.price.values >= ba) | (t.price.values <= bb)
    t["side"] = np.where(t.price.values >= ba, 1, np.where(t.price.values <= bb, -1, np.sign(t.price.values - fv)))
    t["half_spread"] = (ba - bb) / 2
    return t, f, b


def per_tick(t, col="quantity", only_touch=False):
    g = t[t.touch] if only_touch else t
    return (g.side * g[col]).groupby(g.tick).sum().reindex(range(10000)).fillna(0.0)


def frame(day, prod):
    """Features known at each tick, as the trader computes them, and the fair's change over the next h ticks."""
    t, f, b = prints(day, prod)
    k = per_tick(t).shift(1).fillna(0.0)               # the trader sees a tick's prints one tick later
    var = (k ** 2).ewm(alpha=A_VAR, adjust=False).mean().shift(1)
    var.iloc[:1] = np.nan
    sd = np.sqrt(var.bfill().clip(lower=1.0))
    X = pd.DataFrame(index=range(10000))
    X["df1"] = f.diff(1).fillna(0.0)
    X["df2"] = f.diff(1).shift(1).fillna(0.0)
    X["imb1"] = ((b.bid_volume_1 - b.ask_volume_1) / (b.bid_volume_1 + b.ask_volume_1)).fillna(0.0)
    X["imb2"] = ((b.bid_volume_2 - b.ask_volume_2) / (b.bid_volume_2 + b.ask_volume_2)).fillna(0.0)
    X["slow"] = (k.ewm(alpha=A_SLOW, adjust=False).mean() / (sd * np.sqrt(A_SLOW / (2 - A_SLOW)))).clip(-3, 3)
    X["fast"] = k.ewm(alpha=A_FAST, adjust=False).mean() / (sd * np.sqrt(A_FAST / (2 - A_FAST)))
    X["flow_sd"] = sd
    Y = pd.DataFrame({h: f.shift(-h) - f for h in (20, 50, 100)})
    return X, Y


SAMPLES = {"bot days 22-29 (fit)": tuple(range(22, 30)), "bot days 30-36": tuple(range(30, 37)),
           "Round 1 player days": (1, 2, 3), "Round 2 player days": (19, 20, 21)}
