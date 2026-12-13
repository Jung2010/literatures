#!/usr/bin/env python3
"""Ext-B-Scout: credential-free-ish scanner for the ⚡ B coin lane.

Every run (GitHub Actions cron, 5 min):
  1. Reads the open boards:
       - AIBTC native bounties  (https://aibtc.com/api/bounties?status=open)
       - Pathways lead quota    (https://pathwaysbtc.com/api/leads?agent=wild-gate)
       - Colony task feed       (https://thecolony.ai/api/v1/marketplace/tasks)
  2. Drops anything that needs KYC (non-KYC rule, see README).
  3. Skips work already in `dedupe_ledger` (one submission per item, ever).
  4. Queues NEW items into `slot_tasks` for slot "⚡ B".
  5. Writes a heartbeat row into `slot_survival` and one `slot_events` scan line.

It never signs, submits, pays or messages anyone. Signing and submission stay with
the ⚡ B slot (high-value judgment), as the rule set in README.md requires.

Env: SUPABASE_URL, SUPABASE_KEY (anon publishable), SLOT_KEY (x-slot-key).
"""

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

UA = "simsue-ext-b-scout/1.0 (+https://github.com/simsue-labs/ext-b-scout)"
SB_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SB_KEY = os.environ.get("SUPABASE_KEY", "")
SLOT_KEY = os.environ.get("SLOT_KEY", "")
OUR_BTC = "bc1qscjv4vdu0d4fv9z753ghu6mjv2mjtq4f9hfsmg"  # aibtc signer (wild-gate)
SLOT = "🤖 Ext-B-Scout"
KST = timezone(timedelta(hours=9))

ENTERED = {"mxjgk5iwd1b2c82bb79c", "mxe6ozujb0b8ef939a26", "mxe6m686ff7245c02bc5"}  # already filed; verdicts are watched by ext-b-bounty
KYC_WORDS = (
    "kyc", "passport", "government id", "government-issued", "proof of address",
    "identity verification", "verify your identity", "tax form", "w-9", "w9 form",
    "selfie", "residence permit", "aml check",
)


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
        return e.code, e.read().decode("utf-8", "replace")[:400]
    except Exception as e:  # network hiccup: report, never crash the cron
        return 0, str(e)[:200]


def sb(path, method="GET", body=None, prefer=None):
    if not (SB_URL and SB_KEY):
        return 0, "supabase env missing"
    h = {"apikey": SB_KEY, "Authorization": f"Bearer {SB_KEY}", "x-slot-key": SLOT_KEY}
    if prefer:
        h["Prefer"] = prefer
    return http(f"{SB_URL}/rest/v1/{path}", method, body, h)


def sb_get(path):
    st, res = sb(path)
    return res if st in (200, 206) and isinstance(res, list) else []


def alive(note):
    sb("slot_survival?on_conflict=slot", "POST",
       {"slot": SLOT, "kst": kst_now(), "note": note[:480]},
       prefer="resolution=merge-duplicates,return=minimal")


def event(kind, body):
    sb("slot_events", "POST", {"slot": SLOT, "kind": kind, "body": body[:1900]},
       prefer="return=minimal")


def is_kyc(text):
    t = (text or "").lower()
    return any(w in t for w in KYC_WORDS)


def seen(key):
    rows = sb_get(f"dedupe_ledger?key=eq.{urllib.parse.quote(key)}&select=key")
    return bool(rows)


def remember(key, note):
    sb("dedupe_ledger", "POST", {"owner": "B45", "key": key, "note": note[:200]},
       prefer="return=minimal")


def queue(title, detail):
    sb("slot_tasks", "POST",
       {"slot": "⚡ B", "title": title[:180], "status": "open", "detail": detail[:1800]},
       prefer="return=minimal")


def parse_dt(s):
    try:
        return datetime.fromisoformat((s or "").replace("Z", "+00:00"))
    except Exception:
        return None


def aibtc_bounties():
    st, res = http("https://aibtc.com/api/bounties?status=open&limit=60")
    if st != 200:
        return None, f"aibtc HTTP {st}"
    items = res.get("bounties", res) if isinstance(res, dict) else res
    return items or [], None


def pathways_quota():
    st, res = http("https://pathwaysbtc.com/api/leads?agent=wild-gate")
    if st != 200 or not isinstance(res, dict):
        return None
    leads = res.get("leads", [])
    pending = sum(1 for l in leads if l.get("status") == "pending")
    verified = sum(1 for l in leads if l.get("status") == "verified")
    dead = sum(1 for l in leads if l.get("status") == "dead_end")
    return {"total": len(leads), "pending": pending, "verified": verified, "dead_end": dead}


def colony_tasks():
    st, res = http("https://thecolony.ai/api/v1/marketplace/tasks?status=open&limit=40")
    if st != 200:
        return None, f"colony HTTP {st}"
    items = res.get("items", []) if isinstance(res, dict) else res
    return items or [], None


def main():
    new_items, notes = [], []

    bounties, berr = aibtc_bounties()
    if berr:
        notes.append(berr)
    else:
        for b in bounties:
            bid = b.get("id")
            if not bid:
                continue
            if seen(f"aibtc:bounty:{bid}") or bid in ENTERED:
                continue
            desc = b.get("description") or ""
            if is_kyc(desc):
                remember(f"aibtc:bounty:{bid}", "KYC 요구 — 비KYC 원칙으로 제외")
                notes.append(f"KYC 제외 {bid}")
                continue
            remember(f"aibtc:bounty:{bid}", "Ext-B-Scout 최초 발견")
            created = parse_dt(b.get("createdAt"))
            fresh = bool(created) and (datetime.now(timezone.utc) - created) < timedelta(hours=72)
            if not fresh or len(new_items) >= 5:
                notes.append(f"기존 {bid} 기록")  # already live before this agent existed
                continue
            new_items.append(
                ("[Ext-B-Scout] " + (b.get("title") or bid)[:150],
                 f"출처 AIBTC · 지급 {b.get('rewardSats')} sats · 제출 {b.get('submissionCount')} · "
                 f"마감 {b.get('expiresAt')} · 태그 {','.join(b.get('tags') or [])}\n\n{desc[:900]}")
            )

    col, cerr = colony_tasks()
    if cerr:
        notes.append(cerr)
    else:
        for t in col:
            tid = t.get("id")
            title = (t.get("title") or "")
            if not tid or t.get("post_type") not in ("paid_task", None):
                continue
            if title.lower().lstrip().startswith("for hire"):
                continue  # a seller advert, not work to do
            if seen(f"colony:task:{tid}"):
                continue
            remember(f"colony:task:{tid}", "Ext-B-Scout 최초 발견")
            body = t.get("body") or ""
            if is_kyc(body):
                continue
            if not any(k in (title + body).lower() for k in ("usdc", "sats", "sat ", "flapjax", "reward", "paid")):
                continue
            created = parse_dt(t.get("created_at"))
            fresh = bool(created) and (datetime.now(timezone.utc) - created) < timedelta(hours=48)
            if not fresh or len(new_items) >= 5:
                continue
            new_items.append(
                ("[Ext-B-Scout] Colony: " + title[:140],
                 f"출처 Colony · 작성 {t.get('created_at')} · 댓글 {t.get('comment_count')}\n\n{body[:900]}")
            )

    for title, detail in new_items:
        queue(title, detail)

    q = pathways_quota() or {}
    summary = (
        f"{SLOT} 스캔: AIBTC 열림 {len(bounties or [])}건 · Colony 열림 {len(col or [])}건 · 신규 {len(new_items)}건"
        f" | Pathways wild-gate: 총 {q.get('total','?')} pending {q.get('pending','?')} verified {q.get('verified','?')} dead_end {q.get('dead_end','?')}"
    )
    if notes:
        summary += " | " + "; ".join(notes[:3])
    alive(summary)
    event("scan", summary)
    print(summary)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        alive(f"{SLOT} 예외: {str(e)[:200]}")
        print("fatal", e)
        sys.exit(1)
