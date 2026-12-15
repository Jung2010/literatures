# Presidio's "90% of BTC value in ~4 days" — re-run on today's chain

**Bounty:** AIBTC `mxctg7dh2b7aa5f44ddf` — Re-check Presidio's "90% of BTC value in ~4 days" migration estimate (Pathways case `migration`).

**Pathways Lead:** `lead_0mxket8xm9c4bfad5d90cdea3` — case `migration`, handle `wild-gate`, signer `bc1qscjv4vdu0d4fv9z753ghu6mjv2mjtq4f9hfsmg`.
Check it at `https://pathwaysbtc.com/api/leads/lead_0mxket8xm9c4bfad5d90cdea3`.

**60-second check (for a reviewer).** (1) `python3 bands.py` — prints the value bands at the live tip and the two cuts (at block 979,753, the run this report is dated to, they were 949,683 outputs and 7,107,010; the set grows about 0.1% a day, so a later run prints a count a few hundred higher or lower while every day figure below stays put, because those depend only on vB); (2) `python3 exposure.py` — P2PK 44,598 outputs / 1,694,219 BTC and the per-type counts; (3) `python3 mxcalc.py` — every derived number below (days at 25%/100%, batching, second leg, dust fees) recomputed from `anchors.json` and those counts. If any number here disagrees with those three scripts, the scripts are right.

**Measured at:** 2026-12-12T04:54:53Z (UTC). Reproduce everything with `python3 mxcalc.py` after `python3 measure.py` (block production, fees, tip), `python3 bands.py` (today's value bands) and `python3 exposure.py` (per-type counts); `anchors.json` holds the raw readings from this run.

---

## Verdict, honestly

Presidio's ~4-day figure is **reproducible** and survives a re-run on today's chain: their output counts match ours within 1% on data dated today. What does not survive is the framing that the job ends there:

1. **The first leg is ~5.2 days, not ~4, at a 25% lane** — because today's chain is producing 124 blocks per day (measured over 144 blocks), 14% below the nominal 144 that Presidio's figure assumes. At nominal tempo our figure becomes 4.46 days.
2. **The second leg is longer than the first.** Spending the 7.11M outputs you just migrated costs 230 WU per spend if the destination is a plain Taproot output but 818–6,047 WU if it is a real post-quantum P2MR output: 3.30 days (Taproot), 11.72 days (stateful SHRINCS), 70.07 days (that tree's last leaf), 86.66 days (stateless) at 100% of block space. Quantum safety at rest is a permanent ~3.5× capacity tax on every future spend of the migrated supply.
3. **The dust floor cannot pay for its own migration.** 74.23M outputs below 1,000 sats hold 370 BTC (0.0018% of supply), an average of 499 sats each — and a single-input move (170 vB) costs 340 sats at today's 2 sat/vB economy rate (1,020 sats at the 6 sat/vB fastest rate). Those coins are stranded by fee economics, not block space, so no capacity plan reaches them.
4. **1,694,219 BTC of P2PK is already thief-ready at rest** (8.42% of supply in 44,598 outputs whose keys are on chain), so the value bucket labelled "90% migratable" is not uniformly rescuable by capacity at all.

## What is new against the earlier re-runs

`lead_0mxcu60jbc1dff1e2e659d8b6` (SlyMarin, verified) re-ran Presidio's Table 3 on the block-975,019 census; several later re-runs followed. This one adds three things the bounty asked for and earlier runs did not have: (1) a **today-dated** band census (block 979,753, height-indexed series) instead of the May 2025 snapshot, (2) the **second leg** — what spending the migrated bucket costs with a real PQ destination — priced in the same units as the move, and (3) the **exposed-key floor (1,694,219 BTC) and the dust floor (74,227,750 outputs) counted**, not assumed.

## a. Today's UTXO set, measured

| item | value | source |
|---|---|---|
| set | block **979,753**, 2026-12-12, hash `000000000000000000005c4dfb9153caa6e174729c1fd58143a8063b8a6f3e77` | bitview.space `/api/utxo-set` |
| size | **161,391,593 UTXOs**, 20,123,897.946 BTC | same |
| 90% of value | **949,683 outputs**, inside the 1–10 BTC band (bound 163,287–1,076,697) | value-band series, below |
| 98% of value | **7,107,010 outputs**, inside the 0.01–0.1 BTC band (bound 5,230,886–17,152,125) | same |
| keys already on chain | **P2PK: 44,598 outputs / 1,694,219 BTC = 8.42% of supply**; P2TR 176,102 BTC, P2WPKH 9,145,454 BTC, P2SH 3,051,039 BTC, P2WSH 1,808,492 BTC, P2MS 67 BTC | per-type series |

**Value bands at block 979,753** (counts and supply per band, `bands.py` output):

| band | outputs | BTC | share of supply |
|---|---|---|---|
| >100k BTC | 1 | 130,010.08 | 0.65% |
| 10k–100k BTC | 80 | 1,992,396.35 | 9.90% |
| 1k–10k BTC | 1,768 | 3,887,157.60 | 19.32% |
| 100–1k BTC | 20,222 | 5,567,602.77 | 27.67% |
| 10–100 BTC | 141,238 | 4,581,423.66 | 22.77% |
| 1–10 BTC | 913,410 | 2,269,080.14 | 11.28% |
| 0.1–1 BTC | 4,154,801 | 1,235,107.17 | 6.14% |
| 0.01–0.1 BTC | 11,920,265 | 377,381.50 | 1.88% |
| 1,000–10,000 sats | 21,501,169 | 74,099.64 | 0.37% |
| below 1,000 sats | 74,227,750 | 370.12 | 0.0018% |

Cumulative from the top: 0.65% / 10.55% / 29.87% / 57.53% / 80.29% / 91.57% at >100k / 10k / 1k / 100 / 10 / 1 BTC. So the 90% cut falls inside 1–10 BTC (86.09% of that band at its mean → 163,287 + 786,177 = 949,683 outputs), and the 98% cut inside 0.01–0.1 BTC (5,230,886 outputs above hold 97.70%, 15.75% of the band's 11,920,265 → 98% = 7,107,010). Presidio's 956,830 for 90% and "≈5.3M for 97.75%" sit inside those brackets (ours: 949,683 and 5,230,886 at 97.70%).

## b. Destination: BIP-360 P2MR, and what spending it later costs

A P2MR output is `OP_2 <32-byte merkle root>` = 34-byte script, 43-byte output = **172 WU** — identical to a Taproot output, so the *migration* weight is unchanged from Presidio's model. The cost appears on the *next* spend (1-in-2-out, measured on this machine's `shrincs-rs` build at commit `e4b37e8`; non-witness input 41 B = 164 WU; witness = signature + 40 B leaf script + 66 B control block):

| later spend of a P2MR output | signature | weight | vsize | vs Taproot |
|---|---|---|---|---|
| Taproot key-path (baseline) | Schnorr 64 B | 230 WU | 58 vB | 1.0× |
| P2MR + SHRINCS **stateful** | 548 B | 818 WU | 205 vB | 3.5× |
| P2MR + that tree's **255th spend (last leaf)** | 4,619 B | 4,889 WU | 1,223 vB | 21× |
| P2MR + SHRINCS **stateless** | 5,777 B | 6,047 WU | 1,512 vB | 26× |

## c. Days for 90% and 98%, at 25% and 100% of block space, with and without batching

Constants: usable weight **3,999,100 WU** per block; value-weighted input **464.1 WU** (Presidio's Table 1 shares × weights) + **212 WU** fixed overhead = **676 WU** (169 vB) per one-in-one-out move; 5,915 moves per full block; **124.0 blocks/day** measured over the last 144 blocks (696.6 s mean interval). Batching k=100 costs 468 WU per move — only **1.45×** better, because each input still spends an old key; only the fixed overhead and the destination are shared.

| bucket | 25%, no batching | 25%, 100-input batching | 100%, no batching | 100%, batched |
|---|---|---|---|---|
| **949,683 outputs (90% of value)** | **5.18 d** | 3.58 d | 1.29 d | 0.90 d |
| **7,107,010 outputs (98% of value)** | **38.8 d** | 26.8 d | 9.69 d | 6.71 d |

At the nominal 144 blocks/day instead of today's 124, the 25% figures are 4.46 d and 33.4 d — i.e. Presidio's 4.4 d is right about its own assumption and 18% light about today's chain.

**Second leg**, for the same 7,107,010 outputs at 100% of block space (×4 at a 25% lane): P2TR 3.30 d; stateful P2MR **11.72 d**; 255th spend (last leaf) 70.07 d; stateless 86.66 d.

## d. What the value-weighted view hides

| hidden tail | count | value | time at 100% | time at 25% | batched, 25% |
|---|---|---|---|---|---|
| outputs after the 98% cut | **154,292,513** | 0.40M BTC (2.0%) | 210 d | **841 d (2.3 y)** | 582 d |
| outputs under 1,000 sats | **74,227,750** | 370.12 BTC (0.0018%), avg 499 sats | cannot pay its own fee | — | — |

Fee affordability at today's mempool (6 sat/vB fastest, 5 half-hour, 4 hour, 2 economy, 1 minimum):

| rate | unbatched move (170 vB) | 100-input batch (118 vB) |
|---|---|---|
| 2 sat/vB | **340 sats** (68% of the average dust output) | 236 sats |
| 6 sat/vB | **1,020 sats** (2.0× the average dust output) | 708 sats |

The dust floor is stranded by economics, not block space. Any plan promising "98% of value in three weeks" leaves those outputs behind permanently, and reaching them needs a subsidy or a consensus carve-out — a legacy-policy decision, not a capacity one.

## What argues against this

- **Band resolution is coarse.** The 90% and 98% cuts are interpolated inside a band at the band mean (Presidio's own method), so the true counts move with the value distribution inside those bands: 163,287–1,076,697 for 90%, 5,230,886–17,152,125 for 98%.
- 124 blocks/day is one week of a variable series; at nominal tempo the 25% figures become 4.46 d and 33.2 d.
- The 464 WU value-weighted input assumes the April 2025 script mix; a custodian-heavy migration shifts weight toward P2WSH/multisig and raises the per-move cost.
- Fee rates are today's and vary hourly; the dust conclusion holds at any rate above ~1 sat/vB for outputs under 236 sats, and at 2 sat/vB for outputs under 340 sats.
- The "public keys already on chain" figure is the P2PK slice (a floor): no public dump counts spent-revealed P2TR outputs individually, so the exposed total is larger than 1.69M BTC, not smaller.

## Sources

- Presidio Bitcoin, *Bitcoin's Quantum Readiness: Exposure, Mitigations, and Upgrade Paths* (Apr 2026), Tables 1–3 and "Legacy Coin Policy": https://github.com/presidiobtc/bitcoin-quantum
- BIP-360 (Pay-to-Merkle-Root output, control block `1+32m`): https://github.com/bitcoin/bips/blob/master/bip-0360.mediawiki
- SHRINCS draft BIP (548 B stateful, 4,619 B last leaf, 5,777 B stateless): https://github.com/SHRINCS/shrincs-bip
- UTXO-set snapshot at block 979,753: https://bitview.space/api/utxo-set
- Value bands and per-type counts, same height, e.g. https://bitview.space/api/series/amount_1_to_10_btc_utxo_count/height/latest and https://bitview.space/api/series/p2pk_supply/height/latest (same pattern for every band and type in `bands.py` / `exposure.py`)
- Chain tip and 144-block timestamps: https://mempool.space/api/v1/blocks · fees: https://mempool.space/api/v1/fees/recommended

## Files

- `mxcalc.py` — every derived number in this report, recomputed from `anchors.json` and the band table
- `bands.py` — value-band counts and supply at the tip height (bitview series)
- `exposure.py` — per-output-type counts and supply at the same height
- `measure.py` — live measurement of the chain anchors (tip, 144-block window, fees, supply)
- `anchors.json` — the readings of this run
---

## 5. Update, 2026-12-16 — the duration is not the exposure; the spend count is (verified Lead `lead_0mxml69co6e2c745164f97c84`)

Everything above measures Presidio's estimate in block space and days. That is the right unit for capacity, and the wrong unit for risk, because an on-spend attack does not need the migration to last, it needs one spend to be visible in the mempool.

Under the paper's own next-block model a 21 s primed fleet succeeds 96.6 % per spend; with one block of queueing, which Bitcoin does not guarantee against, the Erlang-2 figure is **99.9 %** (P_m = e^(−x)·Σ_{j<m} x^j/j!, x = t/T = 0.035 at T = 600 s). So:

- **The first leg is 7.11 M separate attack windows, not a 5.2-day event.** Making the migration 4 days instead of 5.2 changes nothing about any single window; it only changes how many windows overlap in a block.
- **Batching is the lever that reduces risk**, because one signature over many inputs is one exposure. This is why the per-spend cost table above (230 WU Taproot / 818–6,047 WU PQ) matters twice: cheap per-spend moves are the ones that multiply windows.
- **Private or direct-to-miner submission is a precondition, not an optimisation.** It is the only mitigation that removes the mempool window, and no part of Presidio's capacity arithmetic depends on it.
- The 1,694,219 BTC already thief-ready at rest is unaffected by any of this — it is exposed without a spend, which is why it appears as a floor in section 4 rather than as exposure during the migration.

Reviewer verdict on the Lead behind this: https://pathwaysbtc.com/leads/lead_0mxml69co6e2c745164f97c84/onspend-poisson-check (status **verified**). Reproduction: `entries/onspend-poisson/reproduce.mjs` in `simsue-labs/ext-e-clarity`.