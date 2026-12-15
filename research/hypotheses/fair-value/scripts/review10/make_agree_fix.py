"""Review 10, item 1: write a copy of harvest_listen_v1_agree.py in which a jump-led BROCCOLI futures group still goes
home after the jump while the spot side is set against B47's side (AGREE = 1 only).

usage: python3 -I make_agree_fix.py OUT.py
In the author's file, after a jump puts a group whose side reads 0 (here: because of the AGREE conflict) into `led`
with home = the position before the jump, the next read of `_sides` sees B47's own side set, discards the group from
`led` (the "bots' own confidence is in charge" branch), and `_agree` then returns 0: the jump's lots are kept instead of
being handed back, which the entry never does for a group with a side of its own. The copy keeps the group in `led`
(so it goes home, as a group with no side does in the entry) while the conflict holds.
"""
import os
import sys

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "..", "strategies", "forward-test",
                   "harvest_listen_v1_agree.py")
old = "            elif w:                                      # the bots' own confidence is in charge\n                led.discard(g)\n"
new = ("            elif w and not (g in led and AGREE == 1 and g >= 4 and self._agree(g, w, conf, ps) == 0):\n"
       "                led.discard(g)\n"
       "            elif w:                                      # review 10: conflict, jump-led: go home as with no side\n"
       "                w = 2\n"
       "                if side[g] == 2 and all(lo[k] <= ps[k] <= hi[k] for k in self.members[g]):\n"
       "                    led.discard(g)\n"
       "                    w = 0\n")
text = open(os.path.normpath(SRC)).read()
assert text.count(old) == 1
open(sys.argv[1], "w").write(text.replace(old, new))
