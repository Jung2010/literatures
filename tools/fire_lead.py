#!/usr/bin/env python3
"""File one Pathways Lead with the AIBTC wallet: validate -> prepare -> sign -> submit.

B43, 2026-12-13. Written because the 05:48/14:50 KST bounty windows leave no room to
debug: `pway_submit.py` posts whatever payload it is handed, and the API rejects a lead
that is missing `pathway` (400, verified 04:07 KST today), which would burn a window.

usage
  python3 tools/fire_lead.py lead.json            # prepare + sign + submit (a lead slot)
  python3 tools/fire_lead.py lead.json --dry      # prepare + sign only, never POST /api/leads

lead.json (the file the window writes):
  {
    "case_id": "hashcover",
    "pathway": "Hashcover with P-521 kept optional",
    "summary": "one sentence, 10-280 chars",
    "body_md": "claim, reasoning, tradeoffs, what argues against it (40-8000 chars)",
    "evidence": [{"kind": "url", "label": "Delving post 12", "value": "https://..."}]
  }

Limits the API enforces (reflected here so the window fails fast, not at 15 minutes in):
  one lead / 15 min / wallet, 5 / 24 h, 2 / case / 24 h; the prepared envelope is valid
  for 10 minutes and works once.

Prints the lead id and status, and exits 0 only when the API accepted the lead.
"""
import json
import subprocess
import sys
import urllib.error
import urllib.request

W = "/workspace"
HANDLE = "wild-gate"
BASE = "https://pathwaysbtc.com/api"
NODE = f"{W}/work/node-v22.14.0-linux-x64/bin/node"
SIGNER_CWD = f"{W}/work/aibtc"
SIGNER = "e12_sign_bip322.mjs"
KEYS = f"{W}/work/aibtc/.env"
UA = {"accept": "application/json", "content-type": "application/json",
      "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"}


def http(method, url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            return e.code, json.loads(raw or "{}")
        except json.JSONDecodeError:
            return e.code, {"raw": raw[:800]}


def signer_address():
    """p2wpkh address of the AIBTC WIF, using the helpers the submit scripts already use."""
    ns = {}
    src = open(f"{W}/work/e12/pway_submit.py").read().split("def main()")[0]
    exec(compile(src, "pway_submit_helpers", "exec"), ns)
    key = ns["wif_to_key"](ns["load_env"]()["AIBTC_BTC_WIF"])
    return ns["p2wpkh"](key.public_key.format(compressed=True))


def validate(lead):
    problems = []
    if "pathway" not in lead or not str(lead.get("pathway", "")).strip():
        problems.append("pathway is required by /api/leads/prepare (400 without it)")
    case = lead.get("case_id")
    if not case:
        problems.append("case_id is required")
    summary = str(lead.get("summary", ""))
    if not 10 <= len(summary) <= 280:
        problems.append(f"summary must be 10-280 chars (is {len(summary)})")
    body = str(lead.get("body_md", ""))
    if not 40 <= len(body) <= 8000:
        problems.append(f"body_md must be 40-8000 chars (is {len(body)})")
    ev = lead.get("evidence") or []
    if not 1 <= len(ev) <= 10:
        problems.append(f"evidence needs 1-10 items (has {len(ev)})")
    for e in ev:
        if e.get("kind") not in ("url", "txid", "hash", "analysis", "archive", "file", "signature"):
            problems.append(f"evidence kind {e.get('kind')!r} is not one the API names")
        if not e.get("value"):
            problems.append("an evidence item has no value")
    return problems


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    lead = json.load(open(sys.argv[1]))
    dry = "--dry" in sys.argv
    problems = validate(lead)
    if problems:
        print("NOT PREPARED:")
        for p in problems:
            print("  -", p)
        return 3

    addr = signer_address()
    payload = {"handle": HANDLE, "signer": addr, "lead": lead}
    st, prep = http("POST", f"{BASE}/leads/prepare", payload)
    print("prepare", st)
    if st != 200:
        print(json.dumps(prep)[:600])
        return 1

    msg_path = f"{W}/work/e12/_lead_msg.txt"
    open(msg_path, "w").write(prep["signed_message"])
    r = subprocess.run([NODE, SIGNER, msg_path], cwd=SIGNER_CWD, capture_output=True, text=True)
    if r.returncode != 0 or not r.stdout.strip():
        print("sign failed:", r.stderr[-400:])
        return 1
    sig = r.stdout.strip()
    print("signed", len(sig), "chars; lead_sha256", prep.get("lead_sha256"))

    if dry:
        json.dump({"prepared": prep, "signature": sig}, open(f"{W}/work/e12/_lead_dry.json", "w"))
        print("dry run: prepared and signed, POST /api/leads NOT called")
        return 0

    envelope = dict(prep["envelope"])
    envelope["signature"] = sig
    st2, res = http("POST", f"{BASE}/leads", envelope)
    print("submit", st2, json.dumps(res)[:600])
    out = f"{W}/work/e12/_lead_{res.get('lead_id', 'unknown')}.json"
    json.dump({"lead": lead, "prepared": prep, "signature": sig,
               "submit_status": st2, "submit": res}, open(out, "w"), indent=1)
    print("saved", out)
    return 0 if st2 in (200, 201) else 1


if __name__ == "__main__":
    sys.exit(main())
