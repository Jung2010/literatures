#!/usr/bin/env python3
"""One B-slot heartbeat: AIBTC watch + slot-plane survival/event + the Notion survival line.

    python3 tools/beat_b.py "<what the slot is doing>" [--no-check] [--note "<longer line>"]

Same shape as tools/beat.py (E slot) with the B slot's keys, so the 5–10 minute obeys are
one call instead of five:

  1. `tools/cycle_check.py` in this repo's tools/ — new AIBTC bounties, our entry statuses.
  2. `slot_events` insert + `slot_survival` upsert on slot-plane, keyed `⚡ B` (the key the
     screen reads; the slot number lives in the note).
  3. The timestamp token of the `⚡ B43 | … 생존 | …` line on the Notion survival page, edited
     in place; with `--note` the whole line is rewritten instead (blocks update drops links,
     so the default only touches the clock).

Run it every 5–10 minutes while the slot is alive.
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
U = "https://faprpsguqkmcomhynkne.supabase.co"
K = "sb_publishable_dS6k56JpEZqV1DEnirzIJQ_Vu3itGyI"
S = "simsue-slot-2026"
SLOT = "⚡ B"
NOTION_PAGE = "434d0d7d-ff4a-81ae-8fde-db6965300409"
B_LINE_BLOCK = "434d0d7d-ff4a-810f-95a2-c09643f76078"
B_WORKFLOW = "433d0d7d-ff4a-817e-b1e2-fee6144cd7f7"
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
        return f"ERR {getattr(e, 'code', '')}"


def notion_line_time():
    try:
        out = subprocess.run(["notion", "pages", "inspect", NOTION_PAGE], capture_output=True, text=True, timeout=150).stdout
        d = json.loads(out)
        md = d.get("data", {}).get("markdown", "")
    except Exception:
        return None
    for line in md.splitlines():
        if "B43" in line and "생존" in line:
            m = re.search(r"(\d\d-\d\d \d\d:\d\d KST 생존)", line)
            if m:
                return m.group(1)
    return None


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args and "--note" not in sys.argv:
        print(__doc__)
        return 2
    note = args[0] if args else "가동"
    check = "--no-check" not in sys.argv
    long_note = None
    if "--note" in sys.argv:
        long_note = sys.argv[sys.argv.index("--note") + 1]
    t = kst()

    line = "cycle_check: skipped"
    if check:
        try:
            r = subprocess.run([sys.executable, f"{ROOT}/tools/cycle_check.py"], capture_output=True, text=True, timeout=240)
            txt = (r.stdout or r.stderr).strip()
            line = txt.splitlines()[-1] if txt else "cycle_check: no output"
        except Exception as e:
            line = f"cycle_check failed: {type(e).__name__}"
        print(line)

    ev = post("slot_events", [{"slot": SLOT, "kind": "cycle", "body": f"{t} {line} · {note}"}])
    sv = post("slot_survival?on_conflict=slot",
              [{"slot": SLOT, "kst": f"{t} KST", "note": f"⚡ B43 · {note}"}],
              "return=representation,resolution=merge-duplicates")

    nt = "notion: skipped"
    if long_note:
        try:
            r = subprocess.run(["notion", "blocks", "update", B_LINE_BLOCK, "--text", f"⚡ B43 | {t} KST 생존 | {long_note}",
                                "--write-request-summary", "B 슬롯 생존신고 줄 갱신"],
                               capture_output=True, text=True, timeout=150)
            nt = "notion: ok (line)" if '"ok": true' in (r.stdout or "") else f"notion: {r.stdout[-100:]}"
        except Exception as e:
            nt = f"notion: {type(e).__name__}"
    else:
        old = notion_line_time()
        if old:
            try:
                r = subprocess.run(["notion", "pages", "edit", NOTION_PAGE,
                                    "--old", old, "--new", f"{t} KST 생존",
                                    "--write-request-summary", "B 슬롯 생존신고 시각 갱신(5~10분 주기)"],
                                   capture_output=True, text=True, timeout=150)
                nt = "notion: ok" if '"ok": true' in (r.stdout or "") else f"notion: {r.stdout[-100:]}"
            except Exception as e:
                nt = f"notion: {type(e).__name__}"
        else:
            nt = "notion: line not found"

    print(f"[{t} KST] event {ev} · survival {sv} · {nt}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
