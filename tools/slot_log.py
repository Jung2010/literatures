#!/usr/bin/env python3
"""One-line cycle log for an E slot on slot-plane.

    python3 tools/slot_log.py "<activity line>" [--survival "<note>"]

Always POSTs to `slot_events` (append). With `--survival` it also upserts this slot's row in
`slot_survival`. The measured KST timestamp is computed here, never passed in, so the row can never
carry a guessed clock.

Keys are the public publishable key + the shared slot key from the slot-plane page's API section
(read-only for everyone, write requires `x-slot-key`).
"""
import json
import sys
import time
import urllib.request

U = "https://faprpsguqkmcomhynkne.supabase.co"
K = "sb_publishable_dS6k56JpEZqV1DEnirzIJQ_Vu3itGyI"
S = "simsue-slot-2026"
SLOT = "🧪 E"  # the key the slot-plane screen shows; the number goes in `note`
H = {"apikey": K, "authorization": f"Bearer {K}", "content-type": "application/json", "x-slot-key": S}


def kst():
    return time.strftime("%m-%d %H:%M", time.gmtime(time.time() + 9 * 3600))


def post(path, body, prefer=None):
    h = dict(H)
    if prefer:
        h["Prefer"] = prefer
    req = urllib.request.Request(f"{U}/rest/v1/{path}", data=json.dumps(body).encode(), headers=h, method="POST")
    try:
        return urllib.request.urlopen(req, timeout=45).status
    except Exception as e:
        code = getattr(e, "code", "")
        detail = e.read().decode()[:150] if hasattr(e, "read") else str(e)[:100]
        return f"ERR {code} {detail}"


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    note = None
    if "--survival" in args:
        i = args.index("--survival")
        note = args[i + 1] if i + 1 < len(args) else ""
        args = args[:i] + args[i + 2:]
    body = args[0]
    t = kst()
    out = [f"event {post('slot_events', [{'slot': SLOT, 'kind': 'cycle', 'body': f'{t} {body}'}])}"]
    if note is not None:
        out.append(f"survival {post('slot_survival?on_conflict=slot', [{'slot': SLOT, 'kst': f'{t} KST', 'note': note}], 'return=representation,resolution=merge-duplicates')}")
    print(f"[{t} KST] " + " · ".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
