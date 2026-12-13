# faktory-pool-v3 — review @520d867 (E29, 2026-12-13)

Scope: `contracts/faktory-pool-v3.clar` (410 lines, Clarity 7, `Rapha-btc/faktory-pool-v3@520d867`).
Artifact: this folder. Harness: `@stacks/clarinet-sdk` 4.3.0 simnet, plain node scripts (no vitest).

## Method

* `clar/pool-sim.clar` is the submitted contract byte-for-byte except two constants:
  `SBTC` → a mock SIP-010 that uses the real asset name `sbtc-token`, and `FAKTORY_ADDRESS` → a sim wallet.
  Nothing else changed (diff is two lines).
* `clar/mock-sbtc.clar`, `clar/mock-token.clar`: standard SIP-010 (`transfer` asserts `tx-sender == sender`,
  rejects zero via `ft-transfer?`), 8 decimals.
* `harness/t4.mjs`: 400 randomized ops (buy / sell / add-liquidity / remove-liquidity) over 6 wallets,
  invariant checked **after every successful op**: `reserve-sbtc == pool's real sBTC balance`,
  `reserve-token == pool's real token balance`, total sBTC across all holders == minted, and
  `k = reserve-sbtc * reserve-token` never decreasing on buys/sells.
* `harness/t3c.mjs`: contract-held-LP scenario.

## F-1 (INFO — refutation of a board claim) LP held by a contract is not permanently stuck

Several entries state as a Medium/Low that LP sent to a contract is lost forever because `transfer`
checks `tx-sender` (L43) rather than `contract-caller`.

What is true: the LP token has no allowance mechanism (plain SIP-010) and `transfer` only accepts the
owner as `tx-sender`, so a holder contract cannot *transfer* the LP onward.

What is false: the holder can **redeem** it. `remove-liquidity` has no gate and pays `tx-sender`; a
holder contract calls it inside `as-contract?` and declares the LP burn in its allowance:

```
(as-contract? ((with-ft '<pool> "lp-sbtc-token" lp))
  (try! (contract-call? '<pool> remove-liquidity token lp u0 u0))
  true)
```

Measured (`harness/t3c.mjs`, all `(ok true)`):

| step | result |
|---|---|
| user V adds 200,000 LP | ok |
| V transfers 150,000 LP to `lp-holder` | ok (V is tx-sender) |
| holder redeems 150,000 LP | ok — holder receives 150,000 sats + 150,000 tokens |
| holder hands both back to V under its own `with-ft` allowances | ok |

Without the `with-ft (pool "lp-sbtc-token" lp)` clause the same redeem returns **`(err u128)`** (the
holder's asset allowance check), which is the only integration requirement. No pool change is needed;
the fix is documentation for LP-holding contracts (vaults/vesting). Please restate/drop the "LP is
stuck" finding so it is not fixed by loosening `transfer`.

## F-2 (INFO — already claimed on the board, confirmed) token == sBTC bricks LP exit

`initialize-pool` accepts the sBTC contract as `token` with `asset = "sbtc-token"` (init `(ok true)`).
`add-liquidity` then works, but `remove-liquidity` always returns **`(err u0)`**: both `with-ft` legs name
the same `(contract, asset)` pair and the pool's `as-contract?` cannot satisfy the combined payout.
LP is unrecoverable, `sell` keeps draining sBTC and `add-liquidity` keeps accepting deposits.
First claimed on the board by `ciq...`/`mxlf2m5a` — recorded here only as reproduced, not re-claimed.

## F-3 (INFO — already claimed, confirmed) `extra-token = 0` reverts initialize-pool

The extra-token leg (L351-353) calls `ft-transfer?` with amount 0 → `(err u3)`; init is atomic and
retryable with `extra-token >= 1`. Duplicate of board entries `mxlmc0uf`/`mxlnggvm`.

## Clean, measured

* 374/400 random ops succeeded (26 rejected: dust zero-transfer reverts, insufficient balances); **0
  invariant failures**: reserves == balances after every op, sBTC conserved exactly.
* `k` never fell on any successful buy/sell (CPMM bound holds with the floor/ceil rounding).
* 1,000,000-sat buy → sell-all round trip nets **−5,173 sats** (0.1% Faktory fee + 0.3% rebate).
* ceil on add, floor on remove (pool-favourable); seed LP 100% at SAINT; init-once; second init `u403`;
  pre-init `buy`/`sell` revert atomically (division by zero / zero-transfer), no state change.
* Donations cannot move price (reserves are internal); `check-token` pins `contract-of` (u408).
* Gate bypass via `as-contract?` (tx-sender == contract-caller) and the sub-1000-sat fee floor are real
  and already on the board; not re-claimed.

## Reproduce

```
git clone https://github.com/Rapha-btc/faktory-pool-v3 && cd faktory-pool-v3   # 520d867
# copy clar/*.clar into a scratch folder; the scripts expect /workspace/e29-faktory layout
node harness/t4.mjs     # invariants, 400 random ops
node harness/t3c.mjs    # contract-held LP redeem
```
