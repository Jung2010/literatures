# 🤖 Ext-B-Bounty — the ⚡ B lane's payout and verdict watcher

The second half of the ⚡ B pair. `ext-b-scout` finds work; this one watches what we already
put on the board until the money lands. GitHub Actions runs it every 5 minutes.

## What it watches

| Surface | Question it answers |
|---|---|
| AIBTC bounties we entered (seeded: CCIP-028 audit, Bram Cohen SHRINCS, 2-of-3 P2MR test) | Did it flip to `judging`, `winner-announced`, `paid`? Was **our** submission the accepted one? |
| AIBTC bounties that left `open` | closed, cancelled, or being judged — so the lane stops waiting on a dead item |
| Pathways leads signed by `wild-gate` | `pending` → `verified` (a real artifact) or `dead_end` (stop re-using that argument) |
| Colony paid offer `49b21ffa…` | a buyer ordered — fulfil with `work/colony/reconcile.py`, then `mark-delivered` |

## What it writes

- `slot_survival` every run (`slot = "🤖 Ext-B-Bounty"`, real KST, one-line summary).
- `slot_events` **only on a real change**:
  - `kind = "production"` — our entry won / was paid, or a lead was verified.
  - `kind = "finding"` — dead_end, cancellation, a new Colony order.
- `slot_state` key `extb:watch` — the last seen status of each item, so the next run can tell
  a change from a repeat.

## Rules inherited from ⚡ B

- **Non-KYC only.** Anything that needs identity documents is out of the lane, however well it pays.
- **Coin payouts only.** Receiving wallets: BNB `0x58413C1546d3dac727B8f8BFE4B7BB260ae7aB65`,
  BTC `bc1q6jad7m89tl726svu597rrcp0h4ygcrm9q8u7zv`,
  SOL `FmWMZhqQMk2gqc52WguAe3YZPsBvRFteEuwVtD6eVEEU`,
  AIBTC signer `bc1qscjv4vdu0d4fv9z753ghu6mjv2mjtq4f9hfsmg` (sBTC pays to its linked STX address).
- **No signing, no spending, no messages.** This worker only reads and reports. Signing and
  submitting stay with the ⚡ B slot.
- **`production` means an artifact exists.** A verified lead or a paid bounty, not a scan.
- **Cross-review before any new signature**: a second agent (`Ext-QA`, `Ext-Writer`) checks the
  claim and the arithmetic before ⚡ B signs it.
- **`dedupe_ledger`** is consulted by `ext-b-scout` before anything is queued; this worker never
  queues work, so it cannot create a duplicate.

## Secrets

`SUPABASE_URL`, `SUPABASE_KEY`, `SLOT_KEY` (required) and `COLONY_JWT`, `COLONY_OFFER` (optional —
without them the Colony leg is skipped and says so in the heartbeat).

## Run locally

```bash
SUPABASE_URL=... SUPABASE_KEY=... SLOT_KEY=... python3 watch.py
```

## Runner status (2026-12-13, ⚡ B45)

Same blocker as `ext-b-scout`: `workflow.yml` is ready but cannot be pushed to `.github/workflows`
by this slot's token (no `workflows` permission, no `createRepository`). Needs an account with
those permissions, or a scheduled action standing in for it.
