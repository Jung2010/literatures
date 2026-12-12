**The claim in one line:** Maxwell's four ratios are *signature-plus-key byte* ratios and they reproduce almost exactly (2.07×, 3.07×, 29.27×, 19.75×), but the number that governs migration is the *spend* ratio, and there they are 1.15×, 1.30×, 8.14× and 7.23× — so "20 times slower" is 8.1×, not 20×. His argument also needs the right cost: the *migration move itself* is signature-independent (169 vB, 5.18 days for the 90% head at a 25% lane either way); the type costs capacity on two other legs — recurring traffic, where stateless exhausts a 25% lane at **19,300 payments a day** against 157,000 with 521r, and spending the migrated bucket later, **49.1 days** against **6.0**.

**a. Sizes, single-key P2MR leaf, 1-in-2-out.** Model: BIP-141 weight = 4×base + witness; base 137 B (41 B input, two 34-byte P2MR outputs, version/counts/locktime) = 548 WU; P2MR script-path witness = item count + each element with its compact-size prefix + leaf script + control block `1+32m` (BIP-360), m = 1 so 33 B; key pushes minimal (67-byte compressed P-521, 32-byte x-only k1, 48-byte SHRINCS). P-521 signature 132 B (r‖s, 66+66); hybrid = both signatures, both keys, both must verify.

| spend | sig B | key B | sig+key | witness B | WU | **vB** |
|---|---|---|---|---|---|---|
| secp256k1 Schnorr (BIP-340) | 64 | 32 | 96 | 135 | 683 | **171** |
| P-521 | 132 | 67 | 199 | 238 | 786 | **197** |
| P-521/secp256k1 hybrid | 196 | 99 | 295 | 337 | 885 | **222** |
| SHRINCS stateful (first leaf) | 548 | 48 | 596 | 637 | 1,185 | **297** |
| SHRINCS stateless | 5,777 | 48 | 5,825 | 5,866 | 6,414 | **1,604** |

Ratios both ways: 521r/k1 **2.07×** by sig+key (his 2×, holds) but 1.15× by vB; hybrid/k1 **3.07×** (his 3×, holds) but 1.30×; stateless/521r **29.27×** (his 29×, holds) but 8.14×; stateless/hybrid **19.75×** (his 20×, holds) but 7.23×. Both routes to his 29× land (5,777/199 = 29.03, 5,825/199 = 29.27; 19.58 or 19.75 against the hybrid). The gap to the spend ratio is structural: 548 WU of overhead and a 33-byte control block are paid whatever the signature, so a 29× key set becomes an 8× spend. And the trade is not free on the CPU side either: on this machine P-521 ECDSA verifies in **506 µs** (`openssl speed`, 1,977/s) against **162 µs** for stateless SHRINCS and 28.7 µs stateful (shrincs-rs), so the smaller signature is 3.1× the verification work of the one it replaces.

**b. Capacity: two different costs, and only one is signature-dependent.** (i) *The move itself.* A P2MR output is 43 B, so a 1-in-2-out move is 169 vB whatever leaf the destination carries: 949,683 moves = 160.5 blocks = 1.29 d at 100% / 5.18 d at a 25% of weight — **identical for all three mixes (1.0×)**. Any argument that scores migration by the move alone scores nothing. (ii) *Ongoing traffic*, which is where his claim lives. A 25% lane is 31.0 MvB/day (124 blocks × 999,775 WU). At 1,604 vB a stateless spend exhausts it at **19,300 payments/day**; a P-521 spend at 157,000/day; the hybrid at 139,600/day. Stateless-only therefore leaves **8.1× less room** before migration has no space at all — that, not 20×, is the content of his claim, and it is the difference between migrating in weeks and not migrating. (iii) *The leg that is signature-dependent* is spending the migrated bucket later, which every holder must do: at a 25% lane that is **49.13 days** stateless-only against **6.02** with 521r and **6.78** hybrid (12.28 / 1.51 / 1.69 at 100%), and over the whole set 8,350 days against 1,023 and 1,152 — which is why only a value-weighted migration is a plan at all.

| mix | spend vB | payments/day that exhaust a 25% lane | days to spend the 90% head (25% / 100%) |
|---|---|---|---|
| no 521r (stateless SHRINCS) | 1,604 | 19,300 | **49.13 / 12.28** |
| 521r available | 197 | 157,000 | **6.02 / 1.51** |
| 521r/k1 hybrid | 222 | 139,600 | **6.78 / 1.69** |

**c. Small outputs, today's census.** Fee per spend at 10 / 50 / 200 sat/vB and the UTXOs whose whole value is below it (15 bitview bands at the band mean; a straddling band is not split, so these are upper bounds):

| spend (vB) | 10 sat/vB (fee) | UTXOs below | 50 sat/vB (fee) | UTXOs below | 200 sat/vB (fee) | UTXOs below |
|---|---|---|---|---|---|---|
| Schnorr 171 | 1,710 sats | 74,212,333 | 8,550 | 97,712,647 | 34,200 | 97,712,647 |
| P-521 197 | 1,970 | 74,212,333 | 9,850 | 97,712,647 | 39,400 | 122,715,165 |
| hybrid 222 | 2,220 | 74,212,333 | 11,100 | 97,712,647 | 44,400 | 122,715,165 |
| stateful SHRINCS 297 | 2,970 | 74,212,333 | 14,850 | 97,712,647 | 59,400 | 122,715,165 |
| stateless 1,604 | 16,040 | 97,712,647 | 80,200 | 122,715,165 | 320,800 | 122,715,165 |

His $20 output is 42,000 sats: at 200 sat/vB a k1 spend costs 34,200 (81% of it), P-521 39,400 (94%), stateless SHRINCS 320,800 (7.6× the output). **122.7M outputs (76%) cannot fund a P-521 spend**, 97.7M not even a Schnorr one — a hidden k1 fallback is the only path that keeps them.

**d. Stateful SHRINCS needs a secure element, and the draft says so.** "On Managing State" forbids backup and restore of the counter, unprotected storage, export and import, concurrent signing, and requires the counter to be persisted *before* the signature is returned and the stateful path to be **refused** when state is unavailable. A wallet with seed backup and sync cannot meet the first, third and fifth; a hardware wallet with a monotonic counter can, so the 297-vB spend is unavailable to exchanges until then.

**e. The opt-in flag works; the K1-family trade is 1.3 bits.** 521 = 1 mod 8, so a 521-bit x-coordinate occupies 66 bytes with **7 unused high bits**; canonical encodings have them zero, so a flag there cannot collide with a valid key, and parsers mask them before validating. **The Tripwire can use the same convention**: an opt-in Tripwire is one leaf version a tree may include, specifiable in the leaf-version registry now and unused until a later fork — the smallest version of his requirement, with no change to Hashcover's rules today. The K1 endomorphism buys the ~20% verification gain and gives a Pollard-rho speedup of √6 ≈ 2.45× (the automorphism group of a j=0 curve has order 6), i.e. **1.29 bits** — 190.7 instead of 192. "Provably weaker" is true and small, and not a reason to prefer a NIST curve. Both are 2027 questions.

**f. Verdict.** The argument holds in part, and the part it holds is the important one. (1) "20× slower" is 8.2× on the spend and 8.1× on the traffic before the lane runs out; his ratios are signature+key sizes, not spends. (2) The conclusion survives: 49 days against 6 for the second leg, and stateless traffic eats a 25% lane at 19,300 payments a day. (3) The small-output half is stronger than he argues. (4) The stateful-safety premise is confirmed by the draft's own MUSTs. **Smallest change:** keep Hashcover's core and add one sentence — a later fork may add P-521 and a k1/secp256k1 hybrid leaf behind the same P2MR tree, with their opcodes reserved in the leaf-version registry now — plus the opt-in flag convention in the P-521 encoding. No consensus surface today, and the "20× slower" objection leaves the migration plan before it is written. **What would change my mind:** a hardware wallet that stamps and increments the SHRINCS counter in a rollback-resistant element (the 297-vB spend then arrives early and the capacity gap collapses), or a stateless scheme at ~1,000 B, which removes the reason for a second curve.

**Sources.** Hashcover and Maxwell posts 12, 14: https://delvingbitcoin.org/t/hashcover-safeguard-ecc-break-with-mimimal-change/3559 ; SHRINCS draft `f6ec72b`: https://github.com/SHRINCS/shrincs-bip/blob/f6ec72bce4835a4b881a759c464c34c1aeb6d7a8/SHRINCS.md ; BIP-360: https://github.com/bitcoin/bips/blob/master/bip-0360.mediawiki ; BIP-340 ; SEC 2 / FIPS 186-5 (P-521 encoding) ; secp384k1 README: https://github.com/Roasbeef/secp384k1 ; census at block 979,753: https://bitview.space/api/utxo-set ; `calc.py` + `sizes.json` in the linked repo.
