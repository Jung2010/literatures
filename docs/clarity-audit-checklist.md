# Clarity audit checklist (E-slot, distilled from Arkadiko + Hermetica, 12-13)

Use this before reading a Stacks contract line by line. It is ordered by "what actually paid off /
what wasted time" in our two passes, and every item names the concrete pattern to grep for.

## 0. Get the real scope and the real state first
- Resolve every scope entry to a live contract: Hiro `/v2/contracts/source/{p}/{n}` +
  `/v2/contracts/call-read` for getters. Immunefi links often point at deployment txids, not addresses.
- Read the config *values*, not just the code: fees, caps, cooldowns, decimals, oracle prices,
  pause flags, balances. A bug that needs a non-live parameter is not a payout.
- Measure funds at risk before investing: token balances of every contract, plus where the strategy
  keeps its assets (a "reserve" showing 0 sBTC may have lent everything to a third protocol).
- Diff the deployed contract against the project's public repo. A repo-only guard (e.g. Arkadiko's
  `MIN_POOL_USDA`) tells you what they already know; a deployed-only change tells you where to look.

## 1. Authorization table (highest yield per minute)
For every `define-public`, write down who can call it and prove it:
- `contract-caller` vs `tx-sender`: `(is-eq contract-caller user)` is not the same as tx-based auth.
  Grep both. A function that only checks `contract-caller` is callable by anyone calling directly.
- `is-standard` checks only stop testnet-format principals; they are not auth.
- Read-only guard functions (`check-is-owner`, `check-is-protocol`) return `(ok bool)`; a caller that
  forgets `try!`/`unwrap!` silently ignores the failure. Grep for guard calls used bare.
- Confirm functions: in both protocols the *confirm* half of a timelocked request was permissionless
  (owner-gated request + elapsed timelock only). Low severity, but check whether the *request* half is
  really gated; if a request can be created by anyone, the confirm hole becomes critical.
- Batch variants (`*-many`) usually skip per-item re-checks: compare each batch loop against the single
  version and confirm the same asserts run.
- `as-contract` changes `tx-sender` for nested calls: verify each token transfer's `sender` argument
  matches what the token actually requires (SIP-010 `tx-sender` vs custom `contract-caller` rules).

## 2. Token flow / accounting invariants
- Pick the tokens with real balances; for each, trace every path that moves it and check the
  authorization at the token level (e.g. `(or (is-eq tx-sender sender) (is-eq contract-caller sender))`
  lets any contract move its own balance — fine — but also lets a *protocol* contract pay from its own
  pool if the caller controls the `sender` argument).
- Net-asset variables vs actual balances: find every writer of the book value and check each write
  against a real transfer in the same transaction. A missing write is either stuck dust or free money.
- Share/claim systems: for each of deposit / request / fund / redeem / cancel, write the state
  transition and check (a) shares are escrowed before the claim exists, (b) only one of
  fund/cancel can happen, (c) redeem deletes the claim, (d) the price used is the one at funding, and
  (e) the gross is removed from total-assets exactly when it leaves the pool.
- Rounding: decide which side every division favours. Floor on user payout and floor on share mint is
  safe; a floor on the *pool's* receive or a ceil on the user's payout is a leak.
- Donations: if the price is a variable rather than `balanceOf`, direct token transfers cannot move it —
  confirm that, because it removes a whole class of attacks.

## 3. Oracle / external calls
- A quote path that `try/catch`es the provider must revert on failure, not fall back to a cached value.
- Check staleness/band enforcement lives in the provider and is *called* on every path that can move
  funds (swap, simulate, liquidation, margin check).
- Trait parameters are user-supplied: verify the code checks `contract-of x` against a registry
  (`get-qualified-name-by-name`, `is-provider`, allow-list) before calling into it.

## 4. Known-safe patterns (do not re-report)
- `unwrap-panic` on a getter that returns `(ok ...)` by construction: DoS at most, usually unreachable.
- Permissionless "sweep to the protocol's own address" (Hermetica `fee-collector.withdraw`).
- Permissionless funding of a matured redemption claim (Hermetica `fund-claim`).
- Integer overflow in Clarity: 128-bit ints abort on overflow, so it is a DoS, not theft.
- Stable pools that cannot liquidate because the stability pool is empty: operational, not code.

## 5. Effort ceiling
Two 2021-style audited protocols (Arkadiko, Hermetica) yielded only Low/Info in ~2 h each. Once the
authorization table and the accounting invariants are covered, the marginal hour buys little — switch
to the next program instead of re-reading the same math.
