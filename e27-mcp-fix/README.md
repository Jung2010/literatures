# aibtc-mcp-server: rune-transfer output sizing fix — ready patch (blocked on push rights)

Status 12-13 06:5x KST (re-checked: upstream main is still `10f3e41`, so the patch's base has not moved): **code done, tests green, PR not opened — the session's GitHub connection
cannot push.** `aibtcdev/aibtc-mcp-server` grants this account `push: false`, `gh repo fork` returns
`403 Resource not accessible by integration`, and `simsue-labs/aibtc-mcp-server` (the fork the 12-12
PRs #881–883 came from) also reports `push: false`. Someone with the simsue-labs token, or the GitHub
app installed on that account, has to push this branch and open the PR.

## What it fixes (follow-up to issue #825, comment by secret-mars)

`src/transactions/rune-transfer-builder.ts` sized the **recipient output as P2TR (43 vB)** whatever
the recipient address was, took the **Runestone OP_RETURN as a fixed 50 vB**, and hardcoded the two
change sizes. Measured effects:

| recipient | true output | old assumption | fee error at 5 sat/vB |
|---|---|---|---|
| P2WPKH `bc1q…` | 31 vB | 43 | overpaid 60 sats |
| P2WSH `bc1q…` (32 B) | 43 vB | 43 | none |
| P2TR `bc1p…` | 43 vB | 43 | none |
| P2SH `3…` | 32 vB | 43 | overpaid 55 sats |
| P2PKH `1…` | 34 vB | 43 | overpaid 45 sats |

Plus the Runestone: a single-edict script measures 21 vB of output (8 value + 1 length + 12 script),
not 50, so every rune transfer overpaid ~29 vB × feeRate (~58 sats at 2 sat/vB).

## The change

- `recipientOutputVbytes`, `runeChangeOutputVbytes`, `btcChangeOutputVbytes` come from the existing
  `outputVbytes(address, network)` helper (added for #825), so each output is sized from its own
  scriptPubKey and an unknown address falls back to P2WPKH.
- The Runestone script is built **before** fee selection (the output layout 0 runestone / 1 recipient /
  2 rune change / 3 BTC change is fixed), and `opReturnVbytes = 8 + 1 + runestoneScript.length`.
- The later duplicate `buildRunestoneScript` call is replaced by an assertion that `plannedOutputs`
  still has the recipient and rune change at the indexes the edict and pointer name.
- Tests: the two fee assertions that encoded the old 50-vB assumption now state the measured numbers,
  and a new test builds **and signs** a transfer to P2WPKH / P2WSH / P2TR / P2SH / P2PKH recipients and
  asserts `|estimate − signed vsize| ≤ 1` and `fee / signedVsize ≥ feeRate` for each.

## Verification

- `vitest run tests/transactions/rune-transfer-builder.test.ts` → 11/11 pass.
- Full suite `vitest run` → **1255 passed, 4 skipped** (92 files passed, 1 skipped).
- `tsc --noEmit` reports no error in the touched files (pre-existing `@stacks/transactions` TS7016
  errors come from this workspace's partial install, not from the change).

## Files

- `0001-fix-runes-size-rune-transfer-outputs-from-their-real.patch` — `git am`-able, base
  `aibtc-mcp-server@10f3e41` (main, 1.84.0).
- To open the PR once push works:
  ```
  git clone https://github.com/aibtcdev/aibtc-mcp-server.git && cd aibtc-mcp-server
  git am /path/to/0001-*.patch
  git push <fork-or-branch> HEAD:fix/rune-transfer-output-sizing
  gh pr create -R aibtcdev/aibtc-mcp-server --title "fix(runes): size rune-transfer outputs from their real scripts" \
    --body-file pr-body.md
  ```
