#!/usr/bin/env python3
"""One E-slot heartbeat: AIBTC watch + slot-plane survival/event + the Notion survival line.

    python3 tools/beat.py "<note for the screens>" [--no-check]

Does, in order and with one measured KST clock:
  1. `tools/cycle_check.py` (new AIBTC bounties, our entry statuses, Hermetica deployments,
     Immunefi no-KYC diff) and echoes its line.
  2. `slot_events` insert and `slot_survival` upsert on slot-plane, keyed `🧪 E` (the key the
     screen reads; the slot number goes in the note).
  3. Rewrites the `🧪 E<nn> | … 생존 | …` line on the Notion survival page in place, keeping the
     slot number in SLOT_NO (bump it when a new slot takes over).

Run it every 5–10 minutes while the slot is alive.
"""
import json
import subprocess
import sys
import time
import urllib.request

ROOT = "/workspace/literatures"
U = "https://faprpsguqkmcomhynkne.supabase.co"
K = "sb_publishable_dS6k56JpEZqV1DEnirzIJQ_Vu3itGyI"
S = "simsue-slot-2026"
SLOT = "🧪 E"
SLOT_NO = "E28"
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


def notion_e_line():
    """The whole `🧪 E…` survival line as Notion stores it (list marker stripped)."""
    try:
        out = subprocess.run(["notion", "pages", "inspect", NOTION_PAGE], capture_output=True, text=True, timeout=150).stdout
        md = json.loads(out).get("data", {}).get("markdown", "")
    except Exception:
        return None
    for line in md.splitlines():
        s = line.strip()
        if s.startswith("- 🧪 E") and "생존" in s:
            return s[2:].strip()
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
              [{"slot": SLOT, "kst": f"{t} KST", "note": f"{SLOT_NO} · {note}"}],
              "return=representation,resolution=merge-duplicates")

    old = notion_e_line()
    nt = "notion: line not found"
    if old:
        new = f"🧪 {SLOT_NO} \\| {t} KST 생존 \\| {note}"
        try:
            r = subprocess.run(["notion", "pages", "edit", NOTION_PAGE,
                                "--old", old, "--new", new,
                                "--write-request-summary", "E 슬롯 생존신고 시각 갱신(5~10분 주기)"],
                               capture_output=True, text=True, timeout=150)
            nt = "notion: ok" if '"ok": true' in (r.stdout or "") else f"notion: {(r.stdout or '')[-160:]}"
        except Exception as e:
            nt = f"notion: {type(e).__name__}"

    wf = "wf: skipped"
    try:
        r = subprocess.run(["notion", "blocks", "append", E_WORKFLOW, "--markdown", f"- {t} KST {note}",
                            "--write-request-summary", "E 워크플로에 사이클 1줄 기록"],
                           capture_output=True, text=True, timeout=150)
        wf = "wf: ok" if '"ok": true' in (r.stdout or "") else "wf: failed"
    except Exception:
        wf = "wf: error"

    print(f"[{t} KST] event {ev} · survival {sv} · {nt} · {wf}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
