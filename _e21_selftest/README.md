# Presidio's "90% of BTC value in ~4 days" — re-run on today's chain

**Bounty:** AIBTC `mxctg7dh2b7aa5f44ddf` — Re-check Presidio's "90% of BTC value in ~4 days" migration estimate (Pathways case `migration`).

**Pathways Lead:** `lead_0SELFTEST0000000000000000` — case `migration`, handle `wild-gate`, signer `bc1qscjv4vdu0d4fv9z753ghu6mjv2mjtq4f9hfsmg`.
Check it at `https://pathwaysbtc.com/api/leads/lead_0SELFTEST0000000000000000`.

**Measured at:** 2026-12-11T19:33:21Z (UTC). Reproduce everything with `python3 mxcalc.py` after `python3 measure.py` (both in this folder; `anchors.json` holds the raw readings from this run).

---

## Verdict, honestly

Presidio's ~4-day figure is **reproducible** and survives a re-run on today's chain. What does not survive is the framing that the job ends there:

1. **The first leg is ~5.2 days, not ~4, at a 25% lane** — because today's chain is producing 124 blocks per day (measured over 144 blocks), 14% below the nominal 144 that Presidio's figure assumes.
2. **The second leg is longer than the first.** Spending the 5,267,653 outputs you just migrated costs 230 WU per spend if the destination is a plain Taproot output but 818–6,047 WU if it is a real post-quantum P2MR output: 8.69 days (stateful SHRINCS), 51.9 days (that tree's last leaf), 64.2 days (stateless) at 100% of block space. Quantum safety at rest is a permanent ~3.5× capacity tax on every future spend of the migrated supply.
3. **Half the UTXO set cannot pay for its own migration.** 49.12% of the set is under 1,000 sats — 79.9M outputs holding at most 799 BTC (0.0040% of supply) — and a single-input move costs 339 sats at today's 2 sat/vB economy rate (1,017 sats at the 6 sat/vB fastest rate). Those coins are stranded by fee economics, not block space, so no capacity plan reaches them.
4. **1.72M BTC of P2PK is already thief-ready at rest**, so the value bucket labelled "90% migratable" is not uniformly rescuable by capacity at all.

## a. Today's UTXO set — and what the public data does not contain

| item | value | source |
|---|---|---|
| chain tip | block **979,715**, 2026-12-11 19:20:43Z | mempool.space `/api/blocks/tip/height`, `/api/block/{hash}` |
| UTXO count today | **162,652,733** (30-day range 162.64M–164.55M, i.e. shrinking) | blockchain.info `utxo-count` hourly, last point 2026-12-09 06:14Z |
| value buckets | **956,830 outputs = 90%** of value; **5,267,653 = 97.75%** (3.04% of the set) | Presidio report Table 3, from the May 18 2025 mempool.space snapshot, block 892,385, 173.19M UTXOs |
| exposed keys inside the migrating bucket | P2PK alone = **8.70% of value = 1.75M BTC** (Presidio's legacy section: 1.72M BTC, "presumed lost"); every unspent P2TR output is key-visible too, and no public count of them exists | Presidio Tables 1 and "Legacy Coin Policy" |

**No today-dated distribution is downloadable.** mempool.space's UTXO-set report is a client-side app: `/utxo-set-report.json` and `/graphs/utxo-set-report.json` both return the same 3,115-byte HTML shell, `/api/v1/utxo-set-report` is 404, and `research.mempool.space` no longer resolves. So the honest answer to "how many outputs hold 90%/98% today, and how many of those have keys on chain" is: the value shape is only public as of May 2025, today's total count is, and today's per-bucket or per-script-type counts are **not** — we hold the snapshot's shape and say so rather than inventing a number. Presidio itself flags the 90% count as a linear interpolation inside the 1–5 BTC bucket, "mildly optimistic".

## b. Destination: BIP-360 P2MR, and what spending it later costs

A P2MR output is `OP_2 <32-byte merkle root>` = 34-byte script, 43-byte output = **172 WU** — identical to a Taproot output, so the *migration* weight is unchanged from Presidio's model. The cost appears on the *next* spend (1-in-2-out, measured on this machine's `shrincs-rs` build at commit `e4b37e8`; non-witness input 41 B = 164 WU; witness = signature + 40 B leaf script + 66 B control block):

| later spend of a P2MR output | signature | weight | vsize | vs Taproot |
|---|---|---|---|---|
| Taproot key-path (baseline) | Schnorr 64 B | 230 WU | 58 vB | 1.0× |
| P2MR + SHRINCS **stateful** | 548 B | 818 WU | 204 vB | 3.5× |
| P2MR + that tree's **last leaf** | 4,619 B | 4,889 WU | 1,222 vB | 21× |
| P2MR + SHRINCS **stateless** | 5,777 B | 6,047 WU | 1,512 vB | 26× |

## c. Days for 90% and 98%, at 25% and 100% of block space, with and without batching

Constants: usable weight **3,999,100 WU** per block; value-weighted input **464.1 WU** (Presidio's Table 1 shares × weights) + **212 WU** fixed overhead = **676 WU** (169 vB) per one-in-one-out move; 5,915 moves per full block. Batching k=100 costs 468 WU per move — only **1.45×** better, because each input still spends an old key; only the fixed overhead and the destination are shared.

| bucket | share of block space | no batching | 100-input batching |
|---|---|---|---|
| 956,830 outputs (90% of value) | 25% | **5.22 d** (647 blocks) | 3.61 d |
| 956,830 outputs | 100% | 1.30 d | 0.90 d |
| 5,267,653 outputs (97.75%) | 25% | **28.7 d** | 19.9 d |
| 5,267,653 outputs | 100% | 7.18 d | 4.97 d |

At the nominal 144 blocks/day instead of today's 124, the 25% figures are 4.44 d and 24.7 d — i.e. Presidio's 4.4 d is right about its own assumption and 18% light about today's chain.

**Second leg**, for the same 5,267,653 outputs at 100% of block space (×4 at a 25% lane): P2TR 2.44 d; stateful P2MR **8.69 d**; last leaf 51.9 d; stateless 64.2 d.

## d. What the value-weighted view hides

| hidden tail | count | time at 100% | time at 25% | batched, 25% |
|---|---|---|---|---|
| outputs after the 97.75% bucket (≈2.25% of value) | **157,385,080** | 214.5 d | **858.1 d (2.35 y)** | 594 d |
| outputs under 1,000 sats (49.12% of the set) | **79,895,022** (≤799 BTC = 0.0040% of supply) | cannot pay its own fee | — | — |

Fee affordability at today's mempool (6 sat/vB fastest, 5 half-hour, 4 hour, 2 economy, 1 minimum):

| rate | unbatched move (169 vB) | 100-input batch (117 vB) |
|---|---|---|
| 2 sat/vB | **339 sats** | 234 sats |
| 6 sat/vB | **1,017 sats** | 702 sats |

Half the set is stranded by economics, not block space. Any plan promising "98% of value in three weeks" leaves those outputs behind permanently, and reaching them needs a subsidy or a consensus carve-out — a legacy-policy decision, not a capacity one.

## What argues against this

- The bucket counts are 19 months stale; if consolidation since then shrank the head faster than the tail, the day figures move by tens of percent. The set did shrink ~4% year-on-year, which cuts the other way (fewer head outputs → faster).
- 124 blocks/day is one week of a variable series.
- The 464 WU value-weighted input assumes the April 2025 script mix; a custodian-heavy migration shifts weight toward P2WSH/multisig and raises the per-move cost.
- Fee rates are today's and vary hourly; the dust conclusion holds at any rate above ~1 sat/vB for outputs under 234 sats, and at 2 sat/vB for outputs under 339 sats.

## Sources

- Presidio Bitcoin, *Bitcoin's Quantum Readiness: Exposure, Mitigations, and Upgrade Paths* (Apr 2026), Tables 1–3 and "Legacy Coin Policy": https://github.com/presidiobtc/bitcoin-quantum
- BIP-360 (Pay-to-Merkle-Root output, control block `1+32m`): https://github.com/bitcoin/bips/blob/master/bip-0360.mediawiki
- SHRINCS draft BIP (548 B stateful, 4,619 B last leaf, 5,777 B stateless): https://github.com/SHRINCS/shrincs-bip
- Chain tip and 144-block timestamps: https://mempool.space/api/v1/blocks · fees: https://mempool.space/api/v1/fees/recommended
- UTXO count series: https://api.blockchain.info/charts/utxo-count (hourly)
- mempool.space UTXO-set report (client-side only, no data endpoint): https://mempool.space/utxo-set-report

## Files

- `mxcalc.py` — every number in this report, recomputed from `anchors.json`
- `measure.py` — live measurement of the anchors (tip, 144-block window, fees, UTXO count, supply)
- `anchors.json` — the readings of this run
