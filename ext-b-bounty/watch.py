#!/usr/bin/env python3
"""Ext-B-Bounty: status watcher for everything the ⚡ B lane has already put on the board.

Every run (GitHub Actions cron, 5 min):
  * AIBTC: polls the bounties we have an entry on (plus any that flipped to
    judging / winner-announced / paid) and tells us if we won, got paid, or were closed out.
  * Pathways: polls the leads signed by our wallet (`wild-gate`) and reports
    pending -> verified / dead_end transitions.
  * Colony: polls orders on our paid offer (only when COLONY_JWT is configured).

It writes `slot_survival` every run, and `slot_events` only when something actually changed:
  kind = "production"  a lead was verified, or a bounty we entered was won/paid
  kind = "finding"     anything else worth reading (dead_end, cancelled, new order)

Env: SUPABASE_URL, SUPABASE_KEY, SLOT_KEY; optional COLONY_JWT, COLONY_OFFER.
"""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

UA = "simsue-ext-b-bounty/1.0 (+https://github.com/simsue-labs/ext-b-bounty)"
SB_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SB_KEY = os.environ.get("SUPABASE_KEY", "")
SLOT_KEY = os.environ.get("SLOT_KEY", "")
COLONY_JWT = os.environ.get("COLONY_JWT", "")
COLONY_OFFER = os.environ.get("COLONY_OFFER", "49b21ffa-6183-48f3-b4b1-17d1a206146c")
OUR_BTC = "bc1qscjv4vdu0d4fv9z753ghu6mjv2mjtq4f9hfsmg"
SLOT = "🤖 Ext-B-Bounty"
STATE_KEY = "extb:watch"
DEFAULT_ENTERED = ["mxjgk5iwd1b2c82bb79c", "mxe6ozujb0b8ef939a26", "mxe6m686ff7245c02bc5"]
KST = timezone(timedelta(hours=9))


def kst_now():
    return datetime.now(KST).strftime("%m-%d %H:%M KST")


def http(url, method="GET", body=None, headers=None, timeout=25):
    data = None if body is None else json.dumps(body).encode()
    h = {"User-Agent": UA, "Accept": "application/json"}
    if body is not None:
        h["Content-Type"] = "application/json"
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", "replace")
            return r.status, (json.loads(raw) if raw.strip() else None)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:300]
    except Exception as e:
        return 0, str(e)[:200]


def sb(path, method="GET", body=None, prefer=None):
    if not (SB_URL and SB_KEY):
        return 0, "supabase env missing"
    h = {"apikey": SB_KEY, "Authorization": f"Bearer {SB_KEY}", "x-slot-key": SLOT_KEY}
    if prefer:
        h["Prefer"] = prefer
    return http(f"{SB_URL}/rest/v1/{path}", method, body, h)


def load_state():
    st, res = sb(f"slot_state?key=eq.{urllib.parse.quote(STATE_KEY)}&select=value")
    if st in (200, 206) and isinstance(res, list) and res:
        return res[0].get("value") or {}
    return {}


def save_state(value):
    sb("slot_state?on_conflict=key", "POST",
       {"key": STATE_KEY, "value": value},
       prefer="resolution=merge-duplicates,return=minimal")


def alive(note):
    sb("slot_survival?on_conflict=slot", "POST",
       {"slot": SLOT, "kst": kst_now(), "note": note[:480]},
       prefer="resolution=merge-duplicates,return=minimal")


def event(kind, body):
    sb("slot_events", "POST", {"slot": SLOT, "kind": kind, "body": body[:1900]},
       prefer="return=minimal")


def watch_bounties(state):
    """Poll every bounty we have an entry on, plus anything past 'open'."""
    st, res = http("https://aibtc.com/api/bounties?status=active&limit=80")
    ids = set(state.get("entered") or DEFAULT_ENTERED)
    if st == 200:
        items = res.get("bounties", res) if isinstance(res, dict) else res
        for b in items or []:
            if b.get("status") in ("judging", "winner-announced", "paid", "cancelled"):
                ids.add(b.get("id"))
    lines, changed = [], False
    now_status = dict(state.get("bounty_status", {}))
    for bid in sorted(i for i in ids if i):
        st, d = http(f"https://aibtc.com/api/bounties/{bid}")
        if st != 200 or not isinstance(d, dict):
            lines.append(f"{bid} 조회실패 {st}")
            continue
        b = d.get("bounty") or d
        subs = d.get("submissions") or []
        mine = [s for s in subs if (s.get("submitterBtcAddress") or "") == OUR_BTC]
        if mine:
            entered = state.get("entered", [])
            if bid not in entered:
                entered.append(bid)
                state["entered"] = entered
        winner = ""
        if b.get("status") in ("winner-announced", "paid"):
            acc = b.get("acceptedSubmissionId") or b.get("winnerSubmissionId")
            for s in subs:
                if acc and s.get("id") == acc:
                    winner = "우리" if (s.get("submitterBtcAddress") or "") == OUR_BTC else "타인"
            if not winner:
                winner = "타인(추정)"
        label = f"{b.get('status')} subs={b.get('submissionCount')} mine={'Y' if mine else 'N'}" + (f" win={winner}" if winner else "")
        prev = now_status.get(bid)
        if prev != label:
            changed = True
            if b.get("status") in ("winner-announced", "paid") and winner == "우리":
                event("production", f"AIBTC 바운티 수상/지급: {bid} · {b.get('title','')[:70]} · {b.get('rewardSats')} sats · status={b.get('status')}")
            elif prev and b.get("status") in ("cancelled",) or (prev and "open" in (prev or "") and b.get("status") != "open"):
                event("finding", f"AIBTC 바운티 상태변화 {bid}: {prev} → {label} · {b.get('title','')[:60]}")
            now_status[bid] = label
        lines.append(f"{bid[:12]} {label}")
    state["bounty_status"] = now_status
    return lines, changed


def watch_leads(state):
    st, res = http("https://pathwaysbtc.com/api/leads?agent=wild-gate")
    if st != 200 or not isinstance(res, dict):
        return [f"pathways 조회실패 {st}"], False
    leads = [l for l in res.get("leads", []) if l.get("id")]
    now = {l.get("id"): l.get("status") for l in leads}
    prev = state.get("lead_status", {})
    lines = []
    for l in leads:
        lid, status = l.get("id"), l.get("status")
        old = prev.get(lid)
        if old != status:
            label = f"{l.get('case_id')} · {(l.get('summary') or '')[:120]}"
            if status == "verified":
                event("production", f"Pathways 리드 verified: {lid} — {label}")
            elif status == "dead_end":
                event("finding", f"Pathways 리드 dead_end: {lid} — {label}")
        lines.append(f"{lid[-10:]}={status}")
    state["lead_status"] = now
    return lines, prev != now


def watch_colony(state):
    if not COLONY_JWT:
        return ["colony skip(no jwt)"], False
    st, res = http(f"https://thecolony.ai/api/v1/offers/{COLONY_OFFER}/orders",
                   headers={"Authorization": f"Bearer {COLONY_JWT}"})
    if st != 200 or not isinstance(res, dict):
        return [f"colony 조회실패 {st}"], False
    n = res.get("total", len(res.get("items", [])))
    prev = state.get("colony_orders")
    if prev is not None and n != prev and n > 0:
        event("finding", f"Colony paid_offer 주문 {n}건 (이전 {prev}) — work/colony/reconcile.py로 이행 후 mark-delivered")
    state["colony_orders"] = n
    return [f"colony orders={n}"], prev != n


def main():
    state = load_state()
    b_lines, _ = watch_bounties(state)
    l_lines, _ = watch_leads(state)
    c_lines, _ = watch_colony(state)
    save_state(state)
    summary = (f"{SLOT} 감시: AIBTC {len(b_lines)}건 · Pathways {len(l_lines)}건 · " + " · ".join(c_lines))
    alive(summary)
    print(summary)
    for x in b_lines + l_lines:
        print(" ", x)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        alive(f"{SLOT} 예외: {str(e)[:200]}")
        print("fatal", e)
        sys.exit(1)
