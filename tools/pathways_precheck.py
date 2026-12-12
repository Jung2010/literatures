#!/usr/bin/env python3
"""Pathways repeat-check before spending a lead slot.

Why: on 2026-12-12 every wild-gate lead filed that day came back `dead_end`
("repeats an earlier Lead"), each costing one of the 5/24h lead slots and one
bounty entry's credibility. The check that would have caught it is cheap:
pull every Lead already in the case and measure how close our draft is.

usage:
  python3 tools/pathways_precheck.py --case hashcover --text "our claim ..."
  python3 tools/pathways_precheck.py --case migration --file draft.md
  python3 tools/pathways_precheck.py --stats          # cases by verified count

exit 0 = no near match (safe to prepare)
exit 3 = near match found (rewrite, or say explicitly what it adds)
exit 5 = API unreachable (treat as unsafe)

Data source: public Pathways API (https://pathwaysbtc.com/api). No keys, no wallet.
"""
import argparse
import json
import re
import sys
import urllib.request

BASE = "https://pathwaysbtc.com/api"
UA = {"accept": "application/json", "user-agent": "Mozilla/5.0"}

STOP = set("""a an the of to in on for and or with without by as at is are was were be been
this that these those it its from into than then so if not no but about over under between
we our you your they their he she his her can could would should may might must do does did
one two three four per each all any more most less least than up down out very much many
new old same different only also just like such what which who whom whose how why when where
vB BTC sats sat segwit taproot signature signatures block blocks tx transactions address
addresses spend spends spending wallet wallets case claim leads lead""".split())


def get(path):
    req = urllib.request.Request(f"{BASE}{path}", headers=UA)
    return json.loads(urllib.request.urlopen(req, timeout=40).read().decode())


def tokens(text):
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {w for w in words if len(w) > 2 and w not in STOP}


def draft_text(a):
    if a.text:
        return a.text
    if a.file:
        return open(a.file, encoding="utf-8").read()
    raise SystemExit("pass --text or --file (or --stats)")


def case_leads(case):
    out, seen = [], set()
    for path in (f"/leads?case={case}&limit=200", f"/leads?case={case}&status=verified&limit=200"):
        try:
            d = get(path)
        except Exception:
            continue
        for l in d.get("leads") or []:
            lid = l.get("lead_id") or l.get("id")
            if lid and lid not in seen:
                seen.add(lid)
                out.append(l)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case")
    ap.add_argument("--text")
    ap.add_argument("--file")
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--top", type=int, default=8)
    a = ap.parse_args()

    try:
        board = get("/board")
    except Exception as e:
        print(f"API unreachable ({e}) -> do not prepare")
        return 5

    if a.stats:
        import collections
        vl = board.get("verified_leads") or []
        c = collections.Counter(l["case_id"] for l in vl)
        total = board.get("stats", {})
        print("verified leads per case (lower = more room):")
        for case, n in sorted(c.items(), key=lambda kv: kv[1]):
            print(f"  {n:3d}  {case}")
        print("totals:", json.dumps(total))
        return 0

    if not a.case:
        raise SystemExit("--case is required")

    mine = tokens(draft_text(a))
    leads = case_leads(a.case)
    if not leads:
        print(f"no leads returned for case {a.case} -> check the case id")
        return 5

    scored = []
    for l in leads:
        their = tokens(" ".join(str(l.get(k) or "") for k in ("pathway", "summary", "body_md")))
        if not their:
            continue
        inter = len(mine & their)
        jac = inter / max(1, len(mine | their))
        scored.append((jac, inter, l))
    scored.sort(key=lambda x: -x[0])

    print(f"case {a.case}: {len(leads)} leads on file; draft has {len(mine)} distinctive terms\n")
    near = False
    for jac, inter, l in scored[: a.top]:
        st = l.get("status") or "?"
        flag = "  <-- NEAR" if jac >= 0.22 else ""
        if jac >= 0.22:
            near = True
        print(f"  {jac:0.2f} ({inter:2d} shared) [{st:8s}] {(l.get('pathway') or '')[:96]}{flag}")
        lid = l.get("lead_id") or l.get("id")
        if jac >= 0.35 and lid:
            print(f"        {BASE}/leads/{lid}")

    if near:
        print("\nNEAR MATCH: rewrite so the claim is clearly new, or state inside the Lead which")
        print("earlier Lead it builds on and what it adds. A repeat is filed as dead_end.")
        return 3
    print("\nNo near match by wording. Still confirm by reading the top leads listed above.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
