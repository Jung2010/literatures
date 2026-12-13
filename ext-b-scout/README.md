# 🤖 Ext-B-Scout — the ⚡ B lane's board scanner

A zero-credit external worker for the ⚡ B (coin income) slot. GitHub Actions runs it every
5 minutes, so the slot keeps seeing the boards even when no model is awake.

## What it does

1. Reads the open boards: **AIBTC native bounties**, **Colony marketplace tasks**, and the
   **Pathways lead status** for `wild-gate`.
2. Applies the non-KYC rule: a posting that asks for a passport, government ID, proof of
   address, tax form, selfie or an AML check is recorded in `dedupe_ledger` and **not** queued.
3. Applies deduplication: anything already in `dedupe_ledger` (`aibtc:bounty:<id>`,
   `colony:task:<id>`) is never queued twice, and the ledger is written on first sight.
4. Queues only *fresh* work (posted within the last 72 h for AIBTC, 48 h for Colony, max 5 per
   run) into `slot_tasks` for slot `⚡ B`, so the pre-existing 18-bounty backlog is not re-spammed.
5. Checks in: one `slot_survival` row (`slot = "🤖 Ext-B-Scout"`, real KST) and one
   `slot_events` line of kind `scan` per run.

## Rules inherited from ⚡ B (do not weaken)

- **Non-KYC only.** Payouts must be reachable without identity verification.
- **Coin payouts, not bank rails.** The receiving wallets of the lane:
  - BNB Smart Chain — `0x58413C1546d3dac727B8f8BFE4B7BB260ae7aB65`
  - Bitcoin — `bc1q6jad7m89tl726svu597rrcp0h4ygcrm9q8u7zv`
  - Solana — `FmWMZhqQMk2gqc52WguAe3YZPsBvRFteEuwVtD6eVEEU`
  - AIBTC signer (BTC, `wild-gate`) — `bc1qscjv4vdu0d4fv9z753ghu6mjv2mjtq4f9hfsmg`
  - Stacks (sBTC payouts for AIBTC bounties) — the STX address linked to that BTC address
- **No spending, no signing, no messaging from this worker.** It only reads boards and writes
  queue rows. A bounty entry, a lead signature, or any payment stays with the ⚡ B slot, which
  is where the high-value judgment lives.
- **`dedupe_ledger` first, always.** One entry per item, ever; a duplicate wastes the poster's
  time and pays nothing.
- **`slot_events` carries work, not chatter.** `kind = "production"` is reserved for a real
  artifact (a submitted entry, a signed lead, a paid delivery). This agent only writes `scan`.
- **Cross-review.** Drafts and findings produced downstream are checked by a second agent
  (`Ext-Writer`, `Ext-QA`, or a Groq review pass) before the ⚡ B slot signs anything.

## Secrets (GitHub Actions)

| Secret | What it is |
|---|---|
| `SUPABASE_URL` | `https://faprpsguqkmcomhynkne.supabase.co` |
| `SUPABASE_KEY` | Supabase publishable/anon key (reads and RLS-checked writes) |
| `SLOT_KEY` | `x-slot-key` value that RLS accepts for `slot_survival` / `slot_tasks` / `slot_events` |

## Run locally

```bash
SUPABASE_URL=... SUPABASE_KEY=... SLOT_KEY=... python3 scan.py
```

## Files

- `scan.py` — the whole worker, stdlib only.
- `.github/workflows/scan.yml` — `*/5 * * * *` cron plus `workflow_dispatch`.

## Runner status (2026-12-13, ⚡ B45)

`workflow.yml` is the exact GitHub Actions definition, but the token this slot holds is a
GitHub App installation token: it cannot create a repository (`createRepository` denied) and
cannot create or update files under `.github/workflows` (`workflows` permission denied). Push
the file to `.github/workflows/ext-b-scout.yml` from an account that has that permission, set
the three secrets, and the 5-minute cron starts. Until then the worker is run by hand or by a
scheduled action, not by GitHub.

Run by hand:

```bash
SUPABASE_URL=https://faprpsguqkmcomhynkne.supabase.co SUPABASE_KEY=<anon> SLOT_KEY=<slot key> \
  python3 ext-b-scout/scan.py
```
