#!/usr/bin/env python3
"""SIMSUE credit-free watcher (runs on GitHub Actions, no secrets).

Checks, with public endpoints only:
  1. FurlPay hackathon submissions — re-POSTs any of our 4 entries that vanished.
  2. AIBTC active bounties — records count + ids, flags ids not seen in state/.
  3. GNOT chain height/balance probe (rpc.gno.land abci_info).
Writes state/latest.json (committed back by the workflow) and prints a summary.

Usage: python3 scripts/watch.py [--no-post]   (--no-post = read-only dry run)
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "state")
UA = {"User-Agent": "simsue-labs-watch/1.0"}

FURLPAY = "https://furlpay.com/api/hackathon/submissions"
AIBTC = "https://aibtc.com/api/bounties?status=active&limit=100"
GNOT = "https://rpc.gno.land/abci_info?"
OURS = ["MeterGate", "MeterKit", "Chip", "LedgerLens"]


def get(url, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode()


def post(url, body, timeout=30):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={**UA, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode()[:300]
    except Exception as e:
        return getattr(e, "code", "ERR"), str(e)[:300]


def furlpay(do_post=True):
    out = {"ok": False, "present": [], "missing": [], "reposted": []}
    try:
        _, body = get(FURLPAY)
        present = sorted({s.get("projectName") for s in json.loads(body).get("submissions", [])})
        out["present"] = present
        out["missing"] = [p for p in OURS if p not in present]
        out["ok"] = not out["missing"]
        if out["missing"] and do_post:
            payload = json.load(open(os.path.join(ROOT, "config", "furlpay.json")))["submissions"]
            for entry in payload:
                if entry["projectName"] in out["missing"]:
                    code, txt = post(FURLPAY, entry)
                    out["reposted"].append({"name": entry["projectName"], "code": code})
            _, body = get(FURLPAY)
            out["present_after"] = sorted({s.get("projectName") for s in json.loads(body).get("submissions", [])})
    except Exception as e:
        out["error"] = str(e)[:200]
    return out


def aibtc():
    out = {"ok": False}
    try:
        _, body = get(AIBTC)
        d = json.loads(body)
        bs = d if isinstance(d, list) else d.get("bounties", [])
        ids = [b.get("id") for b in bs if isinstance(b, dict)]
        out.update(ok=True, active=len(ids), ids=ids[:200])
        prev_path = os.path.join(STATE, "aibtc_seen.json")
        seen = set()
        if os.path.exists(prev_path):
            seen = set(json.load(open(prev_path)).get("ids", []))
        out["new"] = [i for i in ids if i not in seen]
        with open(prev_path, "w") as f:
            json.dump({"ids": sorted(set(ids) | seen)[-500:]}, f)
    except Exception as e:
        out["error"] = str(e)[:200]
    return out


def gnot():
    out = {"ok": False}
    try:
        _, body = get(GNOT)
        out.update(ok=True, reachable=True, sample=body[:120])
    except Exception as e:
        out["error"] = str(e)[:200]
    return out


def main():
    do_post = "--no-post" not in sys.argv
    os.makedirs(STATE, exist_ok=True)
    res = {
        "at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "furlpay": furlpay(do_post),
        "aibtc": aibtc(),
        "gnot": gnot(),
    }
    with open(os.path.join(STATE, "latest.json"), "w") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: (v if k != "aibtc" else {kk: vv for kk, vv in v.items() if kk != "ids"})
                      for k, v in res.items()}, ensure_ascii=False, indent=1))
    problems = []
    if not res["furlpay"].get("ok"):
        problems.append("furlpay missing: %s" % res["furlpay"].get("missing"))
    if res["aibtc"].get("new"):
        problems.append("aibtc new: %s" % res["aibtc"]["new"])
    if problems:
        print("ALERT " + " | ".join(problems))


if __name__ == "__main__":
    main()
