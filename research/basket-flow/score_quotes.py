"""Score the frozen issue-5 basket quote gate on the 28 primary official replays."""
import argparse
import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path
import sys

ARMS = ("translate", "retreat", "confirmed")
DAYS = range(30, 37)


def read_replays(path):
    runs = {}
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"arm", "day", "pnl", "basket_pnl", "changed"}
        missing = required.difference(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Missing CSV fields: {sorted(missing)}")
        for row in reader:
            arm, day = row["arm"], int(row["day"])
            key = (arm, day)
            if key in runs or arm not in ("control", *ARMS) or day not in DAYS:
                raise ValueError(f"Unexpected or duplicate primary replay: {key}")
            portfolio, basket = Decimal(row["pnl"]), Decimal(row["basket_pnl"])
            changed_text = (row["changed"] or "").strip()
            changed = int(changed_text) if changed_text else None
            if not portfolio.is_finite() or not basket.is_finite():
                raise ValueError(f"Nonfinite P&L for {key}")
            if changed is not None and not 0 <= changed <= 10000:
                raise ValueError(f"Invalid changed tick count for {key}")
            runs[key] = portfolio, basket, changed
    missing = {(arm, day) for arm in ("control", *ARMS) for day in DAYS} - runs.keys()
    if missing:
        raise ValueError(f"Missing primary replays: {sorted(missing)}")
    return runs


def score(runs):
    daily, summary = [], []
    for arm in ARMS:
        arm_days = []
        for day in DAYS:
            pnl, basket, changed = runs[arm, day]
            control_pnl, control_basket, _ = runs["control", day]
            gain = basket - control_basket
            eligible = changed is not None and changed >= 20
            arm_days.append(dict(arm=arm, day=day, changed=changed, eligible=eligible,
                                 portfolio_gain=pnl-control_pnl, basket_gain=gain,
                                 basket_win=int(eligible and gain > 0)))
        daily.extend(arm_days)
        row = dict(arm=arm)
        passed = True
        for block, days, wins_needed in (("screen", arm_days[:4], 3), ("late", arm_days[4:], 2)):
            portfolio = sum(d["portfolio_gain"] for d in days)
            basket = sum(d["basket_gain"] for d in days)
            wins = sum(d["basket_win"] for d in days)
            row.update({f"{block}_portfolio_gain": portfolio, f"{block}_basket_gain": basket,
                        f"{block}_eligible_days": sum(d["eligible"] for d in days),
                        f"{block}_basket_wins": wins})
            passed = passed and portfolio > 0 and basket > 0 and wins >= wins_needed
        gains = [d["basket_gain"] for d in arm_days]
        row["basket_gain_ex_best_day"] = sum(gains) - max(gains)
        row["passes"] = passed and row["basket_gain_ex_best_day"] > 0
        summary.append(row)
    first = next((row["arm"] for row in summary if row["passes"]), None)
    for row in summary:
        row["shortlisted"] = row["arm"] == first
    return daily, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replays", type=Path, help="CSV containing exactly one primary replay per arm and day.")
    parser.add_argument("--daily", action="store_true", help="Print daily gains and eligibility in place of the summary.")
    args = parser.parse_args()
    try:
        daily, summary = score(read_replays(args.replays))
    except (ValueError, InvalidOperation) as exc:
        parser.error(str(exc))
    rows = daily if args.daily else summary
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    main()
