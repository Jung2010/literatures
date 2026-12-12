#!/usr/bin/env python3
"""Novelty scan for an AIBTC bounty before firing (E27).

    python3 tools/bounty_scan.py <bounty-id>

Prints: reward/expiry/submission count, the full bounty text, and every existing
submission's message (truncated) with its submitter and time. Use it to decide
whether our intended finding is already covered — B42 measured that our 11 Pathways
leads were all rejected as "repeats of an earlier verified lead", so novelty is the
only thing that pays now.
"""
import json
import sys
import urllib.request

UA = {"accept": "application/json", "user-agent": "Mozilla/5.0"}


def get(url):
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45).read().decode())


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    bid = sys.argv[1]
    b = get(f"https://aibtc.com/api/bounties/{bid}")
    b = b.get("bounty") or b
    print(f"id       {b.get('id')}")
    print(f"title    {b.get('title')}")
    print(f"reward   {b.get('rewardSats')} sats · subs {b.get('submissionCount')} · status {b.get('status')}")
    print(f"expires  {b.get('expiresAt')} · created {b.get('createdAt')}")
    print(f"tags     {b.get('tags')}")
    print("\n--- description ---")
    print((b.get("description") or "")[:4000])
    print("\n--- existing submissions ---")
    subs, off = [], 0
    while True:
        d = get(f"https://aibtc.com/api/bounties/{bid}/submissions?limit=100&offset={off}")
        batch = d.get("submissions") or []
        subs += batch
        if len(batch) < 100:
            break
        off += 100
    print(f"{len(subs)} submissions")
    for s in subs:
        msg = (s.get("message") or "").replace("\n", " ")
        print(f"\n* {s.get('submitterBtcAddress')} · {s.get('createdAt')} · {s.get('contentUrl')}")
        print("  " + msg[:600])
    return 0


if __name__ == "__main__":
    sys.exit(main())
