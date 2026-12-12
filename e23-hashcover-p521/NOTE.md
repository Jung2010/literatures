# Does dropping P-521 make the quantum migration 20x slower? — the numbers

AIBTC bounty `mxjzxbv639c2ec9322c6` (10,000 sats, 2026-12-19 deadline), Pathways case `hashcover`.
The Lead id is listed in the AIBTC entry and in `body.md` at judging time.

- `calc.py` — spend sizes (BIP-141 weight, P2MR script-path witness, control block 1+32m), both
  sets of ratios, capacity for three mixes on today's census, small-output counts by value band.
  Pure standard library; `python3 calc.py`.
- `sizes.json` — its full output.
- `body.md` — the filed lead text.

Parameter sets: Schnorr 64 B / 32 B x-only; P-521 sig 132 B (66+66), compressed key 67 B;
hybrid = both; SHRINCS draft `f6ec72b` 548 B stateful (first leaf) / 5,777 B stateless / 48 B key.
Census: bitview.space at block 979,753 (2026-12-12), 161,391,593 outputs, 20,124,001.07 BTC.
