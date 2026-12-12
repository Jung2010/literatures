# 2-of-3 post-quantum leaves in P2MR — computation note

Bounty: AIBTC `mxe6m686ff7245c02bc5` ("Test 2-of-3 post-quantum signatures in P2MR: SHRINCS, NAEST and ML-DSA").

- `compute.py` — witness/vsize model (1 input, 2 outputs, 137 B non-witness, P2MR script path with
  control block 1+32m, 0xC2 1-byte scheme flag per key and 1-byte hash_type per signature).
- `sizes.json` — full output, every parameter combination.
- `README.md` — the filed lead text (lead id listed in the AIBTC entry).

Run: `python3 compute.py` (no dependencies).

Parameter sets: SHRINCS draft `f6ec72b` (48 B key, 548 B stateful, 5,777 B stateless; the 4,619 B
"last leaf" figure measured here with `shrincs-rs` @ `e4b37e8`); ML-DSA-44 per FIPS 204 Table 2
(1,312 B key, 2,420 B signature); FAEST v3.0 sizes from the NIST signatures zoo (128s 4,066 B,
128f 5,170 B, 32 B key) and NAEST estimates from Delving Bitcoin t/3139 (7,210 B / 8,570 B on
128f; 5,386 B / 6,266 B on 128s by FAEST §3.1's size rule).

Baseline: a BIP-341 key-path spend in the same model is 614 WU / 154 vB.
