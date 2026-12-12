**The claim in one line:** Maxwell's four ratios are *signature-plus-key byte* ratios and they reproduce almost exactly (2.07×, 3.07×, 29.27×, 19.75×), but the number that governs migration is the *spend* ratio, and there they are 1.15×, 1.30×, 8.14× and 7.23× — so "20 times slower" is 8.2× at a 25% lane, not 20×. The direction of his argument holds and is worth more than the multiplier: with stateless SHRINCS only, moving the 90%-of-value head takes **49.1 days** at a 25% lane; with 521r available, **6.0 days**.

**a. Sizes, single-key P2MR leaf, 1-in-2-out.** Model: BIP-141 weight = 4×base + witness; base 137 B (41 B input, two 34-byte P2MR outputs, version/counts/locktime) = 548 WU; P2MR script-path witness = item count + each element with its compact-size prefix + leaf script + control block `1+32m` (BIP-360), m = 1 so 65 B; key pushes minimal (67-byte compressed P-521, 32-byte x-only k1, 48-byte SHRINCS). P-521 signature 132 B (r‖s, 66+66); hybrid = both signatures, both keys, both must verify.

| spend | sig B | key B | sig+key | witness B | WU | **vB** |
|---|---|---|---|---|---|---|
| secp256k1 Schnorr (BIP-340) | 64 | 32 | 96 | 135 | 683 | **171** |
| P-521 | 132 | 67 | 199 | 238 | 786 | **197** |
| P-521/secp256k1 hybrid | 196 | 99 | 295 | 337 | 885 | **222** |
| SHRINCS stateful (first leaf) | 548 | 48 | 596 | 637 | 1,185 | **297** |
| SHRINCS stateless | 5,777 | 48 | 5,825 | 5,866 | 6,414 | **1,604** |

Ratios both ways: 521r/k1 **2.07×** by sig+key (his 2×, holds) but 1.15× by vB; hybrid/k1 **3.07×** (his 3×, holds) but 1.30×; stateless/521r **29.27×** (his 29×, holds) but 8.14×; stateless/hybrid **19.75×** (his 20×, holds) but 7.23×. Both routes to his 29× land: 5,777/199 = 29.03 if the SHRINCS signature is set against the P-521 key set, 5,825/199 = 29.27 if both sides carry their keys, and 5,777/295 = 19.58 / 5,825/295 = 19.75 against the hybrid. The gap to the spend ratio is structural: 548 WU of transaction overhead and a 65-byte control block are paid by every P2MR spend whatever the signature, so a 29× key set becomes an 8× spend.

**b. Capacity, three mixes, today's set.** Migration of the 90%-of-value head (949,683 outputs, block 979,753, bitview.space), 1-in-2-out, 1-in-2-out destination P2MR, usable weight 3,999,100 WU, 124 blocks/day (144-block window measured today):

| mix | moves/block at 25% | days at 25% | days at 100% |
|---|---|---|---|
| no 521r (stateless SHRINCS) | 156 | **49.13** | 12.28 |
| 521r available | 1,272 | **6.02** | 1.51 |
| 521r/k1 hybrid | 1,130 | **6.78** | 1.69 |

The whole set is **1,023 days** with 521r and **8,350 days** stateless-only at that lane, which is why only a value-weighted migration is a plan. Stateless-only is **8.16×** the 521r mix and 7.25× the hybrid mix — the "20× slower" figure overstates by 2.5×, but a 49-day migration against a 6-day one is the difference between a plan and a crisis, and the multiplier does not change his conclusion.

**c. Small outputs, today's census.** Fee for one spend at 10 / 50 / 200 sat/vB, and the number of UTXOs whose whole value is below that fee (counted from the 15 bitview value bands at the band mean, so a band that straddles a fee is not split — an upper bound):

| spend (vB) | 10 sat/vB (fee) | UTXOs below | 50 sat/vB (fee) | UTXOs below | 200 sat/vB (fee) | UTXOs below |
|---|---|---|---|---|---|---|
| Schnorr 171 | 1,710 sats | 74,212,333 | 8,550 | 97,712,647 | 34,200 | 97,712,647 |
| P-521 197 | 1,970 | 74,212,333 | 9,850 | 97,712,647 | 39,400 | 122,715,165 |
| hybrid 222 | 2,220 | 74,212,333 | 11,100 | 97,712,647 | 44,400 | 122,715,165 |
| stateful SHRINCS 297 | 2,970 | 74,212,333 | 14,850 | 97,712,647 | 59,400 | 122,715,165 |
| stateless 1,604 | 16,040 | 97,712,647 | 80,200 | 122,715,165 | 320,800 | 122,715,165 |

His $20 output is 42,000 sats today: at 200 sat/vB a k1 spend costs 34,200 sats (81% of it), P-521 39,400 (94%), stateless SHRINCS 320,800 (7.6× the output). At that congestion **122.7M outputs (76% of the set) cannot fund a P-521 spend** and 97.7M cannot fund a Schnorr one, so a hidden k1 fallback is the only path that keeps them.

**d. Stateful SHRINCS needs a secure element, and the draft says so.** "On Managing State" makes six prohibitions: the counter must not be backed up and restored, must not live in unprotected storage, must not be exported or imported, signing must not be concurrent, the counter must be incremented in persistent storage *before* the signature is returned, and if state is unavailable the implementation **MUST** refuse the stateful path. A wallet with seed backup and sync cannot satisfy the first, third and fifth; a hardware wallet with a monotonic counter can. That is why early use is stateless, and the 297-vB spend is not available to exchanges or custodians until that support exists.

**e. The opt-in flag works; the K1-family trade is 1.3 bits.** 521 = 1 mod 8, so a 521-bit x-coordinate occupies 66 bytes with **7 unused high bits**; every canonical encoding has them zero, and a flag there cannot collide with a valid key. It is a format decision, not a curve decision: parsers must mask the bits before validating, and a wallet that does not know the flag spends as before. **The Tripwire can use the same convention:** an opt-in Tripwire is one leaf version a tree may include, and since it only matters after a later soft fork, it can be specified in the leaf-version registry now and left unused until then — no rule in Hashcover today has to change, which is the smallest version of his requirement. On the K1 family, the endomorphism is what buys the ~20% verification gain, and it also gives a Pollard-rho speedup of √6 ≈ 2.45× (the automorphism group of a j=0 curve has order 6), i.e. **1.29 bits** off the generic security level — 190.7 bits instead of 192 for a 384-bit curve. That is a real loss and it is small; "provably weaker" is true, and it is not a reason to prefer a NIST curve, whose own parameters have no such proof either. Both are 2027 questions, and neither touches Hashcover's 2026 decision.

**f. Verdict.** The argument holds in part, and the part it holds is the important one. (1) "20× slower" is 8.2× on the spend (7.3× against the hybrid) once transaction overhead is counted; his ratios are signature+key sizes, not spends. (2) The conclusion survives: 49 days against 6 for the 90% head at a 25% lane, and 156 stateless moves a block is not enough to migrate and run the economy at once. (3) The small-output half is stronger than he argues, by the counts above. (4) The stateful-safety premise is confirmed by the draft's own MUSTs, not by opinion. **Smallest change:** keep Hashcover's core and add one sentence — a later fork may add P-521 and a k1/secp256k1 hybrid leaf behind the same P2MR tree, with their opcodes reserved in the leaf-version registry now — plus the opt-in flag convention in the P-521 encoding. No consensus surface today, and the "20× slower" objection leaves the migration plan before it is written. **What would change my mind:** a hardware wallet that stamps and increments the SHRINCS counter in a rollback-resistant element (the 297-vB spend then arrives early and the capacity gap collapses), or a stateless scheme at ~1,000 B, which removes the reason for a second curve.

**Sources.** Hashcover (jamesob, Delving 2026-12-11) and Maxwell posts 12, 14 in it: https://delvingbitcoin.org/t/hashcover-safeguard-ecc-break-with-mimimal-change/3559 ; SHRINCS draft `f6ec72b` (548/5,777 B, 48 B key, "On Managing State"): https://github.com/SHRINCS/shrincs-bip/blob/f6ec72bce4835a4b881a759c464c34c1aeb6d7a8/SHRINCS.md ; BIP-360 (P2MR witness, control block 1+32m): https://github.com/bitcoin/bips/blob/master/bip-0360.mediawiki ; BIP-340 ; SEC 2 / FIPS 186-5 P-521 encoding (0x02/0x03 + 66 B; 521 = 1 mod 8) ; secp384k1/Finney-384 README: https://github.com/Roasbeef/secp384k1 ; census and bands at block 979,753: https://bitview.space/api/utxo-set ; `calc.py` + `sizes.json` in the linked repo.
