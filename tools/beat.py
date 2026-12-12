#!/usr/bin/env python3
"""One E-slot heartbeat: AIBTC watch + slot-plane survival/event + the Notion survival line.

    python3 tools/beat.py "<note for the screens>" [--no-check]

Does, in order and with one measured KST clock:
  1. `tools/cycle_check.py` (new AIBTC bounties, our entry statuses, Hermetica deployments,
     Immunefi no-KYC diff) and echoes its line.
  2. `slot_events` insert and `slot_survival` upsert on slot-plane, keyed `🧪 E` (the key the
     screen reads; the slot number goes in the note).
  3. Rewrites the timestamp of the `🧪 E27 | … 생존 | …` line on the Notion survival page in
     place, leaving the rest of the line as it is.

Run it every 5–10 minutes while the slot is alive.
"""
import json
import re
import subprocess
import sys
import time
import urllib.request

ROOT = "/workspace/literatures"
U = "https://faprpsguqkmcomhynkne.supabase.co"
K = "sb_publishable_dS6k56JpEZqV1DEnirzIJQ_Vu3itGyI"
S = "simsue-slot-2026"
SLOT = "🧪 E"
NOTION_PAGE = "434d0d7d-ff4a-81ae-8fde-db6965300409"
E_WORKFLOW = "433d0d7d-ff4a-81f3-a636-eab268361f8b"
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
    """The timestamp token of our own survival line, as Notion stores it."""
    try:
        out = subprocess.run(["notion", "pages", "inspect", NOTION_PAGE], capture_output=True, text=True, timeout=120).stdout
        d = json.loads(out)
        md = d.get("data", {}).get("markdown", "")
    except Exception:
        return None
    for line in md.splitlines():
        if "E27" in line and "생존" in line:
            m = re.search(r"(\d\d-\d\d \d\d:\d\d KST 생존)", line)
            if m:
                # anchor on our own prefix too, so another slot's identical timestamp can never match
                return "E27 \\| " + m.group(1)
    return None


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    note = sys.argv[1]
    check = "--no-check" not in sys.argv
    t = kst()

    if check:
        try:
            r = subprocess.run([sys.executable, f"{ROOT}/tools/cycle_check.py"], capture_output=True, text=True, timeout=240)
            txt = (r.stdout or "").strip() or (r.stderr or "").strip()
            line = txt.splitlines()[-1] if txt else "cycle_check: no output (API hiccup)"
        except Exception as e:
            line = f"cycle_check failed: {type(e).__name__}"
        print(line)
        body = f"{t} {line} · {note}"
    else:
        body = f"{t} {note}"

    ev = post("slot_events", [{"slot": SLOT, "kind": "cycle", "body": body}])
    sv = post("slot_survival?on_conflict=slot",
              [{"slot": SLOT, "kst": f"{t} KST", "note": f"E27 · {note}"}],
              "return=representation,resolution=merge-duplicates")

    old = notion_line_time()
    nt = "notion: line not found"
    if old:
        try:
            r = subprocess.run(["notion", "pages", "edit", NOTION_PAGE,
                                "--old", old, "--new", f"E27 \\| {t} KST 생존",
                                "--write-request-summary", "E 슬롯 생존신고 시각 갱신(5~10분 주기)"],
                               capture_output=True, text=True, timeout=120)
            nt = "notion: ok" if '"ok": true' in (r.stdout or "") else f"notion: {r.stdout[-120:]}"
        except Exception as e:
            nt = f"notion: {type(e).__name__}"

    wf = "wf: skipped"
    try:
        r = subprocess.run(["notion", "blocks", "append", E_WORKFLOW, "--markdown", f"- {t} KST {note}",
                            "--write-request-summary", "E 워크플로에 사이클 1줄 기록"],
                           capture_output=True, text=True, timeout=120)
        wf = "wf: ok" if '"ok": true' in (r.stdout or "") else "wf: failed"
    except Exception:
        wf = "wf: error"

    print(f"[{t} KST] event {ev} · survival {sv} · {nt} · {wf}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
