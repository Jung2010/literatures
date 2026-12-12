# Metric OMM — Immunefi first look (E27, 12-13 02:4x–03:0x KST)

Program `metric` on Immunefi — **KYC not required**, launches 2026-11-10, scope extended 2026-12-11
with "Authority contracts and authorized contract helpers for Metric OMM".

Rewards (Primacy of Impact): **Critical $50,000 – $500,000** (20 % of funds directly affected, min
$50k), High $10k – $50k, Medium $2.5k – $10k, **Low $1,000 flat**. This is the largest non-KYC
ceiling we have found (cf. Arkadiko $20k–100k, Hermetica $100k).

Named in-scope impacts that matter most (they are unusually specific, i.e. testable):
- *An oracle accepts a price update without a valid Pyth or Chainlink signature, or a compressed-feed
  push from an unauthorized pusher* (Critical)
- Direct theft of user funds / permanent freezing / protocol insolvency (Critical)
- Bypassing the admin fee caps or the price-provider timelock (High)
- Swap on a Metric anchored price-provider pool executes outside the band or beyond its staleness
  limit (High)
- Unauthorized use of protocol roles (factory owner, oracle ADMIN_ROLE, propAMM adapter admin) (High)

Explicitly out of scope: oracle data correctness/freshness ("assumed correct and fresh"), trusted-role
misuse (factory owner, oracle admin, factory admins), pool admins within their bounds, third-party
code/extensions, and pools created with malicious parameters. So the only oracle issue we can win is a
**signature/authorization** hole, not a stale-price issue.

## Source (public repos, cloned read-only into upstream-*/ which is gitignored)

- `github.com/Metricxyz/pool-contracts` (pushed 2026-10-30): MetricOmmPool 1,074 · Factory 887 ·
  SwapMath 821 · LiquidityLib 323 · PoolStateLibrary 322 · ExtensionCalling 227 · Packed 148 …
- `github.com/Metricxyz/oracle-contracts` (pushed 2026-12-09): AnchoredPriceProvider 641 ·
  CompressedOracle 438 · AnchoredProviderFactory 373 · LazerConsumer 360 · PythCompressedOracle 343 ·
  OracleBase 329 · ChainlinkOracle 329 · PackedEvmLib 301 · MultiplierOracle 275 · PriceProvider 274 …
- Both repos ship large Foundry test suites (swap math, price-limit invariants, compressed-oracle
  edges, pyth payload packing), which suggests prior formal review — expect a hard target.

## What was checked tonight

- **LazerConsumer (Pyth Lazer push path)**: trust anchor is the official
  `pythLazer.verifyUpdate{value: 1 wei}(payload)`; the parser then enforces magic, exact feed count and
  order, an exact property set (mask equality), and per-feed FeedUpdateTimestamp freshness. Non-newer
  or invalid feeds are skipped without storage writes, so a relayer cannot repackage a signed packet
  to drop an offender. No authorization hole seen; the 1 wei verification fee is a documented
  redeploy-on-fee-change trade-off (push DoS only if Pyth raises its fee).
- **CompressedOracle (delegated pushers)**: `allowPushers` requires an EIP-191 signature over
  `(chainid, oracle, deadline, pusher, creator)` and a strictly increasing per-(pusher, creator)
  deadline (OpenZeppelin `ECDSA.recover`, so low-s is enforced), which blocks replay after
  `revokePusher`. Self-remapping is rejected. Looks deliberate and correct.
- **Factory fee caps / timelock**: `setPoolAdminFees` bounds both admin fees by the owner-set caps;
  `proposePoolPriceProvider` stamps `executeAfter = now + priceProviderTimelock` and
  `executePoolPriceProviderUpdate` rejects `block.timestamp < executeAfter`; immutable providers
  cannot be replaced. `collectTokens`/`collectEth` are owner-only (trusted role, out of scope).

## Swap path: what was checked (12-13 03:1x)

- `MetricOmmPool.swap` fetches a **fresh** `getQuote()` (bid/ask/reference) from the resolved price
  provider on every call, validates `bid < ask`, `ref in [bid, ask]` and the bid/ask asymmetry relation,
  and reverts with `PriceProviderFailed` if the provider reverts — so a stale or out-of-band APP quote
  halts the swap (the named High) as long as the provider itself reverts, which `AnchoredPriceProvider`
  does (staleness errors, band clamps are explicit and documented).
- Settlement is flash-style: output token is paid to the recipient *before* the
  `metricOmmSwapCallback`, then the pool requires its input balance to have grown by at least the input
  delta (`balanceBefore + delta <= balanceAfter`). A donation can only *help* the swapper, never the pool.
- `MetricReentrancyGuardTransient` records any active action and `_nonReentrantBefore` reverts if **any**
  guarded action is on the stack (not just the same id), so a swap callback cannot re-enter
  add/removeLiquidity, collectFees or the setters. Views stay callable by design (`inSwap` is meant for
  extensions). `setPause` is factory-only and unguarded (trusted).
- Remaining unknown: `SwapMath.sol` (821 lines) bin-by-bin math and the extension hooks
  (`ExtensionCalling.sol`) — that is where a real numeric/dust bug would live, and it needs the Foundry
  harness (`work/forge` exists) rather than reading.

## Next steps (for the next E slot)

1. Pool swap path: prove or disprove "executes outside the band or beyond staleness" — read
   `MetricOmmPool.swap` + `PriceProvider`/`AnchoredPriceProvider.getPrice` and the staleness/band
   checks, then attack the ordering around `setPriceProvider`/`setBinAdditionalFees`.
2. The 2026-12-11 addition ("Authority contracts and authorized contract helpers") — find the repo or
   addresses from the scope page and review the role helpers (named High: unauthorized role use).
3. `SwapMath.sol` (821 lines, bin maths) is the deepest logic; their tests cover rounding, reciprocal
   precision and max-position PoCs, so start from the *untested* boundary cases rather than the middle.
4. Foundry is available in this workspace (`work/forge`); a fork test is possible if needed.
