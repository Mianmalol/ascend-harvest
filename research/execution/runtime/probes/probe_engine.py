from datamodel import Order


class Trader:
    def __init__(self):
        self.n = 0
        self.prev = None
        self.first_ok = 0
        self.first_bad = 0
        self.same_od = 0
        self.same_buys = 0
        self.same_listings = 0
        self.same_pos = 0
        self.mut = 0

    def run(self, state):
        self.n += 1
        od = state.order_depths
        for d in od.values():
            b = d.buy_orders
            s = d.sell_orders
            if b and s:
                if next(iter(b)) == max(b) and next(iter(s)) == min(s):
                    self.first_ok += 1
                else:
                    self.first_bad += 1
        d = od["CARROT"]
        if self.prev is not None:
            p_od, p_buys, p_listings, p_pos, p_order, p_list, p_res, want = self.prev
            self.same_od += od is p_od
            self.same_buys += d.buy_orders is p_buys
            self.same_listings += state.listings is p_listings
            self.same_pos += state.position is p_pos
            if (p_order.symbol, p_order.price, p_order.quantity) != want or len(p_list) != 1 or list(p_res) != ["CARROT"]:
                self.mut += 1
                if self.mut < 4:
                    print("MUTATED", self.n, (p_order.symbol, p_order.price, p_order.quantity), want, len(p_list), list(p_res))
        if self.n in (2, 3, 5000, 10000):
            print("n", self.n, "first_ok", self.first_ok, "first_bad", self.first_bad, "same_od", self.same_od,
                  "same_buys", self.same_buys, "same_listings", self.same_listings, "same_pos", self.same_pos,
                  "mut", self.mut, "syms", len(od), "obs", sorted(state.observations.plainValueObservations)[:3],
                  "listing_type", type(state.listings).__name__, "pos_type", type(state.position).__name__)
        bb = max(d.buy_orders)
        o = Order("CARROT", bb + 1, 5)
        lst = [o]
        res = {"CARROT": lst}
        self.prev = (od, d.buy_orders, state.listings, state.position, o, lst, res, ("CARROT", bb + 1, 5))
        return res, 0, ""
