// Section 21: reading Day 38 (the first live day of listen v1 with the jump rule) inside the exchange page.
//
// How it is run: paste into the console of the signed-in exchange tab (https://ascend-exchange.fly.dev/algo/), or run
// it through a page-scripting tool, block by block. The page's own sign-in token is read from localStorage by the
// page and used only for requests to the exchange; it is never printed, returned or stored anywhere else. Nothing is
// saved to disk: the four day files are fetched, parsed and kept in page memory. The tables in results/day38-*.csv
// were copied from the strings this file builds (window.CSV38) and from the objects it returns.
//
// This is a description of one live day, written after the fact. It is not a test and it fits nothing.
//
// Conventions. A tick is timestamp / 100. q is our signed quantity (+ we bought). A fill is a "take" when we bought at
// or above the best ask shown that tick, or sold at or below the best bid; every other fill was on a resting order of
// ours. "On our quote" below also requires the price to be strictly inside the bots' quote, which is the trader's own
// test (pb < price < pa). Marks are the last midpoint of the day, which reproduces the official result to within 200
// (45,132 against 45,324).

// ---- 1. load the day
window.__api = async (path, opt) => {
  const t = localStorage.getItem('xchg:ascend:token');
  return fetch('/algo/api/' + path, Object.assign({headers: {Authorization: 'Bearer ' + t}}, opt || {}));
};
window.load38 = async function (day) {
  const N = 10000;
  window.ME38 = await (await window.__api('me')).json();
  const own = await (await window.__api('days/' + day + '/own.csv')).text();
  const t = await (await window.__api('days/' + day + '/prices.csv')).text();
  const PX = {};
  let pos = t.indexOf('\n') + 1;
  const mk = () => ({bid: new Float64Array(N).fill(NaN), ask: new Float64Array(N).fill(NaN), mid: new Float64Array(N).fill(NaN),
    bv: new Float64Array(N), av: new Float64Array(N), b2: new Float64Array(N).fill(NaN), a2: new Float64Array(N).fill(NaN),
    bv2: new Float64Array(N), av2: new Float64Array(N)});
  while (pos < t.length) {
    let e = t.indexOf('\n', pos); if (e < 0) e = t.length;
    const line = t.slice(pos, e); pos = e + 1; if (!line) continue;
    const c = line.split(';'); const p = PX[c[2]] || (PX[c[2]] = mk()); const i = (+c[1]) / 100;
    if (c[3] !== '') { p.bid[i] = +c[3]; p.bv[i] = +c[4]; }
    if (c[5] !== '') { p.b2[i] = +c[5]; p.bv2[i] = +c[6]; }
    if (c[9] !== '') { p.ask[i] = +c[9]; p.av[i] = +c[10]; }
    if (c[11] !== '') { p.a2[i] = +c[11]; p.av2[i] = +c[12]; }
    if (c[15] !== '') p.mid[i] = +c[15];
  }
  const M = {};                                       // midpoints, carried forward over gaps
  for (const s of Object.keys(PX)) {
    const m = new Float64Array(N); let last = NaN;
    for (let i = 0; i < N; i++) { if (!isNaN(PX[s].mid[i])) last = PX[s].mid[i]; m[i] = last; }
    for (let i = N - 2; i >= 0; i--) if (isNaN(m[i])) m[i] = m[i + 1];
    M[s] = m;
  }
  const F = [];                                       // our fills: tick, symbol, price, signed lots, the other side
  for (const line of own.split('\n').slice(1)) {
    if (!line) continue;
    const c = line.split(';'); const buy = c[1] === 'SUBMISSION';
    const f = {i: (+c[0]) / 100, sym: c[3], px: +c[5], q: (buy ? 1 : -1) * (+c[6]), cp: buy ? c[2] : c[1]};
    const p = PX[f.sym], b = p.bid[f.i], a = p.ask[f.i];
    f.cls = (isNaN(b) || isNaN(a)) ? 'nobook' : (f.q > 0 ? (f.px >= a ? 'take' : 'rest') : (f.px <= b ? 'take' : 'rest'));
    f.inside = b < f.px && f.px < a;
    F.push(f);
  }
  const POS = {}; for (const s of Object.keys(PX)) POS[s] = new Int32Array(N);     // position after each tick's fills
  const cur = {}; let k = 0;
  for (let i = 0; i < N; i++) {
    while (k < F.length && F[k].i === i) { cur[F[k].sym] = (cur[F[k].sym] || 0) + F[k].q; k++; }
    for (const s in cur) POS[s][i] = cur[s];
  }
  window.PX38 = PX; window.M38 = M; window.F38 = F; window.POS38 = POS;
  return {symbols: Object.keys(PX).length, fills: F.length};
};

// ---- 2. the trader's listening state, replayed on the day's own fills and books
// A port of harvest_listen_v1_jump.py (revision 9150e94): the tallies, the confidence per group, the sides and their
// bands, the player cards and the jump trigger. It sends no orders: the real fills and positions are fed in, so it
// reproduces what the trader knew at each tick. Check: while a side has stood for 30 ticks the real position is within
// 5 lots of the limit on that side on more than 99.9% of ticks in every group.
window.replay38 = function () {
  const PX = window.PX38, F = window.F38, POS = window.POS38, N = 10000;
  const SPOT = {CARROT: 80, POTATO: 100, BROCCOLI: 40}, FUT = {CARROT: 30, POTATO: 40, BROCCOLI: 15}; const crops = Object.keys(SPOT);
  const VO = {B45: [1.0, 200], B16: [1.0, 100], B04: [1 / 3, 50], B29: [1 / 3, 20]}, FV = {B47: [1.0, 1000]};
  const THR = 0.5, RESERVE = 2, SLACK = 2, NEW_W = 0.4, H = [100, 100, 500], EP_MIN = 10, EP_TODAY = 5, Z_ON = 3.0, Z_OFF = 2.0,
    X_ON = 1.0, X_OFF = 0.5, EVERY = 4, JUMP_MIN = 8, DAY = 38;
  const SEEDS = {'Thomas|1': [28, 111.8, 1648.6, 60], 'Susie|1': [25, 149.1, 3298.3, 57], 'Attis|1': [26, 203.5, 9664.7, 79]};
  const rows = crops.map((c, j) => [c, SPOT[c], j, j, j]); rows.push(['VEGGIE_BASKET', 30, 3, 3, -1]);
  for (const s of Object.keys(PX)) {
    const m = s.match(/^([A-Z]+)_F(\d+)$/);
    if (m) { const j = crops.indexOf(m[1]); rows.push([s, FUT[m[1]], (+m[2]) > DAY ? 4 + j : 7, -1, j]); }
  }
  const syms = rows.map(r => r[0]), n = rows.length, lim = rows.map(r => r[1]), grp = rows.map(r => r[2]), col = rows.map(r => r[3]),
    crop = rows.map(r => r[4]);
  const ix = {}; syms.forEach((s, k) => ix[s] = k);
  const members = []; for (let g = 0; g < 7; g++) members.push(syms.map((s, k) => k).filter(k => grp[k] === g));
  const lo = lim.map(L => 1 - L), hi = lim.map(L => L - 1), side = [0, 0, 0, 0, 0, 0, 0], led = new Set(), home = new Array(n).fill(0);
  const a = 16, pbase = 19; let X = new Array(26).fill(0); const half = [];
  for (const v of Object.values(VO)) for (let j = 0; j < 4; j++) half.push(v[1]);
  for (const v of Object.values(FV)) for (let j = 0; j < 3; j++) half.push(v[1]);
  half.push(H[0], H[0], H[0], H[1], H[2], H[2], H[2]);
  const keep = []; for (let age = 0; age <= EVERY; age++) keep.push(half.map(hl => Math.pow(0.5, age / hl)));
  let age = 0, live = false; const roles = {};
  Object.keys(VO).forEach((nm, i) => roles[nm] = [1, 4 * i, VO[nm][0]]);
  Object.keys(FV).forEach((nm, i) => roles[nm] = [2, a + 3 * i, FV[nm][0]]);
  roles['B33'] = [4];
  const due = {}; let pb = null, pa = null; const jk = ix['BROCCOLI'], jgroups = [2, 3, 6];
  const aim = (g, w) => {
    side[g] = w;
    for (const k of members[g]) {
      const L = lim[k], aa = w * (L - RESERVE), h = home[k];
      if (!w) { lo[k] = 1 - L; hi[k] = L - 1; }
      else if (w === 2) { lo[k] = Math.max(1 - L, h - SLACK); hi[k] = Math.min(L - 1, h + SLACK); }
      else if (w > 0) { lo[k] = aa - SLACK; hi[k] = L - 1; }
      else { lo[k] = 1 - L; hi[k] = aa + SLACK; }
    }
  };
  const thr = s => s >= THR ? 1 : s <= -THR ? -1 : 0;
  const byTick = {}; for (const f of F) (byTick[f.i] = byTick[f.i] || []).push(f);
  const rec = {side: [], conf: [], ledMask: new Uint8Array(N), events: [], firings: [], heard: {}, flips: [0, 0, 0, 0, 0, 0, 0]};
  for (let g = 0; g < 7; g++) { rec.side.push(new Int8Array(N)); rec.conf.push(new Float32Array(N)); }
  let lastConf = [0, 0, 0, 0, 0, 0, 0];
  for (let t = 0; t < N; t++) {
    const adds = []; let jump = 0;
    const fl = ((t > 0 && byTick[t - 1]) || []).slice().sort((x, y) => (ix[x.sym] ?? 99) - (ix[y.sym] ?? 99));
    for (const f of fl) {                             // own_trades at tick t are the fills of tick t - 1
      const k = ix[f.sym]; if (k === undefined) continue;
      const s = f.q > 0 ? -1 : 1, name = f.cp;       // +1 when the other side bought from us
      let role = roles[name]; if (!role) role = roles[name] = (/^B\d+$/.test(name)) ? [0] : [3, {}, name];
      const kind = role[0]; if (!kind) continue;
      if (pb === null || !(pb[k] < f.px && f.px < pa[k])) continue;      // only a fill on our resting quote counts
      if (kind === 1) { if (col[k] >= 0) { adds.push([role[1] + col[k], s * role[2]]); rec.heard[name] = (rec.heard[name] || 0) + 1; } }
      else if (kind === 2) { if (col[k] < 0) { adds.push([role[1] + crop[k], s * role[2]]); rec.heard[name] = (rec.heard[name] || 0) + 1; } }
      else if (kind === 4) { if (k === jk) jump += s; }
      else {
        const j = col[k]; const ff = j < 0 ? 2 : j === 3 ? 1 : 0, g = j < 0 ? 4 + crop[k] : j === 3 ? 3 : j;
        let card = role[1][ff];
        if (!card) { const sd = SEEDS[name + '|' + ff] || [0, 0, 0, 0]; card = role[1][ff] = [sd[0], sd[1], sd[2], sd[3], 0, -1e9, 0, false, 0, 0]; }
        if (t - card[5] >= H[ff]) { if (card[6]) { card[0]++; card[1] += card[4]; card[2] += card[4] * card[4]; card[4] = 0; } card[6]++; }
        card[5] = t;
        (due[t - 1 + H[ff]] = due[t - 1 + H[ff]] || []).push([card, k, s, (pb[k] + pa[k]) / 2, (pa[k] - pb[k]) / 2, name, ff]);
        card[8]++;
        if (card[7]) { adds.push([pbase + g, s * NEW_W]); card[9]++; }
      }
    }
    const ps = syms.map(s => t > 0 ? POS[s][t - 1] : 0);
    age++;
    if (adds.length || age >= EVERY || live) {
      const kp = keep[age]; X = X.map((v, i) => v * kp[i]); age = 0;
      for (const [i, v] of adds) X[i] += v;
      const c = [0, 0, 0, 0]; for (let j = 0; j < 4; j++) for (let i = j; i < a; i += 4) c[j] += X[i];
      const conf = [c[0], c[1], c[2], c[3] + 0.5 * (c[0] + c[1] + c[2]), X[16], X[17], X[18]]; lastConf = conf;
      if (live || led.size) {
        const P = X.slice(pbase); P[3] += 0.5 * (P[0] + P[1] + P[2]);
        for (let g = 0; g < 7; g++) {
          let s = conf[g]; const e = P[g]; let w = thr(s); const b0 = w;
          if (e) { s += e; w = thr(s); }
          if (w && w !== b0) { if (!led.has(g)) { led.add(g); for (const k of members[g]) home[k] = ps[k]; } }
          else if (w) led.delete(g);
          else if (led.has(g)) { w = 2; if (side[g] === 2 && members[g].every(k => lo[k] <= ps[k] && ps[k] <= hi[k])) { led.delete(g); w = 0; } }
          if (w !== side[g]) { if (w === 1 || w === -1) rec.flips[g]++; aim(g, w); }
        }
      } else {
        for (let g = 0; g < 7; g++) { const w = thr(conf[g]); if (w !== side[g]) { if (w) rec.flips[g]++; aim(g, w); } }
      }
    }
    const two = s => !(isNaN(PX[s].bid[t]) || isNaN(PX[s].ask[t]));
    const bbs = syms.map(s => two(s) ? PX[s].bid[t] : 0), bas = syms.map(s => two(s) ? PX[s].ask[t] : 0);
    if (jump) {
      const k = jk, w = jump > 0 ? 1 : -1;
      if (bas[k] && w * (bbs[k] + bas[k] - pb[k] - pa[k]) < 2 * JUMP_MIN) {
        rec.firings.push([t, w]);
        for (const g of jgroups) if (!side[g] && !led.has(g)) { for (const k2 of members[g]) home[k2] = ps[k2]; led.add(g); aim(g, 2); }
      } else rec.firings.push([t, w, 'late']);
    }
    const done = due[t];
    if (done) {
      delete due[t];
      for (const [card, k, s, mid, hf, name, ff] of done) {
        if (!bas[k] || !mid) continue;
        card[4] += s * ((bbs[k] + bas[k]) / 2 - mid) / hf; card[3]++;
        const total = card[1] + card[4], sq = card[2] + card[4] * card[4];
        const z = sq > 0 ? total / Math.sqrt(sq) : 0, mean = total / card[3];
        if (card[7]) { card[7] = z >= Z_OFF && mean >= X_OFF; if (!card[7]) rec.events.push([t, name, ff, 'off', +z.toFixed(2), +mean.toFixed(2)]); }
        else if (card[0] + 1 >= EP_MIN && card[6] >= EP_TODAY && z >= Z_ON && mean >= X_ON) { card[7] = live = true; rec.events.push([t, name, ff, 'ON', +z.toFixed(2), +mean.toFixed(2)]); }
      }
    }
    pb = bbs; pa = bas;
    for (let g = 0; g < 7; g++) { rec.side[g][t] = side[g]; rec.conf[g][t] = lastConf[g]; if (led.has(g)) rec.ledMask[t] |= (1 << g); }
  }
  rec.cards = {};
  for (const [nm, r] of Object.entries(roles)) if (r[0] === 3) for (const [ff, c] of Object.entries(r[1])) {
    const total = c[1] + c[4], sq = c[2] + c[4] * c[4];
    rec.cards[nm + '|' + ff] = {episodes: c[0], fillsScored: c[3], z: +(sq > 0 ? total / Math.sqrt(sq) : 0).toFixed(2),
      mean: +(total / Math.max(1, c[3])).toFixed(2), epToday: c[6], followed: c[7], fillsToday: c[8], fillsFollowed: c[9]};
  }
  rec.syms = syms; rec.grp = grp; rec.members = members;
  return (window.R38 = rec);
};

// ---- 3. the tables (results/day38-by-counterparty.csv, day38-by-group.csv, day38-leads.csv, day38-scorecard.csv)
window.tables38 = function () {
  const R = window.R38, PX = window.PX38, F = window.F38, M = window.M38, POS = window.POS38, N = 10000;
  const syms = R.syms, grp = R.grp, off = window.ME38.days.find(x => x.day === 38).mine.byProduct;
  const isBot = cp => /^B\d+$/.test(cp), r0 = x => Math.round(x), last = s => M[s][N - 1];
  // by counterparty: lots, result at the close, at the fill, and per lot 100 and 500 ticks later (our side)
  const by = {};
  for (const f of F) {
    const a = by[f.cp] = by[f.cp] || {fills: 0, lots: 0, rest: 0, take: 0, close: 0, e0: 0, m100: 0, n100: 0, m500: 0, n500: 0};
    const L = Math.abs(f.q); a.fills++; a.lots += L; if (f.cls === 'take') a.take += L; else a.rest += L;
    a.close += f.q * (last(f.sym) - f.px); a.e0 += f.q * (M[f.sym][f.i] - f.px);
    if (f.i + 100 < N) { a.m100 += f.q * (M[f.sym][f.i + 100] - f.px); a.n100 += L; }
    if (f.i + 500 < N) { a.m500 += f.q * (M[f.sym][f.i + 500] - f.px); a.n500 += L; }
  }
  let s2 = 'name,kind,fills,lots,lots_on_our_quote,lots_we_took,pnl_at_close,edge_at_fill,per_lot_100,per_lot_500\n';
  for (const [cp, a] of Object.entries(by).sort((x, y) => y[1].lots - x[1].lots))
    s2 += [cp, isBot(cp) ? (a.rest === 0 ? 'book' : 'bot') : 'player', a.fills, a.lots, a.rest, a.take, r0(a.close), r0(a.e0),
      (a.m100 / a.n100).toFixed(2), (a.m500 / a.n500).toFixed(2)].join(',') + '\n';
  // by group: what was taken, what rested, and the position's result while a side was set and while it was only held
  const names = ['CARROT_spot', 'POTATO_spot', 'BROCCOLI_spot', 'basket', 'CARROT_futures', 'POTATO_futures', 'BROCCOLI_futures'];
  const ix = {}; syms.forEach((s, k) => ix[s] = k);
  const G = names.map(() => ({tl: 0, te: 0, bl: 0, be: 0, b5: 0, pl: 0, pe: 0, p5: 0, live: 0, liveT: 0, hold: 0, holdT: 0, off: 0}));
  for (const f of F) {
    let g = grp[ix[f.sym]]; if (g === 7) g = 6;        // the future expiring today counts with its crop's futures
    const a = G[g], L = Math.abs(f.q), e = f.q * (M[f.sym][f.i] - f.px), h5 = f.q * (M[f.sym][Math.min(N - 1, f.i + 500)] - f.px);
    if (f.cls === 'take') { a.tl += L; a.te += e; } else if (isBot(f.cp)) { a.bl += L; a.be += e; a.b5 += h5; } else { a.pl += L; a.pe += e; a.p5 += h5; }
  }
  syms.forEach((s, k) => {
    const g = grp[k], gg = g === 7 ? 6 : g; G[gg].off += off[s].pnl;
    for (let t = 0; t < N - 1; t++) {
      const inv = POS[s][t] * (M[s][t + 1] - M[s][t]), sd = g === 7 ? 0 : R.side[g][t];
      if (sd === 1 || sd === -1) G[gg].live += inv; else G[gg].hold += inv;
    }
  });
  for (let g = 0; g < 7; g++) for (let t = 0; t < N - 1; t++) { const sd = R.side[g][t]; if (sd === 1 || sd === -1) G[g].liveT++; else G[g].holdT++; }
  let s3 = 'group,official_pnl,take_lots,take_edge_at_fill,bot_lots_on_our_quote,bot_edge_at_fill,bot_at_500,player_lots_on_our_quote,' +
    'player_edge_at_fill,player_at_500,position_pnl_signal_live,ticks_signal_live,position_pnl_holding,ticks_holding,side_changes\n';
  G.forEach((a, g) => { s3 += [names[g], r0(a.off), a.tl, r0(a.te), a.bl, r0(a.be), r0(a.b5), a.pl, r0(a.pe), r0(a.p5), r0(a.live), a.liveT,
    r0(a.hold), a.holdT, R.flips[g]].join(',') + '\n'; });
  // the scorecard at the close
  let s4 = 'name,family,episodes,fills_today,fills_scored,z,mean_lead_half_spreads,followed_at_close,fills_while_followed\n';
  const famn = ['crops', 'basket', 'futures'];
  for (const [k, c] of Object.entries(R.cards)) { const [nm, ff] = k.split('|'); s4 += [nm, famn[+ff], c.episodes, c.fillsToday, c.fillsScored, c.z, c.mean, c.followed, c.fillsFollowed].join(',') + '\n'; }
  // each name's lead after a fill on our quote: the move its way from the bots' midpoint at the fill
  const prod = s => s === 'VEGGIE_BASKET' ? 'basket' : /_F\d+/.test(s) ? s.split('_')[0] + '_futures' : s;
  const hs = [20, 100, 200, 500, 1000], T = {}, keepNames = new Set(['B45', 'B16', 'B04', 'B29', 'B47', 'B33', 'Thomas', 'Attis', 'Susie', 'Frank']);
  for (const f of F) {
    if (f.cls === 'take' || !f.inside) continue;
    const p = PX[f.sym], s = f.q > 0 ? -1 : 1, key = f.cp + ',' + prod(f.sym);
    const a = T[key] = T[key] || {n: 0, lead: hs.map(() => 0), cnt: hs.map(() => 0), right: 0, half: 0};
    a.n++; a.half += (p.ask[f.i] - p.bid[f.i]) / 2; const m0 = (p.bid[f.i] + p.ask[f.i]) / 2;
    hs.forEach((h, j) => { if (f.i + h < N) { const d = s * (M[f.sym][f.i + h] - m0); a.lead[j] += d; a.cnt[j]++; if (j === 3 && d > 0) a.right++; } });
  }
  let s5 = 'name,product,fills_on_our_quote,half_spread,lead_20,lead_100,lead_200,lead_500,lead_1000,right_at_500_pct\n';
  for (const [k, a] of Object.entries(T).sort((x, y) => x[0] < y[0] ? -1 : 1)) {
    if (!keepNames.has(k.split(',')[0]) || a.n < 10) continue;
    s5 += [k, a.n, (a.half / a.n).toFixed(2), ...hs.map((h, j) => a.cnt[j] ? (a.lead[j] / a.cnt[j]).toFixed(2) : ''),
      a.cnt[3] ? Math.round(100 * a.right / a.cnt[3]) : ''].join(',') + '\n';
  }
  return (window.CSV38 = {s2, s3, s4, s5});
};

// ---- 4. BROCCOLI's jumps, B33's fills before them, and what the rule took (results/day38-jumps.csv)
window.jumps38 = function () {
  const F = window.F38, M = window.M38, N = 10000, sp = M['BROCCOLI'];
  const fam = s => s.startsWith('BROCCOLI') || s === 'VEGGIE_BASKET';
  const out = [];
  for (let j = 1; j < N; j++) {
    const d = sp[j] - sp[j - 1]; if (Math.abs(d) < 8) continue;
    const pre = F.filter(f => f.cp === 'B33' && f.i >= j - 3 && f.i < j).map(f => (j - f.i) + ':' + f.sym + ':' + f.q);
    const t = j - 1; let lots = 0, g1 = 0, g50 = 0;       // the rule can only act on the tick before the jump
    for (const f of F) if (f.i === t && fam(f.sym) && f.cls === 'take') { lots += Math.abs(f.q); g1 += f.q * (M[f.sym][t + 1] - f.px); g50 += f.q * (M[f.sym][t + 50] - f.px); }
    out.push({tick: j, size: d, b33Before: pre, takenTickBefore: lots, gainNextMid: Math.round(g1), gainAt50: Math.round(g50)});
  }
  return out;                                         // window.R38.firings says which of these the rule fired on
};

// usage: await load38(38); replay38(); tables38(); jumps38();
