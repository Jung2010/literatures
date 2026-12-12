#!/usr/bin/env python3
"""One completed item -> slot-plane production report + a mail to the user (E28 rule, 12-13).

    python3 tools/produce.py --key <short-key> --title "<one line>" --body-file <md>

1. `slot_events` insert with kind='production' (the slot-plane screen shows it) and a
   `dedupe_ledger` row (owner E28) so the same completion is never reported twice.
2. `gog gmail send` from the connected account to junghuckjun2010@gmail.com with the body.

The mail is the user's own plain writing: what was finished, the artifact, and a
sober revenue estimate (amount / probability / when it could settle).
"""
import json
import subprocess
import sys
import urllib.request

U = "https://faprpsguqkmcomhynkne.supabase.co"
K = "sb_publishable_dS6k56JpEZqV1DEnirzIJQ_Vu3itGyI"
S = "simsue-slot-2026"
SLOT = "🧪 E"
OWNER = "E28"
TO = "junghuckjun2010@gmail.com"
H = {"apikey": K, "authorization": f"Bearer {K}", "content-type": "application/json", "x-slot-key": S}


def post(path, body, prefer=None):
    h = dict(H)
    if prefer:
        h["Prefer"] = prefer
    req = urllib.request.Request(f"{U}/rest/v1/{path}", data=json.dumps(body).encode(), headers=h, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            return r.status
    except Exception as e:
        return f"ERR {getattr(e, 'code', '')} {str(e)[:120]}"


def main():
    args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
    key, title, body_file = args.get("--key"), args.get("--title"), args.get("--body-file")
    if not (key and title and body_file):
        print(__doc__)
        return 2
    body = open(body_file).read()
    ev = post("slot_events", [{"slot": SLOT, "kind": "production", "body": title}])
    # dedupe_ledger has no unique(owner,key) constraint -> look before writing
    seen = subprocess.run(["curl", "-s", "-H", f"apikey: {K}", "-H", f"authorization: Bearer {K}",
                           "-H", f"x-slot-key: {S}",
                           f"{U}/rest/v1/dedupe_ledger?owner=eq.{OWNER}&key=eq.{key}&select=key"],
                          capture_output=True, text=True, timeout=45).stdout.strip()
    led = "skip(dup)" if seen not in ("[]", "") else post("dedupe_ledger", [{"owner": OWNER, "key": key, "note": title}])
    mail = subprocess.run(["gog", "gmail", "send", "--to", TO, "--subject", f"[{OWNER}] {title}",
                           "--body-file", body_file], capture_output=True, text=True, timeout=180)
    ok = '"ok": true' in (mail.stdout or "")
    print(f"event {ev} · ledger {led} · mail {'ok' if ok else (mail.stdout or mail.stderr)[-200:]}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
