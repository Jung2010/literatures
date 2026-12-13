// Regression repros for the CCIP-028 findings already reported on bounty mxjgk5iwd.
// Run against a new PR head to see which fixes are complete:
//   REPRODUCED  = the behaviour the poster accepted as a defect is still there
//   FIXED       = it no longer reproduces
//   (nothing here is a new claim; it is the replay set for the next round)
import { world, M, field, ask, BPS } from './e28world.mjs';
import { Cl } from '@stacks/transactions';

const out = [];
const short = (p) => p.slice(0, 6);
const peopleOf = (w) => [w.X, w.Y, w.Z, w.EXTRA[0], w.EXTRA[1]];
function rec(name, state, detail) {
  out.push({ name, state, detail });
  console.log(`\n### ${name}: ${state}\n${detail}`);
}

async function reproDustSeat() {
  const w = await world();
  w.initAll();
  w.executeVia(w.PROPOSAL);
  w.advance(500);
  const R = w.R[250];
  // exactly the book's rung minimum: 10,000 MIA
  const d = w.call(w.X, R, 'deposit', [Cl.uint(10_000n * M)]);
  const before = w.offer(R);
  const line = [`deposit 10,000 MIA -> ${d.slice(0, 80)}`, `offer before: ${before}`];
  w.sendStx(1n, w.BOOK);                       // 1 uSTX of crossing budget
  const cross = w.call(w.X, w.BOOK, 'cross-book');
  const after = w.offer(R), held = w.mia(R);
  line.push(`cross 1 uSTX -> ${cross.slice(0, 90)}`, `offer after: ${after}`, `rung MIA: ${held}`);
  const push = w.call(w.D, R, 'push');
  line.push(`push -> ${push}`, `offer after push: ${w.offer(R)}`);
  const repro = after === 'none' && held < 10_000n * M;
  rec('R1 dust refund removes a minimum rung seat', repro ? 'REPRODUCED' : 'FIXED', line.join('\n'));
}

async function reproPushRequeue() {
  const w = await world();
  w.initAll();
  w.executeVia(w.PROPOSAL);
  w.advance(500);
  const R = w.R[250];
  w.call(w.X, R, 'deposit', [Cl.uint(1_000_000n * M)]);
  const o = w.offer(R), amt = field(o, 'amount'), us = field(o, 'ustx');
  const line = [`rung offer ${amt} @ ${us}`];
  // a regular seller at the identical price (same amount, same ask) -> strict tie, FCFS
  const p = w.call(w.Y, w.BOOK, 'place-offer', [Cl.uint(amt), Cl.uint(us)]);
  line.push(`seller places the same price -> ${p}`);
  const order = () => w.read(w.BOOK, 'get-offer-book');
  const before = order();
  line.push(`book before push: ${before}`);
  const push = w.call(w.D, R, 'push');
  const after = order();
  line.push(`push (permissionless) -> ${push}`, `book after push: ${after}`);
  const idx = (s, who) => String(s).indexOf(who);
  const repro = idx(before, 'mia-rung-250-v1') < idx(before, w.Y) && idx(after, 'mia-rung-250-v1') > idx(after, w.Y);
  rec('R2 permissionless push() re-queues a seated rung behind a same-price offer', repro ? 'REPRODUCED' : 'FIXED', line.join('\n'));
}

async function reproParStale() {
  const w = await world();
  w.initAll();
  w.executeVia(w.PROPOSAL);
  w.advance(500);
  const R = w.R[250];
  w.call(w.X, R, 'deposit', [Cl.uint(1_000_000n * M)]);
  const oldPar = w.par(), o0 = w.offer(R);
  const line = [`par at deposit ${oldPar}, offer ${o0}`];
  // raise par: burn supply (treasury STX transfers do not move stx-account in this harness),
  // then commit the new value with update-par through the DAO
  const burn = w.call(w.D, 'mock-mia', 'burn', [Cl.uint(100_000_000n * M), Cl.principal(w.D)]);
  line.push(`burn 100M MIA -> ${burn}`);
  const prop = w.deploy('e28-update-par', `(impl-trait 'SP8A9HZ3PKST0S42VM9523Z9NV42SZ026V4K39WH.proposal-trait.proposal-trait)
(define-public (execute (sender principal))
  (begin (try! (contract-call? .ccd015-redemption-book-mia-stx update-par)) (ok true)))
`);
  w.executeVia(prop);
  const newPar = w.par(), o1 = w.offer(R);
  line.push(`par after update-par ${newPar} (+${Number((newPar - oldPar) * 10000n / oldPar)} bps), rung offer still ${o1}`);
  // cross the whole stale offer
  w.sendStx(field(o1, 'ustx') + 1n * M, w.BOOK);
  const before = w.stx(w.X);
  const cross = w.call(w.X, w.BOOK, 'cross-book');
  w.call(w.X, R, 'claim');
  const got = w.stx(w.X) - before;
  const shouldGet = ask(field(o0, 'amount'), newPar, 250);
  line.push(`cross -> ${String(cross).slice(0, 80)}`, `member got ${got} uSTX; at the new par it should get ${shouldGet} (short ${shouldGet - got})`);
  const repro = got + 1_000_000n < shouldGet;
  rec('R3 a par update leaves the seated rung ask stale and a cross fills it there', repro ? 'REPRODUCED' : 'FIXED', line.join('\n'));
}

const only = process.argv[2];
const all = [reproDustSeat, reproPushRequeue, reproParStale, reproRollBand];
for (const f of all) {
  if (only && !f.name.toLowerCase().includes(only.toLowerCase())) continue;
  try { await f(); } catch (e) { rec(f.name, 'ERROR', String(e).slice(0, 400)); }
}
console.log('\n--- summary ---');
for (const r of out) console.log(`${r.state}\t${r.name}`);

// R4: one fill that takes unfilled-index from just above MINT_FLOOR straight through the
// rescale band (< 1e6) closes the epoch instead of rescaling, leaving the leftover as an
// epoch reserve that every member must claim separately (E26 entry 1).
async function reproRollBand() {
  const w = await world();
  w.initAll();
  w.executeVia(w.PROPOSAL);
  w.advance(500);
  const R = w.R[250];
  const line = [];
  w.call(w.X, R, 'deposit', [Cl.uint(10_000_000n * M)]);
  const o = w.offer(R);
  // leave 10,001 MIA: >= RUNG_MIN_DEPOSIT so the offer stays seated, index ~1.0001e9
  const cut = field(o, 'ustx') * 10_001n * M / field(o, 'amount');
  w.fill(field(o, 'ustx') - cut);
  w.call(w.D, R, 'sync');
  const s1 = w.read(R, 'get-state');
  line.push(`after fill 1: idx=${field(s1,'unfilled-index')} resting=${field(s1,'resting')} scale=${field(s1,'scale')}`);
  const w2 = w.call(w.Y, R, 'deposit', [Cl.uint(9_989_000n * M)]);
  const s2 = w.read(R, 'get-state');
  line.push(`Y tops the rung to the 10M cap -> ${String(w2).slice(0,60)} idx=${field(s2,'unfilled-index')} resting=${field(s2,'resting')}`);
  const o2 = w.offer(R);
  const cut2 = field(o2, 'ustx') * 9_000n * M / field(o2, 'amount');   // leave 9,000 MIA
  w.fill(field(o2, 'ustx') - cut2);
  w.call(w.D, R, 'sync');
  const s3 = w.read(R, 'get-state');
  const epoch = field(s3, 'epoch'), scale = field(s3, 'scale');
  line.push(`after fill 2: epoch=${epoch} scale=${scale} idx=${field(s3,'unfilled-index')} resting=${field(s3,'resting')} rungMIA=${w.mia(R)}`);
  const claims = peopleOf(w).map((p) => `${short(p)}=${field(w.read(R, 'get-position', [Cl.principal(p)]), 'mia')}`);
  line.push(`claims after the roll: ${claims.join(' ')}`);
  const repro = epoch === 1n && scale === 0n && w.mia(R) > 8_999n * M;
  rec('R4 a single fill through the rescale band rolls the epoch and parks the leftover in epoch-reserve', repro ? 'REPRODUCED' : 'FIXED', line.join('\n'));
}
