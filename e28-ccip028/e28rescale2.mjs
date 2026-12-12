// Scripted rescale walk WITH the independent pro-rata model.
// Each round: one member deposits, a fill leaves ~500 MIA (dust refund), which
// drops unfilled-index below MINT_FLOOR -> rescale (or roll when it goes under 1e6).
import { world, M, field } from './e28world.mjs';
import { Cl } from '@stacks/transactions';

const N = 1_000_000_000n;
const w = await world();
w.initAll();
w.executeVia(w.PROPOSAL);
w.advance(500);
const R = w.R[250];
const people = [w.X, w.Y, w.Z, w.EXTRA[0], w.EXTRA[1]];
const short = (p) => p.slice(0, 6);
const mia = new Map(people.map((p) => [p, 0n]));
const stx = new Map(people.map((p) => [p, 0n]));
const paidMia = new Map(people.map((p) => [p, 0n]));
const paidStx = new Map(people.map((p) => [p, 0n]));
const inMia = new Map(people.map((p) => [p, 0n]));
let deposited = 0n, sold = 0n, recv = 0n;

const st = () => { const s = w.read(R, 'get-state'); return `epoch=${field(s,'epoch')} scale=${field(s,'scale')} members=${field(s,'members')} idx=${field(s,'unfilled-index')}`; };
const offer = () => { const o = w.offer(R); return o === 'none' ? { amt: 0n, us: 0n } : { amt: field(o, 'amount'), us: field(o, 'ustx') }; };

function modelFill(soldMia, spentStx) {
  let msum = 0n;
  for (const p of people) msum += mia.get(p);
  if (msum === 0n) return;
  for (const p of people) {
    const mi = mia.get(p);
    if (mi === 0n) continue;
    stx.set(p, stx.get(p) + spentStx * N * mi / msum);
    mia.set(p, mi - soldMia * N * mi / msum);
  }
}

function fillLeaving(leave) {
  const o = offer();
  if (o.amt === 0n) return null;
  const cut = o.us * leave / o.amt;
  const budget = o.us - (cut > 0n ? cut : 1n);
  const bal0 = w.mia(R), stx0 = w.stx(R);
  const r = w.fill(budget);
  if (!String(r).startsWith('(ok')) { console.log('cross failed', r); return null; }
  const bal1 = w.mia(R), stx1 = w.stx(R);
  const refund = bal1 - bal0;
  const s = o.amt - offer().amt - refund;
  const spent = stx1 - stx0;
  sold += s; recv += spent;
  modelFill(s, spent);
  console.log(`  fill sold=${s} refund=${refund} spent=${spent} ${st()}`);
  return { s, spent };
}

function deposit(p, amount) {
  const r = w.call(p, R, 'deposit', [Cl.uint(amount)]);
  if (!String(r).startsWith('(ok')) { console.log('deposit failed', short(p), r); return; }
  mia.set(p, mia.get(p) + amount * N); inMia.set(p, inMia.get(p) + amount); deposited += amount;
  const pm = field(r, 'mia-paid') ?? 0n, ps = field(r, 'stx-paid') ?? 0n;
  if (pm) { paidMia.set(p, paidMia.get(p) + pm); mia.set(p, mia.get(p) - pm * N); }
  if (ps) paidStx.set(p, paidStx.get(p) + ps);
  console.log(`dep ${short(p)} ${amount} ${st()}${pm || ps ? ` (settled mia=${pm} stx=${ps})` : ''}`);
}
function claim(p) {
  const r = w.call(p, R, 'claim');
  const pm = field(r, 'mia') ?? 0n, ps = field(r, 'stx') ?? 0n;
  if (pm) { paidMia.set(p, paidMia.get(p) + pm); mia.set(p, mia.get(p) - pm * N); }
  if (ps) paidStx.set(p, paidStx.get(p) + ps);
  console.log(`claim ${short(p)} mia=${pm} stx=${ps} ${st()}`);
}

deposit(w.X, 10n ** 13n);
fillLeaving(500n * M);
for (let i = 0; i < 4; i++) {
  deposit([w.Y, w.Z, w.EXTRA[0], w.EXTRA[1]][i], 5n * 10n ** 12n);
  fillLeaving(500n * M);
}
for (const p of people) claim(p);

function report(tag) {
  w.call(w.D, R, 'sync');
  console.log(`== ${tag} ${st()}`);
  let bad = 0n;
  for (const p of people) {
    const pos = w.read(R, 'get-position', [Cl.principal(p)]);
    const claimMia = field(pos, 'mia') ?? 0n;
    const claimStx = field(pos, 'stx') ?? 0n;
    const dm = claimMia - mia.get(p) / N;
    const ds = (paidStx.get(p) + claimStx) - stx.get(p) / N;
    if (dm > bad) bad = dm; if (-dm > bad) bad = -dm;
    console.log(`${short(p)} in=${inMia.get(p)} claimable=${claimMia} model=${mia.get(p) / N} d=${dm} | stx act=${paidStx.get(p) + claimStx} model=${stx.get(p) / N} d=${ds}`);
  }
  const rung = w.mia(R) + offer().amt;
  const out = [...paidMia.values()].reduce((a, b) => a + b, 0n);
  console.log(`mie conservation rung=${rung} out=${out} dep=${deposited} sold=${sold} -> ${rung + out + sold - deposited}`);
  return bad;
}
report('after claims');
