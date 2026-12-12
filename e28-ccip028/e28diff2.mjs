// E28 differential audit v2: epoch-aware pro-rata model.
// The contract keeps a closed epoch's leftover MIA in `epoch-reserve`, out of the
// next epoch's pool; the model now does the same (pool -> reserveClaim on a roll),
// so a roll with a sizeable leftover no longer looks like drift.
import { world, M, field } from './e28world.mjs';
import { Cl } from '@stacks/transactions';

const N = 1_000_000_000n;
const RUNG = Number(process.env.RUNG_BPS ?? 250);

function rng(seed) {
  let s = BigInt(seed);
  return () => { s = (s * 6364136223846793005n + 1442695040888963407n) & ((1n << 64n) - 1n); return Number(s >> 33n) / 2 ** 31; };
}

export async function run({ seed = 1, ops = 50, gifts = false, verbose = false } = {}) {
  const w = await world();
  w.initAll();
  w.executeVia(w.PROPOSAL);
  const par = w.par();
  w.advance(500);
  const R = w.R[RUNG];
  const people = [w.X, w.Y, w.Z, w.EXTRA[0], w.EXTRA[1]];
  const short = (p) => p.slice(0, 6);

  const pool = new Map(people.map((p) => [p, 0n]));        // nMIA, current epoch
  const reserve = new Map(people.map((p) => [p, 0n]));     // nMIA, closed epoch
  const stale = new Map(people.map((p) => [p, false]));
  const stxEnt = new Map(people.map((p) => [p, 0n]));      // nUSTX entitlement
  const paidMia = new Map(people.map((p) => [p, 0n]));
  const paidStx = new Map(people.map((p) => [p, 0n]));
  const inMia = new Map(people.map((p) => [p, 0n]));
  let deposited = 0n, sold = 0n, recv = 0n;
  let curEpoch = field(w.read(R, 'get-state'), 'epoch');
  const log = [];
  const say = (s) => { log.push(s); if (verbose) console.log(s); };
  const next = rng(seed);
  const pick = (a) => a[Math.floor(next() * a.length) % a.length];

  const offer = () => { const o = w.offer(R); return o === 'none' ? { amt: 0n, us: 0n } : { amt: field(o, 'amount'), us: field(o, 'ustx') }; };
  const st = () => { const s = w.read(R, 'get-state'); return `ep=${field(s,'epoch')} sc=${field(s,'scale')} mem=${field(s,'members')} idx=${field(s,'unfilled-index')}`; };

  function checkEpoch(tag) {
    const e = field(w.read(R, 'get-state'), 'epoch');
    if (e !== curEpoch) {
      let moved = 0n;
      for (const p of people) {
        if (pool.get(p) > 0n) {
          reserve.set(p, reserve.get(p) + pool.get(p));
          moved += pool.get(p);
          pool.set(p, 0n);
          stale.set(p, true);
        }
      }
      say(`ROLL ${curEpoch} -> ${e} moved=${moved / N} ${tag}`);
      curEpoch = e;
    }
  }

  function doFill(budget) {
    const o = offer();
    if (o.amt === 0n) return;
    const bal0 = w.mia(R), stx0 = w.stx(R);
    const r = w.fill(budget);
    if (!String(r).startsWith('(ok')) { say(`cross -> ${r}`); return; }
    const refund = w.mia(R) - bal0;
    const s = o.amt - offer().amt - refund;
    const spent = w.stx(R) - stx0;
    if (s === 0n) { say(`fill no movement`); return; }
    sold += s; recv += spent;
    let msum = 0n;
    for (const p of people) msum += pool.get(p);
    if (msum === 0n) { say('!! fill with empty model pool'); return; }
    for (const p of people) {
      const mi = pool.get(p);
      if (mi === 0n) continue;
      stxEnt.set(p, stxEnt.get(p) + spent * N * mi / msum);
      pool.set(p, mi - s * N * mi / msum);
    }
    say(`fill sold=${s / N} spent=${spent} refund=${refund / N} ${st()}`);
    checkEpoch('after fill');
  }

  function doDeposit(p, amount) {
    const r = w.call(p, R, 'deposit', [Cl.uint(amount)]);
    if (!String(r).startsWith('(ok')) { say(`deposit ${short(p)} -> ${r}`); return; }
    checkEpoch('after deposit');
    const back = field(r, 'mia-paid') ?? 0n, ps = field(r, 'stx-paid') ?? 0n;
    if (stale.get(p)) { paidMia.set(p, paidMia.get(p) + (back)); reserve.set(p, reserve.get(p) - back * N); stale.set(p, false); }
    if (ps) { paidStx.set(p, paidStx.get(p) + ps); stxEnt.set(p, stxEnt.get(p) - ps * N); }
    pool.set(p, pool.get(p) + amount * N);
    inMia.set(p, inMia.get(p) + amount); deposited += amount;
    say(`dep ${short(p)} ${amount} ${st()}${back || ps ? ` (paid mia=${back} stx=${ps})` : ''}`);
  }

  function doWithdraw(p, amount) {
    const r = w.call(p, R, 'withdraw', [Cl.uint(amount)]);
    if (!String(r).startsWith('(ok')) { say(`withdraw ${short(p)} -> ${r}`); return; }
    checkEpoch('after withdraw');
    const got = field(r, 'mia') ?? 0n, ps = field(r, 'stx') ?? 0n;
    if (got) paidMia.set(p, paidMia.get(p) + got);
    if (stale.get(p)) { reserve.set(p, reserve.get(p) - got * N); stale.set(p, false); }
    else pool.set(p, pool.get(p) - got * N);
    if (ps) { paidStx.set(p, paidStx.get(p) + ps); stxEnt.set(p, stxEnt.get(p) - ps * N); }
    say(`wd ${short(p)} ${amount} mia=${got} stx=${ps} ${st()}`);
  }

  function doClaim(p) {
    const r = w.call(p, R, 'claim');
    if (!String(r).startsWith('(ok')) { say(`claim ${short(p)} -> ${r}`); return; }
    checkEpoch('after withdraw');
    checkEpoch('after claim');
    const got = field(r, 'mia') ?? 0n, ps = field(r, 'stx') ?? 0n;
    if (got) paidMia.set(p, paidMia.get(p) + got);
    if (got && stale.get(p)) { reserve.set(p, reserve.get(p) - got * N); stale.set(p, false); }
    if (ps) { paidStx.set(p, paidStx.get(p) + ps); stxEnt.set(p, stxEnt.get(p) - ps * N); }
    say(`claim ${short(p)} mia=${got} stx=${ps} ${st()}`);
  }

  function report(tag) {
    w.call(w.D, R, 'sync');
    checkEpoch('sync');
    let worstM = 0n, worstS = 0n;
    for (const p of people) {
      const pos = w.read(R, 'get-position', [Cl.principal(p)]);
      const claimMia = field(pos, 'mia') ?? 0n;
      const claimStx = field(pos, 'stx') ?? 0n;
      const modelMia = (pool.get(p) + reserve.get(p)) / N;
      const modelStx = stxEnt.get(p) / N;   // remaining entitlement
      const dm = claimMia - modelMia;
      const ds = claimStx - modelStx;
      if (dm > worstM || -dm > worstM) worstM = dm > -dm ? dm : -dm;
      if (ds > worstS || -ds > worstS) worstS = ds > -ds ? ds : -ds;
      say(`${short(p)} mia ${claimMia} vs ${modelMia} d=${dm} | stx ${claimStx} vs ${modelStx} d=${ds} (paid ${paidStx.get(p)})`);
    }
    const rungAll = w.mia(R) + offer().amt;
    const out = [...paidMia.values()].reduce((a, b) => a + b, 0n);
    const outS = [...paidStx.values()].reduce((a, b) => a + b, 0n);
    const consM = rungAll + out + sold - deposited;
    const consS = w.stx(R) + outS - recv;
    say(`[${tag}] ${st()} consMia=${consM / N} consStx=${consS} worstM=${worstM} worstS=${worstS}`);
    return { worstM, worstS, consM, consS, log: log.slice() };
  }

  const amounts = [1000n * M, 5000n * M, 50000n * M, 300000n * M, 1000000n * M];
  for (let i = 0; i < ops; i++) {
    const roll = next();
    const p = pick(people);
    if (roll < 0.28) doDeposit(p, pick(amounts));
    else if (roll < 0.50) doWithdraw(p, pick([1n * M, 1000n * M, 50000n * M, 10n ** 13n]));
    else if (roll < 0.60) doClaim(p);
    else if (roll < 0.65) { w.call(w.D, R, 'push'); checkEpoch('after push'); }
    else if (roll < 0.70) { if (gifts) { w.sim.transferSTX(3n * M, R, w.D); w.sim.transferSTX(7n * M, R, w.D); say('gifts'); } }
    else {
      const o = offer();
      if (o.amt === 0n) { doFill(5n * M); continue; }
      const k = next();
      let budget;
      if (k < 0.40) budget = BigInt(Math.floor(next() * 40) + 1) * 1_000_000n;
      else if (k < 0.72) budget = o.us + 1n * M;                                  // sell out
      else budget = o.us - (o.us * 500n * M / o.amt > 0n ? o.us * 500n * M / o.amt : 1n); // leave ~500 MIA
      doFill(budget);
    }
  }
  return { w, ...report('final') };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const seed = Number(process.argv[2] ?? 1);
  const ops = Number(process.argv[3] ?? 50);
  const g = process.argv.includes('--gifts');
  const r = await run({ seed, ops, gifts: g, verbose: true });
  console.log(`RESULT seed=${seed} worstMia_u=${r.worstM} worstStx_u=${r.worstS} consMia_u=${r.consMia} consStx_u=${r.consStx}`);
}
