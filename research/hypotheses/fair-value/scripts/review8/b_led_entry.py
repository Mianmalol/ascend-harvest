"""Review 8, part B(c): what do the author's "stretches a player led" figures hold when no player is followed?

usage: python3 -I b_led_entry.py
Runs the author's Probe (scripts/cont_test.py) on the entry itself and on the variant with JUMP_BOT=None on Day 38.
The probe reads the trader's `led` set, which the jump rule also fills (BROCCOLI, its futures and the basket), and
values the whole position of a led group, not the part the player's tally added.
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..")
sys.path.insert(0, SCRIPTS)
import cont_test  # noqa: E402  (the author's driver, for its Probe)

import json  # noqa: E402

fam = {n: i for i, n in enumerate(cont_test.FAMILY)}
seeds = {(k.split("|")[0], fam[k.split("|")[1]]): tuple(v) for k, v in json.load(open(os.path.join(SCRIPTS, "..", "results", "cont-seeds.json"))).items()}
over = (("SEEDS", repr(seeds)),)
for label, path, o in (("entry", cont_test.ENTRY, ()), ("T2", cont_test.CONT, over), ("T2, weight 0", cont_test.CONT, over + (("NEW_W", "0.0"),)),
                       ("T2, no jump rule", cont_test.CONT, over + (("JUMP_BOT", "None"),)), ("entry, no jump rule", cont_test.ENTRY, (("JUMP_BOT", "None"),))):
    r = cont_test.replay_named.run(path, 38, o, None, False, cont_test.Probe())
    led = r["led"]
    print(f"{label:20s} total {r['total']:10.1f}  led stretches: ticks {sum(g['ticks'] for g in led):6d} lots {sum(g['lots_taken'] for g in led):6d} "
          f"moves {sum(g['moves'] for g in led):+10.1f} spread {sum(g['spread'] for g in led):10.1f}")
    for g in led:
        print(f"      {g['group']:17s} ticks {g['ticks']:5d} lots {g['lots_taken']:6d} moves {g['moves']:+9.1f} spread {g['spread']:9.1f}")
    print("      followed:", r["followed"])
