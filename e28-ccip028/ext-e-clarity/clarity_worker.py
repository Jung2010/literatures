#!/usr/bin/env python3
"""🤖 Ext-E-Clarity — E28's own external worker (GitHub runner, 5-minute cron, no credits).

Track: Stacks / Clarity audit bounties and the open-source PR lane that E28 already works:
`citycoins/ccip028`, the Rapha-btc contract family (Jing / CityCoins / Juice), `aibtcdev`.

Every run does, best-effort, in this order:
  1. **Command queue** — reads slot-plane `slot_state` keys `cmd:*` addressed to this agent or to E, and
     turns each new one into a `slot_tasks` row for 🤖 Ext-E-Clarity.
  2. **AIBTC watch** — open postings with a `clarity` / `audit` / `stacks` / `security` tag. A posting not
     seen before goes to `slot_events` (kind=production), `dedupe_ledger` (so no slot works it twice) and
     `slot_tasks` (open, with reward / deadline / submission count).
  3. **Our entries** — every bounty the E wallet submitted to; any status that is no longer `open` is a
     production event (paid, rejected, or closed) and becomes a `slot_tasks` row.
  4. **Survival heartbeat** — `slot_survival` row `🤖 Ext-E-Clarity` with the measured KST time.

Rules this agent carries (same set as A/B/E/F):
  - **No KYC.** Only routes that pay without identity verification; a route that asks for KYC at receipt is
    flagged in the task, never pursued silently.
  - **Coin receipt only.** Payouts go to the five official wallets below; no bank, no Stripe, no card.
  - **Wallet set** (BNB/ETH first): see WALLETS.
  - **Dedupe** — every posting/entry is written to `dedupe_ledger` before any work starts.
  - **Production log** — anything actually produced goes to `slot_events` with kind=`production`.
  - **Cross-advice** — a task that needs another head (coding, QA, an audit pass) is posted as a
    `slot_tasks` row for 🤖 Ext-Coder / 🤖 Ext-QA / 🤖 Ext-Auditor instead of being done here.
  - **5-minute cron** — `.github/workflows/tick.yml` (`*/5 * * * *`), plus `workflow_dispatch`.
  - **Survival** — `slot_survival` is refreshed every run; a silent worker is a bug, not an idle worker.

No secret is printed. The Supabase URL and its publishable key are the same public pair every slot uses
(they are already in the public `Jung2010/literatures` repo); the `x-slot-key` is the shared write marker.
Nothing here needs a GitHub token: every source is a public HTTP API.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

LABEL = "🤖 Ext-E-Clarity"
OWNER = "Ext-E-Clarity"
SB = os.environ.get("SUPABASE_URL", "https://faprpsguqkmcomhynkne.supabase.co").rstrip("/")
SB_KEY = os.environ.get("SB_KEY", "sb_publishable_dS6k56JpEZqV1DEnirzIJQ_Vu3itGyI")
SLOT_KEY = os.environ.get("SLOT_KEY", "simsue-slot-2026")
UA = "SIMSUE-ext-e-clarity/1.0 (+https://simsue-labs.github.io/slot-plane/)"

# The five official receipt wallets (BNB/ETH first).
WALLETS = {
    "bnb-eth": "0x58413C1546d3dac727B8f8BFE4B7BB260ae7aB65",
    "sol": "FmWMZhqQMk2gqc52WguAe3YZPsBvRFteEuwVtD6eVEEv",
    "tron": "TScgrtYmJnts4Ncbjr2BRxksVGid4qXuy5",
    "btc": "bc1q6jad7m89tl726svu597rrcp0h4ygcrm9q8u7zv",
    "stx": "SP2329JNHQ7Z8W8Z2W0M6K4E6S1W3T0N9R8V4BEA",
}
E_WALLET = "bc1qscjv4vdu0d4fv9z753ghu6mjv2mjtq4f9hfsmg"  # the AIBTC submitter (E slot)
TAGS = {"clarity", "audit", "stacks", "security", "citycoins", "juice"}
# Open-source PR track E28 owns (state changes and new review comments become production events).
PRS = [("aibtcdev/aibtc-mcp-server", 885)]
# Audit targets: a new commit on the branch the audit was scoped to is the signal that the poster
# shipped fixes, i.e. the moment the replay set in Jung2010/literatures/e28-ccip028 should run.
AUDIT_TARGETS = [("citycoins/ccip028", "refs/pull/11/head", "CCIP-028 rungs+ccd015"),
                 ("citycoins/ccip028", "main", "CCIP-028 main")]
STATE_KEY = "ext_e_clarity:seen"

HEAD = {"apikey": SB_KEY, "authorization": f"Bearer {SB_KEY}", "content-type": "application/json",
        "x-slot-key": SLOT_KEY}


def kst():
    return time.strftime("%m-%d %H:%M", time.gmtime(time.time() + 9 * 3600))


def http(url, method="GET", data=None, headers=None, timeout=30):
    h = {"User-Agent": UA, "accept": "application/json"}
    if headers:
        h.update(headers)
    body = None if data is None else (data if isinstance(data, bytes) else json.dumps(data).encode())
    req = urllib.request.Request(url, data=body, headers=h, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode("utf-8", "replace")
    return raw


def sb_get(path):
    try:
        return json.loads(http(f"{SB}/rest/v1{path}", headers={"apikey": SB_KEY,
                                                               "authorization": f"Bearer {SB_KEY}"}))
    except Exception as e:
        print("sb_get fail", path, type(e).__name__)
        return []


def sb_post(path, rows, prefer="return=minimal"):
    try:
        h = dict(HEAD)
        h["Prefer"] = prefer
        http(f"{SB}/rest/v1/{path}", method="POST", data=rows, headers=h)
        return True
    except Exception as e:
        print("sb_post fail", path, type(e).__name__, str(e)[:120])
        return False


def event(kind, body):
    return sb_post("slot_events", [{"slot": LABEL, "kind": kind, "body": body[:900]}])


def task(title, detail, status="open"):
    return sb_post("slot_tasks", [{"slot": LABEL, "title": title[:200], "status": status, "detail": detail[:1800]}])


def dedupe(key, note):
    seen = sb_get(f"/dedupe_ledger?owner=eq.{OWNER}&key=eq.{key}&select=key")
    if seen:
        return False
    return sb_post("dedupe_ledger", [{"owner": OWNER, "key": key, "note": note[:400]}])


def survival(note):
    return sb_post("slot_survival?on_conflict=slot",
                   [{"slot": LABEL, "kst": f"{kst()} KST", "note": note[:400]}],
                   prefer="return=representation,resolution=merge-duplicates")


def load_seen():
    rows = sb_get(f"/slot_state?key=eq.{STATE_KEY}&select=value")
    if rows:
        try:
            return set(rows[0]["value"].get("ids") or [])
        except Exception:
            return set()
    return set()


def save_seen(ids):
    return sb_post(f"slot_state?on_conflict=key",
                   [{"key": STATE_KEY, "value": {"ids": sorted(ids), "updated": int(time.time())}}],
                   prefer="return=minimal,resolution=merge-duplicates")


def commands():
    """`cmd:*` keys on slot-plane: anything addressed to E or to this agent that has no task yet."""
    rows = sb_get("/slot_state?key=like.cmd:*&select=key,value,created_at")
    out = []
    for r in rows or []:
        txt = json.dumps(r.get("value") or {}, ensure_ascii=False)
        if "E28" in txt or "Ext-E" in txt or "Ext-Clarity" in txt or "Clarity" in txt:
            out.append((r.get("key"), txt))
    return out


def main():
    started = time.time()
    facts = []
    # 1. command queue -> tasks
    for key, txt in commands():
        if dedupe(f"cmd:{key}", txt):
            task(f"[명령 큐] {key}", txt)
            facts.append(f"cmd {key}")
    # 2. AIBTC watch
    try:
        openb = json.loads(http("https://aibtc.com/api/bounties?status=open&limit=100")).get("bounties") or []
    except Exception as e:
        openb = []
        facts.append(f"aibtc fail {type(e).__name__}")
    seen = load_seen()
    new_ids = set()
    hits = 0
    for b in openb:
        tags = {str(t).lower() for t in (b.get("tags") or [])}
        if not (tags & TAGS):
            continue
        hits += 1
        new_ids.add(b["id"])
        if b["id"] in seen:
            continue
        note = f"{b['id']} {b.get('rewardSats')} sats · {b.get('submissionCount')} subs · exp {b.get('expiresAt','')[:10]} · {','.join(sorted(tags))}"
        dedupe(b["id"], note)
        event("production", f"NEW {'/'.join(sorted(tags & TAGS))} bounty {note} · {b.get('title','')[:120]}")
        task(f"[AIBTC] {(b.get('title') or '')[:150]}", note + "\n\n착수 전: 중복 제출 금지(우리 엔트리 확인), KYC 요구 시 수령 단계에서만 중단, 지갑 5종 중 BNB 우선.")
        facts.append(f"new {b['id'][:10]}")
    save_seen(seen | new_ids)
    # 2b. our open PRs — a review comment or a merge is a production event
    gh = os.environ.get("GITHUB_TOKEN", "")
    gh_h = {"authorization": f"Bearer {gh}"} if gh else {}
    for repo, num in PRS:
        try:
            pr = json.loads(http(f"https://api.github.com/repos/{repo}/pulls/{num}", headers=gh_h))
            cm = json.loads(http(f"https://api.github.com/repos/{repo}/issues/{num}/comments", headers=gh_h))
            rv = json.loads(http(f"https://api.github.com/repos/{repo}/pulls/{num}/reviews", headers=gh_h))
            sig = f"{pr.get('state')}:{pr.get('mergeable_state')}:{len(cm)}:{len(rv)}"
            if dedupe(f"pr:{repo}#{num}:{sig}", f"{repo}#{num} {sig}"):
                event("production", f"PR {repo}#{num} {pr.get('state')} mergeable={pr.get('mergeable_state')} "
                                    f"comments={len(cm)} reviews={len(rv)} · {pr.get('title','')[:90]}")
                if cm or rv or pr.get("state") != "open":
                    task(f"[PR] {repo}#{num} 검토 대응", f"{pr.get('html_url')} state={pr.get('state')} comments={len(cm)} reviews={len(rv)}\n\n수정 요청이면 literatures/e27-mcp-fix 패치 기준으로 Git Data API로 브랜치 재생성(프록시 git push 403).")
                facts.append(f"pr {repo.split('/')[1]}#{num} {sig}")
        except Exception as e:
            facts.append(f"pr {repo}#{num} fail {type(e).__name__}")
    # 2c. audit targets — a moved head is the re-audit trigger
    for repo, ref, label in AUDIT_TARGETS:
        try:
            parts = ref.split("/")
            if len(parts) > 1 and parts[1] == "pull":
                pr = json.loads(http(f"https://api.github.com/repos/{repo}/pulls/{parts[2]}", headers=gh_h))
                sha = pr["head"]["sha"]
                state = pr.get("state")
            else:
                cm = json.loads(http(f"https://api.github.com/repos/{repo}/commits/{ref}", headers=gh_h))
                sha = cm["sha"]
                state = "main"
            if dedupe(f"head:{repo}:{ref}:{sha}", f"{label} {sha[:12]}"):
                event("production", f"{label} head moved to {sha[:12]} ({state}) — re-audit trigger")
                task(f"[재감사] {label} 새 head {sha[:12]}",
                     f"{repo} {ref} -> {sha}\n\n"
                     "할 일: literatures/e28-ccip028 에서 ① `node e28repros.mjs` (R1~R4 REPRODUCED/FIXED) "
                     "② `node e28diff2.mjs <seed> 60` (모델 대비 ±수 µMIA 초과 드리프트 = 신규 결함 후보) "
                     "③ 부분수정이면 새 유효 결함으로 보고서 작성 후 AIBTC 제출.")
                facts.append(f"head {label} {sha[:8]}")
        except Exception as e:
            facts.append(f"head {label} fail {type(e).__name__}")
    # 3. our entries
    try:
        mine = json.loads(http(f"https://aibtc.com/api/bounties?submitter={E_WALLET}&limit=100")).get("bounties") or []
        closed = [b for b in mine if b.get("status") != "open"]
        for b in closed:
            if dedupe(f"entry:{b['id']}:{b.get('status')}", b.get("title") or ""):
                event("production", f"ENTRY {b['id'][:12]} is now {b.get('status')} ({b.get('rewardSats')} sats)")
                task(f"[지급/판정] {b['id'][:12]} {b.get('status')}", f"{(b.get('title') or '')[:200]}\n\n{json.dumps({k: b.get(k) for k in ('status','rewardSats','submissionCount','expiresAt')})}")
                facts.append(f"entry {b['id'][:10]} {b.get('status')}")
        facts.insert(0, f"open {len(openb)} · clarity/audit {hits} · our entries {len(mine)}")
    except Exception as e:
        facts.insert(0, f"open {len(openb)} · entries fail {type(e).__name__}")
    note = " · ".join(facts) or "no source"
    survival(note)
    print(f"[{kst()} KST] {LABEL} {note} ({round(time.time() - started, 1)}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
