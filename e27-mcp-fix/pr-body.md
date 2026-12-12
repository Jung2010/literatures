## What

Follow-up to #825 (comment by @secret-mars): the rune transfer builder still sized its outputs by
assumption — the recipient was always 43 vB (P2TR) and the Runestone OP_RETURN was a fixed 50 vB — so
a rune transfer to a `bc1q…` recipient overpaid the fee by 12 vB × feeRate (plus ~29 vB × feeRate for
the OP_RETURN assumption), and a `1…` recipient underpaid by 9 vB × feeRate.

## Fix

- `src/transactions/rune-transfer-builder.ts`
  - recipient / rune change / BTC change are sized with the existing `outputVbytes(address, network)`
    helper (`bitcoin-builder.ts`), i.e. from the address's own scriptPubKey: P2WPKH 31, P2SH 32,
    P2PKH 34, P2TR 43, P2WSH 43.
  - the Runestone is built **before** fee selection (the layout 0 runestone / 1 recipient / 2 rune
    change / 3 BTC change is fixed), so the OP_RETURN is `8 + 1 + runestoneScript.length` — 21 vB for
    the single-edict runestone in the tests instead of the assumed 50.
  - the later duplicate `buildRunestoneScript` call is replaced by an assertion that the planned
    outputs still put the recipient and the rune change at the indexes the edict and the pointer name,
    so a future layout change cannot silently mis-point the Runestone.
  - the unused `P2TR_OUTPUT_VBYTES` / `P2WPKH_OUTPUT_VBYTES` imports and the `OP_RETURN_VBYTES`
    constant are gone.

## Tests

- new: builds **and signs** a transfer to P2WPKH, P2WSH, P2TR, P2SH and P2PKH recipients and asserts
  `|estimate − signed vsize| ≤ 1` and `fee / signedVsize ≥ feeRate` for every one of them.
- the two existing fee assertions that encoded the old fixed-50 assumption now state the measured
  numbers (361 → 332 vB and 272 → 243 vB) with the arithmetic in the comment.

`vitest run` → 1255 passed / 4 skipped. `tsc --noEmit` clean for the touched files.

## Not changed (deliberate)

- The recipient still receives `DUST_THRESHOLD` (546 sats). A P2WPKH recipient's dust limit is 294, so
  this ties up ~252 sats in the recipient output; changing it is the separate decision @secret-mars
  raised as point 6, and it changes the transfer's economics rather than its correctness.
- The rebuild-and-recheck safety net (point 4 of that comment) is not added here; this PR only makes
  the estimate match the script types, which the new cross-type test pins down.
