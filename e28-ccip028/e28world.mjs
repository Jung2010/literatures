// Minimal simnet world for E28's differential audit (no vitest).
// Port of tests/rungs/world.ts, with plain assertions and a CV-string API.
import { initSimnet } from '@stacks/clarinet-sdk';
import { Cl, cvToString } from '@stacks/transactions';

export const DAO = 'SP8A9HZ3PKST0S42VM9523Z9NV42SZ026V4K39WH';
export const BASE = `${DAO}.base-dao`, DIRECT = `${DAO}.ccd001-direct-execute`;
export const BPS = [250, 500, 750, 1000, 1500, 2000, 2500, 3000, 3500, 3750];
export const M = 1_000_000n, PS = 100_000_000n, ONE = 1_000_000n * M;
export const MANIFEST = 'tests/.build/activation/Clarinet.toml';
const HOLDER_MIA = 20_000_000n * M;
const IDLE_SUPPLY = 100_000_000_000n * M;

export function ok(v) { return String(v).startsWith('(ok'); }
export function uint(v) { const m = String(v).match(/u(\d+)/); if (!m) throw new Error(`not uint: ${v}`); return BigInt(m[1]); }
export function field(v, k) { const m = String(v).match(new RegExp(`\\(${k} u(\\d+)`)); return m ? BigInt(m[1]) : null; }
export function ask(amount, par, bps) { return (amount * par / PS) * (10000n - BigInt(bps)) / 10000n; }
export function alloc(pairs) { return Cl.list(pairs.map(([r, amt]) => Cl.tuple({ rung: Cl.principal(r), amount: Cl.uint(amt) }))); }
export function rungs(list) { return Cl.list(list.map((r) => Cl.principal(r))); }

export async function world() {
  const sim = await initSimnet(MANIFEST, true, { trackCoverage: false, trackCosts: false });
  const accounts = sim.getAccounts();
  const D = accounts.get('deployer');
  const APPROVERS = [1, 2, 3, 4, 5].map((i) => accounts.get(`wallet_${i}`));
  const X = accounts.get('wallet_6'), Y = accounts.get('wallet_7'), Z = accounts.get('wallet_8');
  const EXTRA = [accounts.get('wallet_4'), accounts.get('wallet_5')];
  const id = (n) => `${D}.${n}`;
  const BOOK = id('ccd015-redemption-book-mia-stx'), VAULT = id('ccd016-swap-vault-mia-v2');
  const PROPOSAL = id('ccip028-activate-mia-fair-redemption'), DISPATCH = id('mia-rung-dispatch');
  const R = Object.fromEntries(BPS.map((b) => [b, id(`mia-rung-${b}-v1`)]));
  const SELLERS = Array.from({ length: 51 }, (_, i) => id(`mock-book-seller-${i}`));
  let failures = [];
  let checks = 0;

  function check(label, actual, expected) {
    checks++;
    const okv = typeof expected === 'function' ? expected(actual) : String(actual) === String(expected);
    if (!okv) failures.push(`${label}: got ${actual}`);
    return actual;
  }
  function raw(sender, contract, fn, args = []) {
    try { return cvToString(sim.callPublicFn(contract, fn, args, sender).result); }
    catch (e) { return `runtime-error: ${String(e?.message ?? e).slice(0, 300)}`; }
  }
  function call(sender, contract, fn, args = []) { return raw(sender, contract, fn, args); }
  function read(contract, fn, args = []) { return cvToString(sim.callReadOnlyFn(contract, fn, args, D).result); }
  function mia(who) { return uint(read('mock-mia', 'get-balance', [Cl.principal(who)])); }
  function stx(who) { return sim.getAssetsMap().get('STX')?.get(who) ?? 0n; }
  function offer(who) { return read(BOOK, 'get-offer', [Cl.principal(who)]); }
  function offers() { return uint(read(BOOK, 'get-offer-count')); }
  function par() { return uint(read(BOOK, 'get-par-scaled')); }
  function advance(n) { sim.mineEmptyBurnBlocks(n); }
  function mint(who, amount) { return cvToString(sim.callPublicFn('mock-mia', 'mint', [Cl.uint(amount), Cl.principal(who)], D).result); }
  function deploy(name, source) {
    const r = cvToString(sim.deployContract(name, source, { clarityVersion: 7 }, D).result);
    return id(name);
  }
  function executeVia(proposal) {
    for (const who of APPROVERS) {
      if (read(BASE, 'executed-at', [Cl.principal(proposal)]) !== 'none') break;
      call(who, DIRECT, 'direct-execute', [Cl.principal(proposal)]);
    }
  }
  function fill(ustx) {
    sim.transferSTX(ustx, BOOK, D);
    const r = call(X, BOOK, 'cross-book');
    advance(2);
    return r;
  }
  function initAll(skip = []) {
    for (const bps of BPS) if (!skip.includes(bps)) call(Z, R[bps], 'initialize', [Cl.uint(bps)]);
  }
  function sendStx(amount, to) { sim.transferSTX(amount, to, D); }

  const bootstrap = deploy('rung-bootstrap', `(impl-trait '${DAO}.proposal-trait.proposal-trait)
(define-private (enable (who principal)) (contract-call? '${DIRECT} set-approver who true))
(define-public (execute (sender principal))
  (begin
    (asserts! (is-eq contract-caller '${BASE}) (err u1))
    (try! (contract-call? '${BASE} set-extension '${DIRECT} true))
    (map enable (list ${APPROVERS.map((a) => `'${a}`).join(' ')}))
    (try! (contract-call? '${DIRECT} set-signals-required u3))
    (try! (contract-call? '${DIRECT} set-sunset-block (+ stacks-block-height u1000000)))
    (ok true)))
`);
  call(DAO, BASE, 'construct', [Cl.principal(bootstrap)]);
  for (const who of [X, Y, Z, ...EXTRA]) mint(who, HOLDER_MIA);
  mint(D, IDLE_SUPPLY);

  return {
    sim, D, X, Y, Z, EXTRA, APPROVERS, BOOK, VAULT, PROPOSAL, DISPATCH, R, SELLERS,
    check, fails: () => failures, checks: () => checks, call, raw, read, mia, stx, offer, offers,
    par, advance, mint, deploy, executeVia, fill, initAll, sendStx,
  };
}
