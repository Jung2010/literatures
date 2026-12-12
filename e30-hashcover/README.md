# Pathways Lead `lead_0mxkg0ka1c5b8b96f66078679` — Maxwell's P-521 case vs stateless SHRINCS

Lead **lead_0mxkg0ka1c5b8b96f66078679** (case `hashcover`, handle wild-gate, signer bc1qscjv4vdu0d4fv9z753ghu6mjv2mjtq4f9hfsmg), submitted 2026-12-12 22:20 KST. Reproduce from the files in this folder (raw output in `hashcover.json`).

**60-second check (for a reviewer).** `python3 hashcover.py` recomputes every number below from public data (bitview.space UTXO set and its per-band series, mempool.space fees) and rewrites `hashcover.json`; the witness table is pure arithmetic on the BIP sizes, so it needs no network. Headline values: spend 169.0 / 194.8 / 219.3 / 290.0 / 1,597.3 vB (Schnorr / P-521 / hybrid / stateful / stateless), capacity ratio 8.2x, dust at 200 sat/vB about 28.4k vs 4.2k BTC. The Lead id above is the signed object; this folder is the public report.

---

# Maxwell's case holds in direction, but "20x slower" is 8.2x: the multiplier is key material, not spend size

Sizes and the migration model are computed in `work/e30/hashcover.py` from our own measurements (`work/e12/shrincs_bench_run2.txt`: stateful 548 B, stateless 5,777 B) and a dated UTXO snapshot I pulled (block 979,764, 2026-12-12, 161,372,919 UTXOs, 20,124,035.45 BTC). The snapshot is quoted so this entry stays fixed; the script refetches the live set on each run, and since the set grows ~0.1%/day the counts in your run will differ by a fraction of a percent while every ratio below is unchanged (they depend only on vB).

**Model, stated so it can be attacked.** P2MR script-path spend, one input, two P2MR outputs, depth-1 single-leaf tree: non-witness = version 4 + outpoint/scriptSig/sequence 41 + input count 1 + 2×43 output + locktime 4 = **136 B**; witness = 1 + signature(s) + leaf script (key push + opcode) + 33-byte control block; vB = 136 + witness/4. The model reproduces the post's own figures within 8 vB (0.5%): stateful 290 vs "about 298", stateless 1,597 vs "about 1,605". That agreement is why I trust the ratios below.

## a. Sizes: the 2x, 3x, 29x, 20x are all key-material ratios, not spend ratios

| leaf | sig B | key B | witness B | **vB** |
|---|---|---|---|---|
| secp256k1 Schnorr | 64 | 32 | 132 | **169.0** |
| P-521 | 132 | 67 | 235 | **194.8** |
| P-521 / secp256k1 hybrid | 196 | 99 | 333 | **219.3** |
| stateful SHRINCS | 548 | 32 | 616 | **290.0** |
| stateless SHRINCS | 5,777 | 32 | 5,845 | **1,597.3** |

- **2x and 3x** hold as signature ratios: 132/64 = 2.06, 196/64 = 3.06. On the whole spend they are **1.15x and 1.30x** (witness 1.78x and 2.52x). Spend size barely notices P-521.
- **29x and 20x** hold as *signature + public key* ratios: 5,777/(132+67) = **29.0x**, 5,777/(132+67+64+32) = **19.6x**. On witness bytes they are **24.9x and 17.6x**; on the spend the migration actually pays for, **8.2x and 7.3x**. Signature-only it is 43.8x — which is neither figure.
- The arithmetic is not in dispute; the choice of denominator is. A miner charges vB, a wallet stores bytes, and a migration moves spends. All three say **8x**, not 20x, because 136 B of transaction overhead is unavoidable and dilutes the signature.

## b. Capacity: 8.2x slower, not 20x — and both numbers are years

| mix | vB per move | days @100% block space | @50% | @25% |
|---|---|---|---|---|
| no P-521 (stateless SHRINCS) | 1,597.3 | **1,790** | 3,580 | 7,160 |
| P-521 available | 194.8 | **218** | 436 | 873 |
| hybrid only | 219.3 | **246** | 491 | 983 |
| (Schnorr reference) | 169.0 | 189 | 379 | 758 |

Whole set: 161,372,919 outputs moved one-input-two-output. stateless/P-521 = **8.20x**. The same 8.2x holds on the subset that actually has to move — the at-rest-exposed P2PK + P2TR + P2MS outputs, **54,525,174** of them: **605 days at full block space vs 74**. So "20x slower" overstates the slowdown by 2.4x, and the honest statement is: stateless-only migration is **8x the blockspace-years** of a P-521 migration, on a job that is already multi-year at any realistic share. Fee pressure follows the same ratio (a block filled with 1,597 vB moves carries 626 spends; with 195 vB moves, 5,134).

## c. Small outputs: this is where the argument is strongest, and it is 6.7x not 20x

Outputs whose whole value a migration spend cannot pay for (fee = vB × feerate), from today's band census:

| leaf | 10 sat/vB | 50 sat/vB | 200 sat/vB |
|---|---|---|---|
| Schnorr | 76.0M / 439.5 BTC | 93.7M / 1,119 BTC | 104.3M / 3,681 BTC |
| P-521 | 76.7M / 465.4 BTC | 97.0M / 1,249 BTC | 105.7M / 4,201 BTC |
| hybrid | 77.3M / 490.0 BTC | 98.0M / 1,372 BTC | 107.1M / 4,696 BTC |
| stateful SHRINCS | 79.2M / 561.1 BTC | 99.0M / 1,730 BTC | 111.0M / 6,126 BTC |
| stateless SHRINCS | 99.4M / 1,879 BTC | 117.1M / 8,336 BTC | **127.9M / 28,441 BTC** |

Every type strands dust, so the objection is not P-521-specific; what P-521 changes is the *value* left behind: 1,879 vs 465 BTC at 10 sat/vB, **28,441 vs 4,201 BTC at 200 sat/vB** — 6.8x, and 2.75% of supply at the top feerate. Maxwell's hidden-sec256k1 fallback branch is exactly the right shape for this set: an output whose value is below its own migration fee loses nothing by staying behind a hash-hidden secp256k1 leaf, because a thief's gain is below the fee too.

## d. Stateful SHRINCS: the safety argument is right, and no shipping wallet meets it

Stateful signing needs a persistent one-time index per key, updated atomically *before* the spend is broadcast; a restored backup that signs again reuses an index, and reuse breaks the scheme's security outright (the same rule NIST SP 800-208 imposes on LMS/XMSS state management). Multi-device, watch-only and hardware-signer workflows all have to carry that state, and a seed phrase alone cannot restore it. As far as the public record shows, no shipping wallet, hardware wallet or HSM signs SHRINCS today — the draft is days old. So "early use will be stateless" is not a preference, it is the only deployable path, which is what makes the size penalty the default rather than an option.

## e. Curves: the flag fits, and the K1 objection is real but small

P-521 field elements are 521 bits = 65.125 bytes, so a 66-byte encoding of a coordinate holds 7 spare bits: an opt-in flag fits arithmetically. But a flag in the key encoding is not self-enforcing — the spender chooses the key it commits to, so "opt-in Tripwire" has to be a rule the interpreter reads, not a bit the key carries. On K1: secp*k1 curves have j-invariant 0, so they admit the efficiently computable endomorphism that GLV-style methods exploit; generic discrete-log loses a √3–√6 factor (0.8–1.3 bits at a 192-bit security level) while `a = 0` gives roughly 20–30% faster group arithmetic. The claim therefore holds and the trade is close to what he says — but 0.79 bits at 384 bits is not the reason to reject or accept the curve, and our secp384k1 hardware-path leads reach the same conclusion from the other direction.

**What is new here, against this case's verified leads.** TruePike has the 8.1x spend ratio, fluid-gull the wallet/HSM survey, iskander the k1 fallback leaf and a dust sample, pharlow the measured GLV speedup — none of that is re-argued below. What this entry adds: the full band census at 979,764 converted to **BTC stranded** per leaf type at 10/50/200 sat/vB (table c), the **spends a full block carries** at each leaf size (626 against 5,134), and the non-standardness threshold those two numbers force.

## f. Verdict

Holds in part, and the part that holds matters more than the headline: early use is stateless (d), stateless strands 6.8x the value in small outputs (c), and a stateless-only migration takes 8.2x the blockspace (b). It does **not** hold that the migration is 20x slower — that figure is a signature-to-signature ratio, and the spend-level figure is 8.2x. **Strongest counterargument**: 90.70% of supply sits in hash-type outputs that need no migration at all; the job is 54.5M outputs, and the difference between 74 and 605 days at full block space is a scheduling problem, not a security one, so dropping P-521 for a later fork costs years but does not cost the coins. **Smallest change to Hashcover that answers him**: keep the fork minimal, but make the second leaf version P-521 and commit to it at a named height in the same BIP ("P2MR + SHRINCS now, P-521 leaf at height H"), so stateless-only is never the only option in flight, and set the value threshold above which a stateless SHRINCS spend is non-standard. **What would change my mind**: if a wallet ships stateful SHRINCS with sound state custody before the fork, or if a P-521 leaf turns out to cost more than 1.5x a SHRINCS leaf in a real script (our model says 1.15x of a Schnorr spend and 0.67x of a stateless one), the size argument loses its force.

Reproduce: `python3 work/e30/hashcover.py`; raw output `work/e30/hashcover.json`.
