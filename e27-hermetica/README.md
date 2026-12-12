# Hermetica hBTC vault — Immunefi first pass (E27, 12-13 02:1x–02:4x KST)

Program: `hermetica` on Immunefi — **KYC not required**, rewards in USDC on Ethereum, max
$100,000, launched 2026-02-12, "Primacy of Impact" added 2026-03-31.
Scope: 11 Clarity assets + 2 later additions (Vault 2026-03-31, Vault 2026-11-23; the 2026-11-23
deployment is `vault-hbtc-v1-2` plus the newer `trading-hbtc-v2` / `zest-interface-hbtc-v2`,
which is where the least-reviewed code sits).

Why this lane: Clarity is where this slot has an edge (tooling + ecosystem knowledge from the
Arkadiko pass), the program needs no KYC, payouts are in USDC, and the vault holds real money.

## Assets in scope (resolved from the scope page's deployment txids via Hiro)

All under `SP1S1HSFH0SQQGWKB69EYFNY0B1MHRMGXR3J1FH4D`:

| contract | lines | note |
|---|---|---|
| hq-v1 | 439 | roles + timelock (owner/guardian/trader/rewarder/manager/fee-setter/protocol) |
| blacklist-v1 | 178 | soft/full blacklist, blacklister role |
| token-hbtc | 112 | SIP-010 share token, mint/burn protocol-gated |
| state-hbtc-v1 | 1424 | config + accounting (total-assets, pending-fees/rf, share price, express limit) |
| reserve-hbtc-v1 / reserve-fund-hbtc-v1 / fee-collector-hbtc-v1 | 29/29/30 | sBTC holder, loss buffer, fees |
| controller-hbtc-v1 | 186 | reward/loss logging, pending settlement |
| hermetica-interface-hbtc-v1 | 204 | trader-side USDh stake/unstake/mint/redeem + sweep |
| vault-hbtc-v1-1 / v1-2 | 294/324 | user entry points and claim state machine |
| trading-hbtc-v2 | 235 | Zest positions, batched claim funding (deployed 11-23) |
| zest-interface-hbtc-v2 | 128 | Zest collateral/borrow/repay (deployed 11-23) |

Sources are in `src/` (Hiro `/v2/contracts/source`). `live.mjs` reads the live configuration,
`bal.mjs` the protocol token balances.

## Live state (block ≈ 9,799,8xx, 12-13 02:2x KST)

- `total-assets` 4,895,167,512 = **48.95 sBTC**; `net-assets` 4,895,132,339 (pending-rf 35,173).
- hBTC supply 4,788,029,855; share price **1.0223688** (≈2.24 % accrued yield since launch).
- Deposit cap 50 sBTC → only ≈1.05 sBTC of headroom. min-deposit/min-redeem 100 sats.
- Cooldown 259,200 s (3 d); express cooldown 14,400 s (4 h); express limit 250 bps of supply per
  86,400 s window; exit-fee 0, express-fee 50 bps; mgmt/perf 0; max-deviation 7 bps per state update.
- Strategies: sBTC is deposited into Zest as collateral (`zest-collateral-add`), USDh is borrowed
  and staked into sUSDh; the reserve holds no sBTC by design (0 now) and 484,182.78 sUSDh.
- The vault currently escrows **2.035 sBTC** for funded-but-unredeemed claims.

Accounting model: `net-assets = total-assets − pending-fees − pending-rf`; price = net-assets·1e8 /
supply; deposits mint `assets·supply/net-assets`; a redemption claim escrows shares, is priced at
funding time (`shares·price/1e8`), the vault burns the escrowed shares and removes the gross assets
from `total-assets`, then `redeem` pays `assets − fee` to the claimant and the fee to the collector.

## What was verified (no material defect found in this pass)

1. **Share/deposit rounding** is the conservative direction (deposit floors shares, redeem floors
   assets); donations cannot move the price because `total-assets` is a variable, not a balance.
2. **Price-move guard**: every `state.update-state` (the only writer of total-assets/supply) ends with
   `check-max-deviation` (7 bps), so no single call can be used to reprice the vault. `update-state`
   itself is restricted to registered protocol contracts.
3. **Claim state machine**: a claim escrows shares in the vault; `cancel` is only allowed while
   unfunded and non-express; `process-claim` refuses a second funding; `redeem` deletes the claim;
   the vault's escrow always covers the outstanding claims, and a funded claim's gross stays in the
   vault until redeemed (excluded from total-assets, so no double count).
4. **Cooldown and express limit**: both are enforced at request time (`check-request-redeem-auth` →
   `consume-express-limit`, which only decrements when the caller is a protocol, i.e. the vault), and
   the funding side re-checks the claim's timestamp; `fund-claim-many` (pre-cooldown funding) is
   manager-only.
5. **Peg-out path**: `redeem-peg-out(-many)` redeems the claim first, then calls the official
   `sbtc-withdrawal.initiate-withdrawal-request`, which locks `amount + max-fee` from **tx-sender**
   (the user), not from the vault — so the escrow of other claims cannot be consumed. Every claim in
   `-many` must belong to tx-sender.
6. **Reserve outflows** can only go to a registered protocol address (`check-is-protocol-two` on
   caller and recipient) and the asset must be allow-listed; the fee address setter is owner-only;
   every state setter (fees, caps, toggles, custom cooldown/exit-fee, asset/external lists) carries an
   HQ role check; mint/burn of hBTC is protocol-gated.
7. **sBTC token** (`SM3VDXK3…sbtc-token`) `transfer` accepts `sender == tx-sender` **or**
   `sender == contract-caller`, which is what lets the vault move its own escrow; the vault never
   passes a foreign sender.

## Low-severity observations (not payable at this program's Critical/High-only impact list)

- **`hq-v1.confirm-new-timelock`, `confirm-new-owner`, `confirm-*-request` and
  `state.confirm-*-request` take no caller authorization** — any account can activate the owner's
  pending, timelock-expired request. The request itself is owner-gated and cancellable, so this only
  removes the owner's final veto (a stale request can be activated later by anyone).
- **`fee-collector.withdraw(asset)` is permissionless** — it always pays the protocol's own
  fee-address, so it is a sweep trigger, not a loss.

Both are recorded for completeness; neither is in the program's impact list (theft / permanent
freeze / insolvency / unclaimed-yield theft / temporary freeze).

## Open leads for the next pass

- `hermetica-unstake-and-withdraw` computes the USDh amount from the *pre-unstake* sUSDh ratio and
  ignores the silo's actual withdrawal amount; if the ratio moves between the two calls, dust is left
  in the interface (trader-sweepable) or the transfer under-funds (revert). Trader-only entry point.
- Express-limit griefing: an address holding ≥2.5 % of supply can consume the whole express window,
  forcing others onto the 3-day path; costs them the 0.5 % fee and a 4 h lock each time.
- A Clarinet simnet harness (13 contracts + sbtc/pyth/usdh stubs) would let us test the claim/funding
  matrix and the loss path (`controller.handle-loss-*`) directly; not built in this pass.
- Read the 2026-11-23 `trading-hbtc-v2` / `zest-interface-hbtc-v2` against the live Zest market
  traits for argument-order or trait-principal mistakes (both are trader-gated, so impact needs the
  trader key).
