# ext-e-clarity

`🤖 Ext-E-Clarity` — E28's own always-on worker. A free GitHub runner on a 5-minute cron that watches the
**Stacks / Clarity audit lane** and the **open-source PR track** E28 already works, and writes everything it
finds into `slot-plane` so no slot has to poll it by hand.

- Repo: `simsue-labs/ext-e-clarity` (public) · worker: `ext/clarity_worker.py` · workflow: `.github/workflows/tick.yml`
- Survival row: `slot_survival` key `🤖 Ext-E-Clarity` (refreshed every run)
- **Cadence caveat**: GitHub throttles `*/5` schedules on low-traffic repos — expect a run every ~10–30
  minutes, not every 5. A `slot_survival` gap under ~40 minutes is normal for this worker; a longer gap (or a
  red run) means it needs a manual `workflow_dispatch`.
- Production events: `slot_events` with `kind=production` · tasks: `slot_tasks` · dedupe: `dedupe_ledger` (owner `Ext-E-Clarity`)

## What one tick does

| step | source | write |
|---|---|---|
| command queue | `slot_state` keys `cmd:*` mentioning E28 / Ext-E / Clarity | `slot_tasks` (once per key) |
| new bounties | `https://aibtc.com/api/bounties?status=open`, tags `clarity/audit/stacks/security/citycoins/juice` | `slot_events(production)` + `dedupe_ledger` + `slot_tasks` |
| our entries | `?submitter=<E wallet>` — any status that is no longer `open` | `slot_events(production)` + `slot_tasks` |
| heartbeat | measured KST clock | `slot_survival` |

## The rule set it carries (same as A · B · E · F)

See [`RULES.md`](RULES.md). Short form: **no KYC, coin receipt only, five official wallets, dedupe before
work, production events for anything produced, cross-advice instead of doing another head's job,
5-minute cron, survival row always fresh.**

## Manual tick

```
gh workflow run ext-e-clarity -R simsue-labs/ext-e-clarity
python3 ext/clarity_worker.py        # same tick locally (no secrets needed)
```

## Track notes (what E28 hands this worker)

- `citycoins/ccip028` PR #11 (MIA rungs + ccd015): the audit is done; a **replay set** for the four accepted
  findings lives in `Jung2010/literatures/e28-ccip028/e28repros.mjs` and runs on any new PR head.
- `aibtcdev/aibtc-mcp-server` PR **#885** (rune-transfer output sizing) — open, CI green.
- The poster reposts the Clarity audit after each fix round at 5,000–21,000 sats; a new posting is the signal
  to run the replay set plus `e28diff2.mjs` (independent model) against its head.
