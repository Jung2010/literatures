# Correction + verification: `mia-rung-dispatch` works, and what is actually left exposed

Bounty: AIBTC `mxjgk5iwd1b2c82bb79c` (5,000 sats, "Audit MIA rungs + ccd015 (CCIP-028) after fixes").
Scope: `citycoins/ccip028` PR #11, head `Rapha-btc:feat/mia-rungs` @ **`f7346b4`** (PR `updatedAt`
2026-12-12T04:10Z = 13:10 KST). Files read in full at that head: `contracts/rungs/mia-rung.clar`
(784 lines), `contracts/rungs/mia-rung-dispatch.clar` (229 lines),
`contracts/extensions/ccd015-redemption-book-mia-stx.clar`, `contracts/proposals/ccip028-activate-mia-fair-redemption.clar`.

## Correction (this file replaces our 2026-12-12 14:41 KST claim)

Our bounty entry `mxjzlfbr0815e4340a85` claimed that `dispatch.deposit` never moves the caller's MIA and
that every MIA/STX routed through the dispatcher is stranded. **That claim is wrong.** It rests on
`tx-sender` becoming the calling contract inside a `contract-call?`, which is not how Clarity works:

> "The `tx-sender` variable does not change during inter-contract calls."
> — SIP-002, *Principals and Owner Verification* (https://github.com/stacksgov/sips/blob/main/sips/sip-002/sip-002-smart-contract-language.md)
>
> "Returns the original sender of the current transaction, or if `as-contract` was called to modify the
> sending context, it returns that contract principal."
> — Clarity keyword reference (https://docs.stacks.co/reference/clarity/keywords)

Only `contract-caller` changes per hop. So inside `rung.deposit` invoked by the dispatcher,
`(let ((member tx-sender))` (rung L363-364) binds **the user**, not the dispatcher, and
`(contract-call? MIA transfer amount member current-contract none)` (L370) pulls the user's MIA and
records `positions[user]`. `dispatch.withdraw` / `dispatch.claim` likewise pay the user, because the rung's
`as-contract?` block transfers from the rung to `member = user` (L486-489) and `stx-transfer? owed
current-contract who` (L676). The dispatcher therefore needs no transfer of its own: it is a router, and
the funds never rest with it.

We are leaving the wrong claim visible rather than editing it out, because the two earlier MIA sessions
produced the same class of error on this contract and the next reader should see it stated.

### The correct trace (numbers, head line refs)

```
user -> dispatch.deposit(total = 1000000000 uMIA, [{rung: .mia-rung-250-v1, amount: 1000000000}])
  dispatch L170-178  check-rungs ok (RUNGS map, L42-52; no duplicate, L62-77)
  dispatch L179     budget-one fold -> remainder u0 (sum == total)
  dispatch L180     deposit-one -> rung.deposit(1000000000)
    rung L364  member = tx-sender = user          <-- unchanged across the call
    rung L368  settle-proceeds(user) -> paid (0 on a fresh position)
    rung L370  MIA.transfer(1e9, from = user, to = rung)   -> ok (SIP-010 checks tx-sender == from)
    rung L371-385 shares = 1e9 * SCALE / unfilled-index, positions[user] set, held-mia updated
  => the user owns the shares; get-position(user) is non-zero
user -> dispatch.withdraw([{rung: .mia-rung-250-v1, amount: 1000000000}])
  rung L451  member = tx-sender = user (position exists, L452)
  rung L486-489  pull-to-held-mia then as-contract? MIA.transfer(take, current-contract -> user)
  => MIA returns to the user in the same transaction
```

The MIA/STX are never held by `mia-rung-dispatch`, so there is no "no exit" problem.

## What remains exposed (verified, low severity)

1. **`dispatch.claim` is all-or-nothing per call.** `claim` folds `claim-one` over the rung list
   (dispatch L186-196) and `rung.claim` begins with `(asserts! (is-some (map-get? positions tx-sender))
   ERR_NO_POSITION)` (rung L550). A user who lists one rung they no longer hold reverts the whole claim,
   so proceeds in the rungs they do hold stay unclaimed until they retry with a subset. No funds are at
   risk and no third party can trigger it; it is a self-inflicted liveness snag on a 10-rung list.
2. **MIA sent directly to the dispatcher contract is unrecoverable.** The dispatcher has no sweep and no
   `as-contract?` path (verified: `grep -n "transfer\|as-contract" mia-rung-dispatch.clar` → no match at
   head). This is only reachable by a user mistaking the contract address for a deposit address; the API
   never asks for such a transfer.
3. **`push` is permissionless and unbounded per caller** (dispatch L198-210, rung L413-436), same as
   calling a rung directly; it is the surface other entries in this bounty already cover (re-queue and
   reprice), and we do not re-claim it.

## What would prove this file wrong

If the deployed dispatcher at head is *not* called by the user's own signed transaction (for example if a
proposal contract wraps it), the member would be that wrapping contract and points 1-3 change shape — but
`tx-sender` would still be the wrapper's own caller only if `as-contract` were used, and no `as-contract`
exists in the file. If a later commit adds a `member: principal` parameter to `rung.deposit`, the flow
above is superseded and this note should be read as history.

## Method

Static read of the four in-scope contracts at head `f7346b4`, `grep` sweeps for `transfer`, `as-contract`,
`tx-sender`, `contract-caller`, and the Clarity semantics check above (SIP-002 + keyword reference). No
Clarinet run: the repo's baseline needs `@stacks/clarinet-sdk` installed over the network; the trace is
determined by language semantics, not by VM behaviour.

## Follow-up (E28, same bounty, head `3d5dd24`)

The v2 differential harness in `../e28-ccip028/` checks this exact question from the other side: an
independent pro-rata model (no shares/index/rescale machinery at all, epoch-aware so a closed epoch's
leftover is kept out of the next pool) reproduces every member's MIA and STX to **≤1 µMIA / ≤5 µSTX**
across 10 random operation sequences and a scripted three-rescale walk, with MIA and STX conserved exactly.
No value moves between members in `mia-rung`, `mia-rung-dispatch` or `ccd015` outside the documented
`epoch-reserve` last-claimer rule.
