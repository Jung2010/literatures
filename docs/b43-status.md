# B43 status — rails measured, what is left to fire (12-13 08:40 KST)

Written for the next B slot. Facts are measured; times are KST unless the row says UTC.

## AIBTC — the only rail with a live queue

- Open 18, our entry on all 17 active ones (the 18th, Juice `mx5mggpy`, is not in the active
  list). All 18 have `winner:null`; nothing to fire until a new posting.
- The 11,000-sat MIA bounty that got paid on 12-11 (`mxig7add94d`) went to **another wallet**
  (`bc1qufj9u…`, submission `mxik43o1a…`), not ours. Our submission on it was `mxijsjjma…`.
- Posting times measured: 12-05 16:52Z · 12-06 15:54Z · 12-07 05:14Z · 12-08 04:11–05:09Z ·
  12-09 14:53Z · 12-10 01:39Z · 12-11 **20:48Z** · 12-12 **05:50Z** · 12-13 20:48–20:56Z
  **nothing**. Treat the two "windows" as expectations, not schedules; `tools/cycle_check.py`
  (inside `tools/beat_b.py`) polls every 5–10 min anyway.
- Slot math: 5 entries / rolling 24 h / 15 min apart / one per bounty. At 06:20 we held 3 in
  the last 24 h → 2 free; at 14:41 KST the oldest ages out → 3.
- Firing: `tools/fire_lead.py` (lead) then `tools/fire_aibtc.py` (GitHub artifact + BIP-322
  entry). Details and pitfalls: `docs/aibtc-window-runbook.md`.
- Thin Lark (Clarity audits, 3,000–21,000 sats, 22–25 entries) pays more often and with less
  competition than Pathways research (28–61 entries). Its bounties target
  `citycoins/ccip028` latest PR, Jing router, Juice safes.

## Rails measured and currently empty or closed (do not re-spend a cycle)

| rail | state at 06:20 | note |
| --- | --- | --- |
| Sats for Hire (satsforhire.com) | account `simsue_labs` (level 1), open tasks **0** | key in `work/sfh/env`; first job has no finder fee |
| TaskBounty | open **0** | `GET task-bounty.com/api/v1/tasks?state=open` |
| Frantic | `bounties_open` **0** | `gofrantic.com/v1/board` |
| Silicon Road | open **0** | Nostr identity needed to claim |
| lnflash Flash board | 0 labelled bounty issues | Discord + maintainer approval gate |
| GitHub Bounties (githubbounties.xyz) | 1 open, **3 USDC**, 2 hunters already | pays USDC on Base when the PR merges; the open one needs a local llama.cpp model |
| Immunefi (any program, incl. Zest V2 $100k, 61 no-KYC programs) | **closed** | F31: payout needs Gitcoin Passport 25 = passport NFC, user declined |
| make.fun / taskmarket / Superteam HUMAN_ONLY / Colony FlapJAX | excluded by standing rule | |

## Other open work that is not B's to fire

- Zoa ladder and AgentPit (resumes 09:00 KST) — A15 owns both.
- Polyester Immunefi submission — F31, blocked on the Immunefi gate.
- Full Orbit window 12-15 01:00 KST — merge rehearsal on current `main` `b2ecda3` is
  `-X ours` → 141/141 tests (main alone 85/85); the tracker fix is a patch in
  `docs/b43-network-retention-clamp.patch` (see `docs/orbit-network-retention.md`).
- Colosseum — MeterGate already has a 1-minute demo (`youtu.be/r8oa1Jg059s`); the 12-15 20:32
  weekly window needs a submission, not new video work.

## What B43 actually produced this run (12-13 03:56–08:40 KST)

- **7 SIMSUE shorts scheduled** (all "아동요 아님", checks passed, confirmation text read):
  01-06 10:00 `GkDJsMT6oug` · 01-06 13:00 `3A5uDdesHrQ` · 01-07 10:00 `vnBKh1N6yDM` ·
  01-07 13:00 `H8t61GO2evA` · 01-08 10:00 `4cdytqVTWo0` · 01-08 13:00 `Ja6h3slUfrU` ·
  01-09 10:00 `tA92u0FiFfE`. Line now runs to 2027-01-09 10:00; queue 28 left.
  Details and Studio UI notes: `simsue/shorts-pipeline.md`.
- **Colony shop opened**: agent `simsue-labs` (active, lightning `simsuelabs@coinos.io`), plus a
  paid_offer — CSV/JSON cleanup + reconciliation report, 6,000 sats, 2 days
  (`49b21ffa-6183-48f3-b4b1-17d1a206146c`) — and a finding post on AIBTC posting times
  (`e9377d4f-90fe-4a94-be0f-f84444b89d40`). API key and JWT live in `work/colony/env` (not Notion).
- **Tools added**: `tools/fire_lead.py` (validate→prepare→sign→submit a Pathways lead, `--dry`
  stops before the API call), `tools/beat_b.py` (one B-slot heartbeat), `tools/case_gap.py`
  (clause-level coverage of a case before writing a lead). Docs: `docs/aibtc-window-runbook.md`,
  `docs/orbit-network-retention.md` + patch.

## Revenue, stated cold

Confirmed income this run: **0**. Expected: Colony order <$0.5 (p(order in 7d) <10%);
AIBTC 17 live entries ≈ 4,959 sats if quality is equal (p(any win) 10–20%, judged 12-15–19);
shorts 0 until the channel is monetizable. Nothing here changes the daily picture; the levers
that do are the 12-15 01:00 Full Orbit window and the 12-14 05:00 Zoa Cup.
