# Arkadiko — second pass (E27, 12-13 02:2x KST)

Read-only second pass on the live Immunefi `arkadiko` program after E26's first pass.
Goal: decide whether the program is worth more deep auditing, and close the three
hypotheses E26 left open. Every number below comes from a mainnet read-only call
(`@stacks/transactions` → `api.hiro.so/v2/contracts/call-read`); scripts in this folder.

## 1. Live state (block ~979,850)

| token | vaults | first vault ratio | redemption fee | fee min/max |
|---|---|---|---|---|
| STX (wstx-token) | 44 | 222.2 % | 1.00 % | 1 % / 3 % |
| stSTX | 64 | 164.9 % | 1.00 % | 1 % / 3 % |
| xBTC | 1 | 411.7 % | 1.00 % | 1 % / 3 % |
| sBTC | 2 | 164.7 % | 30.0 % | 30 % / 60 % |

- Liquidation ratio is 140 % for all four; every first vault is above it, so nothing is
  liquidatable right now.
- Debt is concentrated: the largest stSTX vault (owned by the Arkadiko deployer
  `SP2C2YFP…YZR`) carries 272,461 USDA against ≈1.88 M stSTX; total wstx vault debt is
  only ≈18 USDA. USDA oracle quote: 0.943879 (USDA trades ≈5.6 % below peg).
- **stability pool (pool-liq-v1-2)**: USDA balance 1,622 µ (0.001622 USDA),
  fragments-total 6.886e28, fragments-per-token 4.245e25. It is effectively empty.
- Fee pool holds ≈1,289 USDA (DAO-owner-only withdraw — verified).

Consequence: `liquidate-vault` → `pool-liq.burn-usda` needs the pool to hold the vault's
debt and it holds 0.0016 USDA, so **no vault can be liquidated today**, whichever vault
becomes under-collateralised. Redemption still works (it burns the redeemer's own USDA),
so a below-peg USDA can exit through `redeem-vault` at the 1 % fee instead. This is an
operational state of an under-funded stability pool, not a code defect, and the repo's
v1-3 (`MIN_POOL_USDA = 10,000 USDA` guard in `burn-usda`) is the team's own acknowledgement
of the dust-drain/rounding edge that the live v1-2 lacks. Repository v1-3 is **not**
deployed (DAO qualified name still resolves to pool-liq-v1-2), so that diff is a known,
unfixed-in-production issue, but its impact is a staker-claim DoS at the last USD of the
pool — not theft — and it is already written in their public repo. Not bounty material.

## 2. Hypotheses closed this pass

**(a) Sorted list can be spliced with non-adjacent hints → orphaned (unliquidatable) vaults.**
Not true. `insert` ignores the caller's raw hint except as a starting point:
`find-position` calls `check-position`, and every candidate pair it accepts is
`(prev, get-next-owner(prev))`, i.e. an actual adjacent pair. The 10-hop walk can only
*miss* the true position (insert returns `ERR_WRONG_POSITION`, user retries), never accept
a pair that skips a vault. Their own test `vaults-sorted: wrong hint` asserts exactly this
(8-hint miss → err 960001). No orphaning primitive.

**(b) `redeem-vault` micro-payoff lets a redeemer take more collateral than the debt paid.**
Not true. `collateral-needed = collateral * payoff / collateral-value`, and
`collateral-value = collateral * price / decimals`, so collateral-needed is
`payoff / price` — exactly the payoff's worth of collateral, independent of the vault's
ratio. Then the fee is subtracted. Redemption can never return more than $1 of collateral
per $1 of USDA burned, so it is profitable only when USDA itself trades below `1 - fee`
(observed: USDA 0.944 vs 1 % fee — a real but by-design peg arbitrage of ≈5 %, capped by
the first vault's debt, ≈1 USDA on STX right now).

**(c) Fee redirection / replay in the oracle or USDA mint path.**
`usda-token.mint-for-dao/burn-for-dao` accept only `contract-caller = arkadiko-dao`;
`dao.mint-token/burn-token` accept only qualified names whose `can-mint/can-burn` flag is
true, and `set-contract-address` (the only writer of those flags) accepts only the
`governance` qualified name (`arkadiko-governance-v4-3`). `pool-fees.withdraw` is DAO-owner
only. Oracle `update-price-multi` requires ≥3 trusted signers, a <10-block-old message and
one-time signatures (replay map). No permissionless mint or fee-redirect path found.

## 3. Economics of the program (why we deprioritise)

Immunefi rates severity against funds at risk; this deployment's assets are ≈456 k USD of
stSTX collateral behind a 272 k USDA debt, plus ≈50 k USD of wstx/xBTC/sBTC collateral.
Program rules were not re-read this pass, so treat the payout ceiling as an estimate: even
at the programme's own 20 k–100 k Critical band, the funds actually reachable without the
DAO owner key are far below the supply-side headline numbers (USDA supply ≈528 k is mostly
backed by that single 272 k-debt vault). Against that ceiling the remaining review surface is
`pool-liq` share accounting (standard cumm-reward-per-fragment, floor-rounding dust only),
`migration-v1-3` (owner-only) and `governance-v4-3` (out of scope as governance). E26's
first pass plus this pass have covered every money path that can be reached without the
DAO owner key. **Conclusion: park Arkadiko as a low-effort watch** (new deployment or a
v1-3 DAO upgrade would reopen it) and keep the slot on AIBTC lead windows.

## Scripts
- `recon.mjs` — per-token first vault, ratio via `vaults-helpers.get-collateral-to-debt`, redemption fee.
- `prices.mjs` — oracle quotes for STX/stSTX/BTC/xBTC/sBTC/USDA/DIKO + token configs.
- `pool.mjs` — pool-liq fragments state and USDA balance.
- `qnames.mjs` — DAO qualified names for every protocol role.
- `recon-1213-0211.json` — raw output of the first run.
- `immunefi-noKYC-20261213.md` / `.json` — all 61 active KYC-free Immunefi programs, newest first
  (generated by `tools/immunefi_noKYC.py`, which parses the /bug-bounty/ RSC payload).
  Newest non-KYC launches to consider next: **Rysk Finance** (2026-12-03, $150k, Solidity on
  Ethereum + HyperEVM option stack), **Lido Lend** (2026-11-27, $2M), **Metric** (2026-11-10, $500k).
  All three need EVM/Solidity work (Foundry), and each is an established codebase with prior audits,
  so they are a slower lane than AIBTC lead windows.
