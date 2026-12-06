"""Standalone Harvest III trader. Change the single MODE literal to select a frozen arm."""

import json

from datamodel import Order

MODE = "control"  # control, translate, retreat, confirmed
BASKET = "VEGGIE_BASKET"
LIMITS = {"CARROT": 80, "POTATO": 100, "BROCCOLI": 40, BASKET: 30}
FUTURE_LIMIT = {"CARROT": 30, "POTATO": 40, "BROCCOLI": 15}
QUOTE_SIZE = {"CARROT": 10, "POTATO": 12, "BROCCOLI": 5, BASKET: 4}
STEP = 100
WINDOW = 5


def sign(value):
    return (value > 0) - (value < 0)


def new_flow_state(day):
    names = (
        "rows lag0 lag1 lag2_5 stale future offgrid repeat own anonymous missing ties signed "
        "windows nonzero confirmed applied changed bid_changes ask_changes clamps max_input"
    ).split()
    return {"day": day, "last": -1, "mids2": {}, "nets": {}, "stats": dict.fromkeys(names, 0)}


def observe_flow(state, memory, day):
    now = state.timestamp
    flow = memory.get("basket_flow")
    if flow is None or flow["day"] != day or now <= flow["last"]:
        flow = memory["basket_flow"] = new_flow_state(day)
    flow["last"] = now
    stats = flow["stats"]
    stats["max_input"] = max(stats["max_input"], len(state.traderData or ""))
    # Source T-500 can arrive now and requires the T-600 book for signing.
    start = now - STEP * WINDOW
    for key, cutoff in (("mids2", start - STEP), ("nets", start)):
        record = flow[key]
        for timestamp in list(record):
            if int(timestamp) < cutoff:
                del record[timestamp]
    mids2, nets = flow["mids2"], flow["nets"]
    depth = state.order_depths.get(BASKET)
    midpoint2 = None
    if depth and depth.buy_orders and depth.sell_orders:
        bid, ask = max(depth.buy_orders), min(depth.sell_orders)
        if bid <= ask:
            midpoint2 = bid + ask
    mids2[str(now)] = midpoint2

    batches = {}
    for trade in state.market_trades.get(BASKET, []):
        source = trade.timestamp
        stats["rows"] += 1
        if source < 0 or source % STEP:
            stats["offgrid"] += 1
        elif source > now:
            stats["future"] += 1
        elif source < start:
            stats["stale"] += 1
        else:
            lag = now - source
            stats["lag0" if lag == 0 else "lag1" if lag == STEP else "lag2_5"] += 1
            batches.setdefault(source, []).append(trade)
    for source, batch in batches.items():
        key = str(source)
        if key in nets:
            stats["repeat"] += len(batch)
            continue
        reference2 = mids2.get(str(source - STEP))
        net = 0
        # The first received batch owns the whole source stamp, including repeated
        # identical rows inside it. Later deliveries of that stamp are ignored.
        for trade in batch:
            if trade.buyer == "SUBMISSION" or trade.seller == "SUBMISSION":
                stats["own"] += 1
                continue
            if not trade.buyer and not trade.seller:
                stats["anonymous"] += 1
            if reference2 is None:
                stats["missing"] += 1
                continue
            direction = sign(2 * trade.price - reference2)
            stats["signed" if direction else "ties"] += 1
            net += direction * trade.quantity
        nets[key] = net

    prior = [str(timestamp) for timestamp in range(start, now, STEP)]
    if not all(mids2.get(key) is not None for key in prior):
        return 0, False, stats
    stats["windows"] += 1
    # Current-source batches may already be stored but can only enter a later decision.
    values = [nets.get(key, 0) for key in prior]
    direction = sign(sum(values))
    confirmed = direction != 0 and sum(value != 0 for value in values) >= 2 and all(
        direction * value >= 0 for value in values
    )
    stats["nonzero"] += int(direction != 0)
    stats["confirmed"] += int(confirmed)
    return direction, confirmed, stats


def basket_prices(bid, ask, best_bid, best_ask, direction, confirmed):
    if not direction or MODE == "control" or (MODE == "confirmed" and not confirmed):
        return bid, ask, False, False
    if MODE == "retreat":
        raw_bid, raw_ask = bid + min(0, direction), ask + max(0, direction)
    else:
        raw_bid, raw_ask = bid + direction, ask + direction
    new_bid, new_ask = min(raw_bid, best_ask - 1), max(raw_ask, best_bid + 1)
    return new_bid, new_ask, True, (new_bid != raw_bid or new_ask != raw_ask)


class Trader:
    def run(self, state):
        memory = json.loads(state.traderData) if state.traderData else {"fair": {}, "counterparties": {}}
        day = int(state.observations.plainValueObservations.get("day", 0))
        direction, confirmed, stats = observe_flow(state, memory, day)
        for trades in state.own_trades.values():
            for trade in trades:
                bought = trade.buyer == "SUBMISSION"
                counterparty = trade.seller if bought else trade.buyer
                counts = memory["counterparties"].setdefault(counterparty, {"bought": 0, "sold": 0})
                counts["bought" if bought else "sold"] += trade.quantity

        result = {}
        for product, depth in state.order_depths.items():
            listing = state.listings[product]
            kind = getattr(listing, "kind", None)
            if kind in ("call", "put") or not depth.buy_orders or not depth.sell_orders:
                continue
            best_bid, best_ask = max(depth.buy_orders), min(depth.sell_orders)
            mid = (best_bid + best_ask) / 2
            previous = memory["fair"].get(product)
            fair = mid if previous is None else previous + (mid - previous) / 20
            memory["fair"][product] = fair
            if product in ("CARROT", "POTATO", "BROCCOLI"):
                fair = (fair + mid) / 2
            limit = FUTURE_LIMIT[listing.underlying] if kind == "future" else LIMITS[listing.symbol]
            position = state.position.get(product, 0)
            fair -= 2.0 * position / limit
            size = QUOTE_SIZE.get(getattr(listing, "underlying", None) or product, 5)
            orders = []
            if best_ask - best_bid > 2:
                bid = min(best_bid + 1, int(fair - 0.5))
                ask = max(best_ask - 1, int(fair + 0.5) + 1)
                if product == BASKET:
                    original_bid, original_ask = bid, ask
                    bid, ask, applied, clamped = basket_prices(bid, ask, best_bid, best_ask, direction, confirmed)
                    bid_changed = bid != original_bid and position < limit
                    ask_changed = ask != original_ask and position > -limit
                    stats["applied"] += int(applied)
                    stats["clamps"] += int(clamped)
                    stats["changed"] += int(bid_changed or ask_changed)
                    stats["bid_changes"] += int(bid_changed)
                    stats["ask_changes"] += int(ask_changed)
                if position < limit and bid < best_ask:
                    orders.append(Order(product, bid, min(size, limit - position)))
                if position > -limit and ask > best_bid:
                    orders.append(Order(product, ask, -min(size, limit + position)))
            result[product] = orders

        encoded = json.dumps(memory)
        if state.timestamp == 999900:
            counters = " ".join(f"{name}={value}" for name, value in stats.items() if name != "max_input")
            print(f"basket mode={MODE} day={day} {counters} max_chars={max(len(encoded), stats['max_input'])}")
        return result, 0, encoded
