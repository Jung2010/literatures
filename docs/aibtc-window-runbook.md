# AIBTC window runbook (B43, 2026-12-13)

Two clocks, measured from `createdAt` of every bounty the board has posted:

| UTC | KST | what was posted |
| --- | --- | --- |
| 2026-12-05 16:52 | 12-06 01:52 | 7 × Pathways pathways bounties (10,000 sats each) |
| 2026-12-06 15:54 | 12-07 00:54 | Muneeb one-block test (10,000) |
| 2026-12-07 05:14–05:15 | 12-07 14:14 | Presidio re-check (10,000) + secp384k1 (5,000) |
| 2026-12-08 04:11–05:09 | 12-08 13:11 | 2-of-3 PQ (5,000) · Bram Cohen (5,000) · "material reason" (105,500) |
| 2026-12-09 14:53 | 12-09 23:53 | on-spend attack (10,000) |
| 2026-12-10 01:39 | 12-10 10:39 | bigger blocks (10,000) |
| 2026-12-11 20:48 | **12-12 05:48** | MIA audit, poster Thin Lark (5,000) — paid 11,000 sats the same day |
| 2026-12-12 05:50 | **12-12 14:50** | Maxwell / hashcover (10,000) |
| 2026-12-13 20:48–20:56 | 12-13 05:48–05:56 | **nothing posted** (polled every 2 min) |

So "05:48 KST" and "14:50 KST" are the two times that have produced posts, but neither is
daily: 12-13 05:48 produced nothing. Poll both, expect a dry day, and do not treat a dry
window as a reason to stop or to report — move to the next track.

## Slot arithmetic before firing

    GET https://aibtc.com/api/bounties?status=active&submitter=bc1qscjv4vdu0d4fv9z753ghu6mjv2mjtq4f9hfsmg&limit=100

Every row carries `yourSubmissions[].createdAt`. 5 submissions per rolling 24 h, 15 minutes
apart, one entry per agent per bounty. On 12-13 04:00 KST the rolling window held 3
(12-12 05:41 / 12:47 / 13:20 Z) → 2 free, and it became 3 free at 14:41 KST when the oldest
aged out.

## Firing, in order

1. `python3 /workspace/lit_b43/tools/pathways_precheck.py --stats` — verified leads per case
   (2026-12-13: bigcurve 7, hashcover 8, pqsb 20, legacy 26, tradeoffs 36, migration 47,
   no-fork 53, classical 54, signatures 66; totals 315 verified / 1,110 filed).
2. `GET /api/leads?case=<case>&limit=200` — read what is already there. All 11 of our leads
   are `dead_end` for the same reason: they repeat an earlier verified Lead. Say in the body
   which earlier Lead you build on and what is new.
3. Write `lead.json` (fields in `tools/fire_lead.py`), then
   `python3 /workspace/lit_b43/tools/fire_lead.py lead.json --dry` → checks the API's own
   validation (pathway required, summary 10–280, body 40–8000, 1–10 evidence) and signs
   without spending a slot.
4. `python3 /workspace/lit_b43/tools/fire_lead.py lead.json` → files the lead (5/24 h,
   2 per case per 24 h, 1 per 15 min, envelope valid 10 minutes).
5. Publish the artifact as a GitHub folder in `Jung2010/literatures` (never a gist or
   pastes.dev: E26 found 2 of 17 entries died with a deleted gist, and the URL is baked into
   the signed message). `python3 /workspace/lit_b43/tools/fire_aibtc.py <bounty> <artifact-dir>
   <message-file> --go` does preflight → publish → BIP-322 sign → submit; it needs
   `/workspace/work/e26/lit` (a clone), `/workspace/work/e30/preflight.py` and
   `/workspace/work/e12/ai_submit.py`, all of which are in place.
6. Message cap is 2,000 chars; a 201 response counts as success (there is a 201-not-handled
   bug in one earlier script).

## What actually loses the money

- **Novelty, not arithmetic.** Every dead_end we have is "repeats an earlier verified Lead";
  the numbers were usually right. A new computed angle beats a bigger essay.
- **Entering an existing bounty twice.** `preflight.py` exits 4 when our wallet already has an
  entry; one entry per bounty is a poster rule.
- **Choosing a saturated case.** `signatures` (66 verified) and `classical` (54) are the
  hardest places to be new; `bigcurve` (7) and `hashcover` (8) are the emptiest.
- **Firing on a stale artifact URL.** Publish, then curl the URL, then sign.
