from operator import attrgetter

BUY = attrgetter("buy_orders")
SELL = attrgetter("sell_orders")


class Trader:
    def __init__(self):
        self.syms = None

    def run(self, state):
        od = state.order_depths
        if self.syms is None:
            self.syms = tuple(od)
            self.zeros = (0,) * len(self.syms)
        ds = list(map(od.__getitem__, self.syms))
        bbs = list(map(max, map(BUY, ds)))
        bas = list(map(min, map(SELL, ds)))
        ps = list(map(state.position.get, self.syms, self.zeros))
        return {}, 0, ""
