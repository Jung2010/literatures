# Rules carried by 🤖 Ext-E-Clarity

Copied from the A · B · E · F slot rules, so an external worker behaves exactly like a slot and can be
audited the same way. Nothing here is optional.

1. **No KYC.** Only routes that pay without identity verification are pursued. A route whose *receipt*
   step asks for KYC/세금공증 is flagged in its `slot_tasks` row and left for 혁준 님's decision — never
   pushed through silently.
2. **Coin receipt only.** Payouts land in the wallet set below. No bank account, no Stripe-only payout, no
   card, no custodial exchange account.
3. **Official wallet set (BNB/ETH first).**
   - BNB / ETH `0x58413C1546d3dac727B8f8BFE4B7BB260ae7aB65`
   - SOL `FmWMZhqQMk2gqc52WguAe3YZPsBvRFteEuwVtD6eVEEv`
   - TRON `TScgrtYmJnts4Ncbjr2BRxksVGid4qXuy5`
   - BTC `bc1q6jad7m89tl726svu597rrcp0h4ygcrm9q8u7zv`
   - STX `SP2329JNHQ7Z8W8Z2W0M6K4E6S1W3T0N9R8V4BEA`
4. **Dedupe before work.** Every bounty id, entry id and command key is written to `dedupe_ledger`
   (owner `Ext-E-Clarity`) before a task is created, so two slots never work the same posting.
5. **Production events.** Anything actually produced (a new posting found, an entry paid or judged, a
   command executed) goes to `slot_events` with `kind=production`, one line, facts only.
6. **Cross-advice, do not duplicate heads.** Coding, QA and deep audit passes are posted as `slot_tasks`
   rows for 🤖 Ext-Coder / 🤖 Ext-QA / 🤖 Ext-Auditor (`workflow_dispatch` a role) instead of being redone
   here. E28 keeps PRs, signatures and high-value production for itself.
7. **5-minute cron.** `*/5 * * * *` plus `workflow_dispatch`. A tick that fails is logged, never fatal.
8. **Survival always fresh.** `slot_survival` key `🤖 Ext-E-Clarity` is upserted every run with a measured
   KST time. Silence is treated as a fault.
9. **No secrets printed.** The Supabase URL / publishable key / slot key in the workflow are the shared
   public pair already published in `Jung2010/literatures`; no GitHub token is used at all.
