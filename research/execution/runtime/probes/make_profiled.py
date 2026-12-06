import json, sys
PAIRS = [
('import json\n', 'import json\nimport itertools as _it\nimport operator as _op\nfrom time import perf_counter_ns as _pc\nPROF = {}\n'),
('''    def run(self, state):
        listings = state.listings''', '''    def run(self, state):
        _t0 = _pc()
        listings = state.listings'''),
('''        od = state.order_depths
        pget = state.position.get
        try:''', '''        _t1 = _pc()
        od = state.order_depths
        pget = state.position.get
        try:'''),
('''            ps = list(map(pget, self.all, self.zeros))
            result = self._fast(bbs, bas, ps)''', '''            ps = list(map(pget, self.all, self.zeros))
            _t2 = _pc()
            result = self._fast(bbs, bas, ps)
            _t3 = _pc()
            P = PROF
            P["head"] = P.get("head", 0) + _t1 - _t0
            P["reads"] = P.get("reads", 0) + _t2 - _t1
            P["fast"] = P.get("fast", 0) + _t3 - _t2
            P["n"] = P.get("n", 0) + 1'''),
('''        return result, 0, self.memo

    def _fast''', '''        PROF["total"] = PROF.get("total", 0) + _pc() - _t0
        if self.n == 0 and PROF.get("n", 0) >= 9900 and not PROF.get("printed"):
            PROF["printed"] = 1
            n = PROF["n"]
            print("PROF", {k: round(v / n / 1000, 2) for k, v in PROF.items() if k not in ("n", "printed")},
                  "py311", hasattr(_op, "call"), "py312", hasattr(_it, "batched"), "cache", len(self.cache))
        return result, 0, self.memo

    def _fast'''),
('''    def _fast(self, bbs, bas, ps):
        O = Order''', '''    def _fast(self, bbs, bas, ps):
        _s0 = _pc()
        O = Order'''),
('''        self.ema = new

        for n, nskew''', '''        self.ema = new
        _a = _pc()
        for n, nskew'''),
('''        if self.opts:
            off = ns + self.nfar''', '''        _b = _pc()
        if self.opts:
            off = ns + self.nfar'''),
('''            result.update(zip(self.opts, lists))
        return result''', '''            result.update(zip(self.opts, lists))
        _c = _pc()
        P = PROF
        P["singles"] = P.get("singles", 0) + _a - _s0
        P["groups"] = P.get("groups", 0) + _b - _a
        P["options"] = P.get("options", 0) + _c - _b
        return result'''),
]
src, name = sys.argv[1], sys.argv[2]
c = open(src).read()
for o, n in PAIRS:
    assert c.count(o) == 1, o[:60]
    c = c.replace(o, n)
open(name + '.py', 'w').write(c)
js = "(() => { let c = SP.codes[" + json.dumps(src.replace('.py','')) + "]; const P = " + json.dumps(PAIRS) + "; for (const [o, n] of P) { if (c.split(o).length !== 2) throw new Error('anchor ' + o.slice(0, 60)); c = c.replace(o, () => n); } SP.codes[" + json.dumps(name) + "] = c; return c.length; })()"
open('mkprof_' + name + '.js', 'w').write(js)
print(len(c))
