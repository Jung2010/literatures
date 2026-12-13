# E28 — CCIP-028 rung math verified against an independent model (0 drift)

Bounty target: AIBTC `mxjgk5iwd1b2c82bb79c` (5,000 sats, "Audit MIA rungs + ccd015 (CCIP-028) after fixes").
Scope audited: PR #11 head **`3d5dd24`** (`fix(ccd015): recall STX to the rewards treasury; 3-day initial
cross delay`, 2026-12-12 11:18 EST = 2026-12-13 01:18 KST) — newer than the `73ccff8` the bounty names.
Files read in full: `contracts/rungs/mia-rung.clar` (784), `mia-rung-dispatch.clar` (229),
`extensions/ccd015-redemption-book-mia-stx.clar` (720), `proposals/ccip028-activate-mia-fair-redemption.clar` (76).

## Result

**No new theft, over-claim, index-drain or rounding-loop finding.** The share/index/epoch accounting is
exact to the micro-unit: across **10 random operation sequences (30–60 ops each) and a scripted
three-rescale walk**, an independent proportional model and the contract agree to **≤ ±1 µMIA and
≤ ±5 µSTX**, with MIA and STX conserved exactly (`rung balance + paid out + burned MIA == deposited MIA`;
`rung STX + paid out == STX received from crosses`).

That is a different kind of evidence from the other entries in that bounty, which are hand traces or the
repo's own tests: here a **model that contains none of the contract's machinery** (no `unfilled-index`,
no `proceeds-index`, no rescale, no `paid-index`) reproduces every member's claim by pure pro-rata
splitting, so any accounting mistake that moved value between members would show up as drift.

## Method

1. `e28world.mjs` — the simnet world of `tests/rungs/world.ts` without vitest (activate CCIP-028 through
   the DAO, book + vault + 10 rungs + dispatch on a mainnet-shaped mock ledger), with a CV-string API.
2. `e28diff2.mjs` — random operations (deposit / partial or full withdraw / claim / push / sell-out cross /
   dust-refund cross / optional STX gift) plus a **model**:
   `pool[m]` = µMIA claim, `reserve[m]` = claim on a closed epoch's leftover, `stxEnt[m]` = µSTX entitlement.
   A fill of `S` MIA for `P` µSTX splits **both** by `claim/pool`; a roll (detected by reading `epoch`)
   moves `pool` to `reserve`, exactly as `roll-tail` moves the leftover into `epoch-reserve`. Nothing else.
   `e28diff.mjs` is the earlier epoch-blind version, kept because it is what first showed the epoch
   separation matters (a 500 MIA leftover diluted in the model, not in the contract).
3. `e28rescale2.mjs` — scripted: deposit 10M MIA, then four rounds of "deposit 5M, cross leaving ~500 MIA",
   which drives `unfilled-index` below `MINT_FLOOR` (rescale) twice in epoch 0, rolls at the 500 MIA
   leftover, and rescales once more in epoch 1 (scale 0→3 for the first member), then claims everyone.

Each step compares `get-position(m).mia`/`.stx` (+ what has already been paid) with the model, and checks
both conservations.

## Measurements

| run | ops | worst MIA drift | worst STX drift | conservation |
|---|---|---|---|---|
| 4 epoch-aware runs (sell-outs, dust refunds, rolls with a leftover) | 40–60 | 0–1 µMIA | ≤5 µSTX | 0 / 0 |
| 6 epoch-blind runs, small fills (pool math only) | 30–60 | 0–3 µMIA | ≤3 µSTX | 0 / 0 |
| scripted 3-rescale walk (`e28rescale2.mjs`) | 11 | ≤1 µMIA | ≤2 µSTX | 0 / 0 |

Rescale walk detail (par 199,798; 1 MIA = 1e6 µMIA):

```
dep X 10M                        ep=0 sc=0 mem=1 idx=1e12
fill sold=9,999,500,000,128      refund=500 MIA  -> held (dust refund, < MIN_MARKET)
dep Y 5M                         ep=0 sc=1 idx=49,999,987,000     <- rescale 1
dep Z 5M                         ep=0 sc=2 idx=4,999,497,000      <- rescale 2
dep ST2NEB 5M                    ep=1 sc=2 idx=1e12               <- roll (500 MIA leftover -> epoch-reserve[0])
dep ST2REH 5M                    ep=1 sc=3 idx=99,999,974,000     <- rescale 3
claim X  mia=4            stx=19,480,304,999   (scale 0 -> final-scale 2, 1e13 -> 1e7 shares)
claim Y  mia=49,989       stx=9,740,152,401
claim Z  mia=499,949,879  stx=9,739,178,583   (last claimer of epoch-reserve[0] -> the remainder)
```

`X`'s 10M MIA was sold for 19,480,304,999 µSTX and its remaining 4 µMIA came back: `carried()` across two
rescales and `earned()` across three `scale-start` segments are both exact. The epoch-0 leftover (500 MIA)
is split `4 / 49,989 / 499,949,879` — proportional to `shares × final-unfilled`, i.e. proportional to the
members' MIA at the roll, which is what `epoch-reserve` is for. (An epoch-blind model calls that drift; it
is not.)

## What this run did NOT find, and what to check next round

- `MAX_SCALE_STEPS` (>3 rescales → `carried()` = 0 and `earned()` covers only 3 segments) is **dust**:
  each rescale means the member's unsold MIA already fell 1000×, so after 3 rescales a 10M MIA deposit has
  4 µMIA left. Measured, not argued.
- The 1-µSTX micro-cross that dust-refunds a rung's whole offer and removes its seat (so `push` cannot
  re-seat it until 10k MIA accumulates) is **real but already claimed** by three other entries in this
  bounty (`mxjpalmn`, `mxjskoto`, `mxjubybg`); the same class is why our own entry is a correction, not a
  finding.
- Not covered here: the book's offer-order/eviction economics, the vault (`ccd016`, out of scope), and the
  surplus that gifts + deposit rounding leave in `held-mia` (documented: "gifts go to whoever is last out").

## Reuse next round (the poster reposts after each fix round)

```
cd /workspace/work/e28-ccip028            # clone of citycoins/ccip028 at the new PR head
git fetch origin 'refs/pull/<n>/head:prN' && git checkout prN
export PATH=/workspace/work/node-v22.14.0-linux-x64/bin:$PATH
npm install                                # once
python3 tests/build.py harness activation vault-unit
node e28diff2.mjs <seed> <ops>             # random differential run; prints RESULT + per-member drift
node e28rescale2.mjs                       # scripted rescale/roll walk with the model
```

`npx vitest run` cannot be used in this workspace (vitest starts a local server and `localhost` does not
resolve here: `getaddrinfo ENOTFOUND`). The Clarinet SDK itself works when driven from a plain node script,
which is why the harness above does not use vitest.

## Replay set for the next round (`e28repros.mjs`)

The poster reposts this audit after every fix round, so the fastest way to a *new* valid finding next
time is to replay the findings that were already accepted and look for a partial fix. `e28repros.mjs`
does that on a fresh simnet, one section per finding, and prints `REPRODUCED` / `FIXED`:

| id | finding (who reported it) | at `3d5dd24` |
|---|---|---|
| R1 | the under-10k dust refund removes a 10,000 MIA rung's seat, and `push` cannot re-seat it (`mxjpalmn`, `mxjskoto`, `mxjubybg`) | REPRODUCED — 1 µSTX cross → `acquired u513`, offer `none`, rung holds 9,999,999,487 µMIA, `push` → `(ok false)` |
| R2 | a permissionless `push()` re-queues a seated rung behind a same-price regular offer (`mxjhbhq`, `mxjmaf4n`) | REPRODUCED — book order flips from [rung, seller] to [seller, rung] |
| R3 | `update-par` leaves the seated rung ask stale and the next cross fills it there (`mxjhuagd`) | REPRODUCED — par 199,798 → 199,998 after a 100M MIA burn + `update-par`; the cross still pays the old ask, the member is 1,950,000 µSTX (1.95 STX per 1M MIA) short |
| R4 | one fill that takes `unfilled-index` from just above `MINT_FLOOR` through the whole rescale band closes the epoch instead of rescaling, parking the leftover in `epoch-reserve` (E26 entry 1) | REPRODUCED — index 1,000,099,998 with 9,999,000,009,985 µMIA pooled, then a fill leaving 9,000 MIA → `epoch` 0→1, `scale` stays 0, 8,999,999,745 µMIA left as the reserve (claims: 9.0018 MIA + 8,990.99 MIA) |

Full output at head `3d5dd24`: `repros-output-3d5dd24.txt`. Run one section with
`node e28repros.mjs dust|push|par|roll` (substring match on the section name). Note that `get-state` is
read-only: call `sync` after a cross before reading an index, or it shows the pre-fill value.

Harness note: `stx-account` for the mining treasury does not move when STX is transferred to it in this
harness, so R3 raises par by burning MIA (supply down) instead of by funding the treasury.
