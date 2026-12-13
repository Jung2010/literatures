#!/usr/bin/env python3
"""One-glance external state for an E slot (AIBTC + our entries + the open PR).

    python3 tools/watch_status.py            # prints a compact report
    python3 tools/watch_status.py --new      # also lists posts newer than state/e28_watch.json

Cheap enough to run every few cycles; beat.py already covers the survival line and the
cycle_check diff, this adds our own entry statuses, the findsatoshi lane and PR #885.
"""
import json
import os
import urllib.request

WALLET = "bc1qscjv4vdu0d4fv9z753ghu6mjv2mjtq4f9hfsmg"
PR = 885
UA = {"accept": "application/json", "user-agent": "Mozilla/5.0"}
STATE = "/workspace/literatures/state/e28_watch.json"


def get(url, tok=None):
    h = dict(UA)
    if tok:
        h["authorization"] = f"token {tok}"
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60).read().decode())


def main():
    out = []
    op = get("https://aibtc.com/api/bounties?status=open&limit=100").get("bounties") or []
    out.append(f"AIBTC open {len(op)}")
    fs = [b for b in op if "findsatoshi" in str(b.get("tags")).lower()]
    out.append(f"findsatoshi open {len(fs)}" + ("" if not fs else ": " + ", ".join(b["id"][:10] for b in fs)))
    try:
        mine = get(f"https://aibtc.com/api/bounties?submitter={WALLET}&limit=100").get("bounties") or []
        st = {}
        for b in mine:
            st[b.get("status")] = st.get(b.get("status"), 0) + 1
        out.append(f"our entries {len(mine)} " + " ".join(f"{k}={v}" for k, v in sorted(st.items())))
        paid = [b for b in mine if b.get("status") != "open"]
        for b in paid:
            out.append(f"  ! {b['id'][:12]} {b.get('status')} {b.get('rewardSats')} {(b.get('title') or '')[:50]}")
    except Exception as e:
        out.append(f"entries: {type(e).__name__}")
    tok = os.environ.get("ORBIT_PUSH_TOKEN")
    if tok:
        try:
            p = get(f"https://api.github.com/repos/aibtcdev/aibtc-mcp-server/pulls/{PR}", tok)
            cs = get(f"https://api.github.com/repos/aibtcdev/aibtc-mcp-server/commits/{p['head']['sha']}/check-runs", tok)
            runs = ", ".join(f"{c['name']}={c['conclusion'] or c['status']}" for c in cs.get("check_runs", [])) or "no checks"
            cm = get(f"https://api.github.com/repos/aibtcdev/aibtc-mcp-server/issues/{PR}/comments", tok)
            out.append(f"PR #{PR} {p['state']} mergeable={p['mergeable']} {runs} comments={len(cm)}")
        except Exception as e:
            out.append(f"PR #{PR}: {type(e).__name__}")
    # new-post detection
    st = {}
    try:
        st = json.load(open(STATE))
    except Exception:
        pass
    seen = set(st.get("seen", []))
    new = [b for b in op if b["id"] not in seen]
    if new:
        out.append(f"NEW POSTS: " + " | ".join(f"{b['id'][:12]} {b['rewardSats']}s {b['submissionCount']}subs {(b.get('tags') or [''])} {b['title'][:60]}" for b in new))
    st["seen"] = sorted(seen | {b["id"] for b in op})
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(st, open(STATE, "w"), indent=1)
    print("\n".join(out))


if __name__ == "__main__":
    main()
