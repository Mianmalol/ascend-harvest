// Section 29: reading Day 39 inside the signed-in exchange page, before the day's files were in the workspace.
//
// A shorter relative of day38_page.js: it loads the day's own fills and the books into page memory (nothing is saved to
// disk; the page's sign-in token is read by the page and never printed or returned) and builds the tables in
// results/day39-by-counterparty.csv, day39-by-family.csv, day39-jumps.csv and day39-leads.csv. It does not port the
// trader's listening state, so it cannot split the position's result into "side set" and "held after"; that split comes
// from the local replay once the files are in the workspace. A description of one live day: not a test, fits nothing.
//
// Conventions as in day38_page.js: tick = timestamp / 100; q is our signed quantity; a fill is a take when we bought at
// or above the best ask shown that tick or sold at or below the best bid, otherwise it was on a resting order of ours.

window.__api = async (path, opt) => {
  const t = localStorage.getItem('xchg:ascend:token');
  return fetch('/algo/api/' + path, Object.assign({headers: {Authorization: 'Bearer ' + t}}, opt || {}));
};

window.read39 = async function (day) {
  const N = 10000;
  const own = await (await window.__api('days/' + day + '/own.csv')).text();
  const t = await (await window.__api('days/' + day + '/prices.csv')).text();
  const PX = {}; let pos = t.indexOf('\n') + 1;
  const mk = () => ({bid: new Float64Array(N).fill(NaN), ask: new Float64Array(N).fill(NaN), mid: new Float64Array(N).fill(NaN)});
  while (pos < t.length) {
    let e = t.indexOf('\n', pos); if (e < 0) e = t.length;
    const line = t.slice(pos, e); pos = e + 1; if (!line) continue;
    const c = line.split(';'); const p = PX[c[2]] || (PX[c[2]] = mk()); const i = (+c[1]) / 100;
    if (c[3] !== '') p.bid[i] = +c[3]; if (c[9] !== '') p.ask[i] = +c[9]; if (c[15] !== '') p.mid[i] = +c[15];
  }
  const M = {};                                       // midpoints, carried forward over gaps
  for (const s of Object.keys(PX)) {
    const m = new Float64Array(N); let last = NaN;
    for (let i = 0; i < N; i++) { if (!isNaN(PX[s].mid[i])) last = PX[s].mid[i]; m[i] = last; }
    for (let i = N - 2; i >= 0; i--) if (isNaN(m[i])) m[i] = m[i + 1];
    M[s] = m;
  }
  const F = [];
  for (const line of own.split('\n').slice(1)) {
    if (!line) continue;
    const c = line.split(';'); const buy = c[1] === 'SUBMISSION';
    const f = {i: (+c[0]) / 100, sym: c[3], px: +c[5], q: (buy ? 1 : -1) * (+c[6]), cp: buy ? c[2] : c[1]};
    const p = PX[f.sym], b = p.bid[f.i], a = p.ask[f.i];
    f.cls = (isNaN(b) || isNaN(a)) ? 'nobook' : (f.q > 0 ? (f.px >= a ? 'take' : 'rest') : (f.px <= b ? 'take' : 'rest'));
    f.inside = b < f.px && f.px < a; F.push(f);
  }
  window.PX39 = PX; window.M39 = M; window.F39 = F;
  const isBot = cp => /^B\d+$/.test(cp), r0 = x => Math.round(x), last = s => M[s][N - 1];
  const famOf = s => s === 'VEGGIE_BASKET' ? 'basket' : /_F\d+$/.test(s) ? s.split('_')[0] + '_fut' : s + '_spot';

  // by counterparty (our side): lots, result at the last midpoint, edge at the fill, per lot 500 ticks later
  const by = {};
  for (const f of F) {
    const a = by[f.cp] = by[f.cp] || {fills: 0, lots: 0, rest: 0, take: 0, close: 0, e0: 0, m500: 0, n500: 0};
    const L = Math.abs(f.q); a.fills++; a.lots += L; if (f.cls === 'take') a.take += L; else a.rest += L;
    a.close += f.q * (last(f.sym) - f.px); a.e0 += f.q * (M[f.sym][f.i] - f.px);
    if (f.i + 500 < N) { a.m500 += f.q * (M[f.sym][f.i + 500] - f.px); a.n500 += L; }
  }
  let byName = 'name,fills,lots,lots_on_our_quote,lots_we_took,pnl_at_close,edge_at_fill,per_lot_500\n';
  for (const [cp, a] of Object.entries(by).sort((x, y) => y[1].lots - x[1].lots))
    byName += [cp, a.fills, a.lots, a.rest, a.take, r0(a.close), r0(a.e0), (a.m500 / a.n500).toFixed(2)].join(',') + '\n';

  // by family: takes, bots' and players' lots on our resting quotes, and the position's result as the remainder
  const G = {};
  for (const f of F) {
    const a = G[famOf(f.sym)] = G[famOf(f.sym)] || {tot: 0, tl: 0, te: 0, bl: 0, be: 0, b5: 0, pl: 0, pe: 0, p5: 0};
    const L = Math.abs(f.q), e = f.q * (M[f.sym][f.i] - f.px), h5 = f.q * (M[f.sym][Math.min(N - 1, f.i + 500)] - f.px);
    a.tot += f.q * (last(f.sym) - f.px);
    if (f.cls === 'take') { a.tl += L; a.te += e; } else if (isBot(f.cp)) { a.bl += L; a.be += e; a.b5 += h5; } else { a.pl += L; a.pe += e; a.p5 += h5; }
  }
  let byFamily = 'family,pnl_at_last_mid,take_lots,take_edge_at_fill,bot_lots_on_our_quote,bot_edge_at_fill,bot_at_500,' +
    'player_lots_on_our_quote,player_edge_at_fill,player_at_500,position_pnl\n';
  for (const [k, a] of Object.entries(G))
    byFamily += [k, r0(a.tot), a.tl, r0(a.te), a.bl, r0(a.be), r0(a.b5), a.pl, r0(a.pe), r0(a.p5), r0(a.tot - a.te - a.be - a.pe)].join(',') + '\n';

  // BROCCOLI's one-tick jumps, B33's fills on our quotes in the three ticks before, and our takes on the tick before
  const sp = M['BROCCOLI'], jumps = [], fam = s => s.startsWith('BROCCOLI') || s === 'VEGGIE_BASKET';
  for (let j = 1; j < N; j++) {
    const d = sp[j] - sp[j - 1]; if (Math.abs(d) < 8) continue;
    const pre = F.filter(f => f.cp === 'B33' && f.i >= j - 3 && f.i < j).map(f => (j - f.i) + ':' + f.sym + ':' + f.q);
    let lots = 0, g1 = 0;
    for (const f of F) if (f.i === j - 1 && fam(f.sym) && f.cls === 'take') { lots += Math.abs(f.q); g1 += f.q * (M[f.sym][j] - f.px); }
    jumps.push([j, d, pre.join(' '), lots, r0(g1)]);
  }

  // each name's lead after a fill on our quote: the move its way from the bots' midpoint at the fill
  const keep = ['B45', 'B16', 'B04', 'B29', 'B47', 'Thomas', 'Attis', 'Susie', 'Frank'], T = {};
  for (const f of F) {
    if (f.cls === 'take' || !f.inside || !keep.includes(f.cp)) continue;
    const p = PX[f.sym], s = f.q > 0 ? -1 : 1, key = f.cp + ',' + famOf(f.sym);
    const a = T[key] = T[key] || {n: 0, l100: 0, c100: 0, l500: 0, c500: 0, r: 0}; a.n++;
    const m0 = (p.bid[f.i] + p.ask[f.i]) / 2;
    if (f.i + 100 < N) { a.l100 += s * (M[f.sym][f.i + 100] - m0); a.c100++; }
    if (f.i + 500 < N) { const d = s * (M[f.sym][f.i + 500] - m0); a.l500 += d; a.c500++; if (d > 0) a.r++; }
  }
  let leads = 'name,family,fills_on_our_quote,lead_100,lead_500,right_at_500_pct\n';
  for (const [k, a] of Object.entries(T).filter(x => x[1].n >= 10).sort())
    leads += [k, a.n, (a.l100 / a.c100).toFixed(2), (a.l500 / a.c500).toFixed(2), Math.round(100 * a.r / a.c500)].join(',') + '\n';
  return {fills: F.length, byName, byFamily, jumps, leads};
};

// usage: await read39(39). The official figures (results/day39-official-by-product.csv, day39-leaderboard.csv) are the
// exchange's own, from the account record: days[last].mine.byProduct, latestDay.results, leaderboard and without[0].board.
