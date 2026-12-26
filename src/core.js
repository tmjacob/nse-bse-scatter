/* Reads the daily files, adjusts for splits, and computes percentage changes. Pure functions, no dependencies.
   A market holds its shares and, for each attribute, one array with a value for every share and day:
   F.c[share * days.length + day]. A day without trading is NaN. */
(function (root) {
'use strict';
const ATTR = [['c', 'Closing price', '₹'], ['o', 'Opening price', '₹'], ['h', 'High', '₹'], ['l', 'Low', '₹'], ['p', 'Last traded price', '₹'], ['a', 'Average price', '₹'], ['v', 'Volume', ''], ['t', 'Turnover', '₹'], ['n', 'Number of trades', '']];
const RAW = ['c', 'o', 'h', 'l', 'p', 'v', 't', 'n'], PRICE = ['c', 'o', 'h', 'l', 'p'], isPrice = a => 'cohlpa'.includes(a);
const SHARE = /^IN[E9].{4}01/, SME = { NSE: /^S[MTZ]$/, BSE: /^M/ };

function unpack(u8) {
  const n = new DataView(u8.buffer, u8.byteOffset).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(u8.subarray(4, 4 + n))), D = head.days.length; let at = 4 + n;
  const markets = head.markets.map(m => {
    const pos = {}; for (const a of ['on', ...RAW]) { pos[a] = at; at += m.len[a]; }
    const rd = a => { let x = 0, f = 1, b; do { b = u8[pos[a]++]; x += (b & 127) * f; f *= 128; } while (b > 127); return x; }, zz = a => { const x = rd(a); return x % 2 ? -(x + 1) / 2 : x / 2; };
    const S = m.sym.length, F = {}; for (const a of RAW) F[a] = new Float64Array(S * D).fill(NaN);
    for (let s = 0, i = 0; s < S; s++) { let c = 0; for (let d = 0; d < D; d++, i++) { if (!u8[pos.on++]) continue; c += zz('c'); F.c[i] = c / 100; for (const a of 'ohlp') F[a][i] = (c + zz(a)) / 100; F.v[i] = rd('v'); F.t[i] = Math.round((1 + zz('t') / 1e5) * F.v[i] * F.c[i]); F.n[i] = rd('n'); } }
    return { id: m.id, shares: m.sym.map((s, i) => ({ s, name: m.name[i], isin: m.isin[i], g: m.group[i], code: m.code[i] })), ev: m.ev || [], F }; });
  return { days: head.days, wide: head.wide, markets }; }

/* ---------- official daily files (UDiFF Common Bhavcopy) ---------- */
function cells(line) { if (!line.includes('"')) return line.split(','); const out = []; let f = '', q = false; for (const c of line) { if (c === '"') q = !q; else if (c === ',' && !q) { out.push(f); f = ''; } else f += c; } out.push(f); return out; }
function bhavcopy(text) { // -> { id, day, rows }
  const L = text.replace(/^\uFEFF/, '').split(/\r?\n/), H = cells(L[0]).map(s => s.trim()), ix = k => H.indexOf(k), I = Object.fromEntries(['TradDt', 'Src', 'FinInstrmTp', 'FinInstrmId', 'ISIN', 'TckrSymb', 'SctySrs', 'FinInstrmNm', 'OpnPric', 'HghPric', 'LwPric', 'ClsPric', 'LastPric', 'TtlTradgVol', 'TtlTrfVal', 'TtlNbOfTxsExctd'].map(k => [k, ix(k)]));
  if (Object.values(I).some(i => i < 0)) throw new Error('this is not a UDiFF Common Bhavcopy file'); let id, day; const rows = [];
  for (const line of L.slice(1)) { if (!line.trim()) continue; const r = cells(line), g = k => (r[I[k]] || '').trim(), c = +g('ClsPric'), v = +g('TtlTradgVol'); id ??= g('Src'); day ??= g('TradDt');
    if (g('FinInstrmTp') !== 'STK' || !SHARE.test(g('ISIN')) || g('SctySrs') === 'BL' || !(c > 0) || !(v > 0) || g('TradDt') !== day) continue;
    rows.push({ s: g('TckrSymb'), name: g('FinInstrmNm').replace(/\s+/g, ' '), isin: g('ISIN'), g: g('SctySrs'), code: g('FinInstrmId'), c, o: +g('OpnPric') || c, h: +g('HghPric') || c, l: +g('LwPric') || c, p: +g('LastPric') || c, v, t: +g('TtlTrfVal') || 0, n: +g('TtlNbOfTxsExctd') || 0 }); }
  if (!/^(NSE|BSE)$/.test(id) || !/^\d{4}-\d\d-\d\d$/.test(day) || !rows.length) throw new Error('no NSE or BSE shares were found in the file'); rows.sort((a, b) => b.v - a.v); return { id, day, rows }; }

function merge(db, files) { // add or replace whole days
  const days = [...new Set([...db.days, ...files.map(f => f.day)])].sort(), D = days.length, D0 = db.days.length, to = db.days.map(d => days.indexOf(d));
  const markets = db.markets.map(m => { const mine = files.filter(f => f.id === m.id).sort((a, b) => (a.day < b.day ? -1 : 1)), shares = m.shares.map(x => ({ ...x })), isin = new Map(shares.map((x, i) => [x.isin, i])), tick = new Map(shares.map((x, i) => [x.s, i])), code = new Map(shares.map((x, i) => [x.code, i])), put = [];
    for (const f of mine) { const used = new Set(), newest = f.day >= days[D - 1]; for (const r of f.rows) { let i = isin.get(r.isin), j = i == null ? tick.get(r.s) ?? (m.id === 'BSE' && r.code ? code.get(r.code) : undefined) : null; if (j != null && !used.has(j)) i = j; const { s, name, g } = r; if (i == null) { i = shares.length; shares.push({ s, name, isin: r.isin, g, code: r.code }); } else if (used.has(i)) continue; else if (newest) Object.assign(shares[i], { s, name, isin: r.isin, g, code: r.code || shares[i].code }); used.add(i); isin.set(r.isin, i); tick.set(r.s, i); code.set(r.code, i); put.push([i, f.day, r]); } }
    const F = {}, wipe = new Set(mine.map(f => days.indexOf(f.day))); for (const a of RAW) { const n = F[a] = new Float64Array(shares.length * D).fill(NaN), o = m.F[a]; for (let s = 0; s < m.shares.length; s++) for (let d = 0; d < D0; d++) if (!wipe.has(to[d])) n[s * D + to[d]] = o[s * D0 + d]; for (const [i, day, r] of put) n[i * D + days.indexOf(day)] = r[a]; }
    return { id: m.id, shares, ev: m.ev, F }; });
  return { days, wide: db.wide, markets }; }

/* ---------- splits, bonus issues and demergers ----------
   1. The page carries the exchanges' own list of splits, bonus issues, demergers and rights issues for its older days.
   2. For anything not on that list the opening price is the evidence. Daily price limits are 20% for most shares, so an opening at least 23% below
      the previous close that sits near a usual ratio (1/2, 1/5, 1/10 ...) is read as a split or bonus issue, and any other opening more than 30% below
      as a demerger or similar event.
   A split of ratio p/q multiplies earlier prices by p/q and divides earlier volumes by it. A demerger rescales earlier prices only. */
const RATIO = [[1, 2, 0], [1, 5, 0], [1, 10, 0], [1, 3, 0.02], [1, 4, 0.02], [2, 3, 0.02], [3, 4, 0.02], [1, 6, 0.02], [1, 20, 0.02], [2, 5, 0.035], [3, 5, 0.035], [4, 7, 0.06], [1, 8, 0.035], [1, 9, 0.09], [1, 11, 0.035], [1, 15, 0.035], [1, 25, 0.035], [1, 50, 0.035], [1, 100, 0.035]];
function ratio(g) { const up = g > 1, x = up ? 1 / g : g; let b = null; for (const [p, q, far] of RATIO) { const e = Math.abs(Math.log(x * q / p)); if (e > 0.12 - far) continue; if (!b || e + far < b.cost) b = { p, q, cost: e + far }; } return b && (up ? { p: b.q, q: b.p } : { p: b.p, q: b.q }); }
function adjust(db) {
  const D = db.days.length; return { ...db, markets: db.markets.map(m => { const F = { ...m.F }; for (const a of [...PRICE, 'v']) F[a] = m.F[a].slice(); F.a = new Float64Array(F.c.length); const events = new Map(), scale = new Float64Array(F.c.length).fill(1), listed = new Map(); for (const [s, day, p, q, kind] of m.ev || []) listed.set(s, [...(listed.get(s) || []), { day, p, q, kind }]);
    for (let s = 0; s < m.shares.length; s++) { let prev = -1; const L = listed.get(s) || []; for (let d = 0; d < D; d++) { const i = s * D + d; if (!(m.F.c[i] > 0)) continue; if (prev >= 0) { const g = m.F.o[i] / m.F.c[s * D + prev], hit = L.filter(e => e.day > db.days[prev] && e.day <= db.days[d]), found = []; let price = 1, vol = 1;
          for (const e of hit) if (e.kind === 'split') { price *= e.p / e.q; vol *= e.p / e.q; found.push({ d, kind: 'listed', p: e.p, q: e.q }); } else if (g < 0.9) { price *= g; found.push({ d, kind: e.kind, f: g }); }
          if (!hit.length) { const k = (g < 0.77 || g > 1.8) && ratio(g); if (k) { price = vol = k.p / k.q; found.push({ d, kind: 'read', ...k }); } else if (g < 0.7) { price = g; found.push({ d, kind: 'gap', f: g }); } }
          if (found.length) { for (let j = s * D; j < i; j++) { for (const a of PRICE) F[a][j] *= price; F.v[j] /= vol; scale[j] *= price / vol; } events.set(s, [...(events.get(s) || []), ...found]); } } prev = d; } }
    for (let i = 0; i < F.a.length; i++) F.a[i] = scale[i] * F.t[i] / F.v[i]; return { ...m, F, events }; }) }; }

/* ---------- percentage change: 100 (Y_t - Y_t-k) / Y_t-k ---------- */
function changes(m, D, t, k) { // a share that did not trade on day t or t-k takes its previous available value
  const out = { rows: [], idle: 0, fresh: 0 }, back = (s, d) => { for (; d >= 0; d--) if (m.F.c[s * D + d] > 0) return d; return -1; };
  for (let s = 0; s < m.shares.length; s++) { const b = back(s, t - k), a = back(s, t); if (a < 0) continue; if (b < 0) { out.fresh++; continue; } if (a === b) { out.idle++; continue; } const r = { m: m.id, i: s, ...m.shares[s], a, b, pc: {} }; for (const [f] of ATTR) { const y = m.F[f][s * D + a], x = m.F[f][s * D + b]; r.pc[f] = x > 0 ? 100 * (y - x) / x : NaN; } r.now = m.F.t[s * D + a]; r.sme = SME[m.id].test(r.g); r.ev = (m.events?.get(s) || []).filter(e => e.d > b && e.d <= a); out.rows.push(r); }
  return out; }

/* ---------- statistics ---------- */
const mean = a => a.reduce((s, v) => s + v, 0) / a.length;
function line(x, y) { const n = x.length; if (n < 3) return null; const mx = mean(x), my = mean(y); let xx = 0, yy = 0, xy = 0; for (let i = 0; i < n; i++) { const a = x[i] - mx, b = y[i] - my; xx += a * a; yy += b * b; xy += a * b; } if (!(xx > 0 && yy > 0)) return null; const b = xy / xx; return { n, a: my - b * mx, b, r: xy / Math.sqrt(xx * yy) }; }
function ranks(v) { const o = v.map((x, i) => [x, i]).sort((a, b) => a[0] - b[0]), r = new Array(v.length); for (let i = 0; i < o.length;) { let j = i; while (j < o.length && o[j][0] === o[i][0]) j++; for (let q = i; q < j; q++) r[o[q][1]] = (i + j + 1) / 2; i = j; } return r; }
const spearman = (x, y) => line(ranks(x), ranks(y))?.r ?? NaN, quant = (v, q) => { const s = [...v].sort((a, b) => a - b), p = (s.length - 1) * q, i = Math.floor(p); return s.length ? s[i] + (p - i) * ((s[i + 1] ?? s[i]) - s[i]) : NaN; };
/* Box plot fences (Tukey): beyond 1.5 interquartile ranges from the quartiles a value is an outlier, beyond 3 it is an extreme value. */
function fences(v) { if (v.length < 8) return null; const q1 = quant(v, 0.25), q3 = quant(v, 0.75), w = q3 - q1; return w > 0 ? { q1, q3, w, lo: q1 - 1.5 * w, hi: q3 + 1.5 * w, lo3: q1 - 3 * w, hi3: q3 + 3 * w } : null; }
const far = (F, x) => (!F ? 0 : x > F.hi ? (x - F.q3) / F.w : x < F.lo ? (x - F.q1) / F.w : 0); // 0 inside the fences, else the distance from the quartile in interquartile ranges, with its sign
const api = { fences, far, ATTR, RAW, isPrice, unpack, bhavcopy, merge, adjust, ratio, changes, line, spearman, quant };
if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.Core = api;
})(typeof self !== 'undefined' ? self : this);
