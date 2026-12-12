#!/usr/bin/env python3
"""Immunefi no-KYC program shortlist (E27, verified 12-13 02:3x KST).

The /bug-bounty/ listing embeds every program as JSON in its RSC payload, so no
login and no API key are needed. This parses those objects and prints the programs
that are (a) active (not paused) and (b) KYC-free (`kyc: false`), newest first.

    python3 tools/immunefi_noKYC.py            # markdown table
    python3 tools/immunefi_noKYC.py --json     # raw list

Why it matters for the E slot: a program that does not ask for KYC at payout is the
only Immunefi lane we can actually collect through (the user takes crypto only, no
identity documents). New programs (sorted first) are the least picked-over.
"""
import json
import re
import sys
import urllib.request

URL = "https://immunefi.com/bug-bounty/"
UA = {"user-agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
      "accept": "text/html"}


def fetch():
    h = urllib.request.urlopen(urllib.request.Request(URL, headers=UA), timeout=60).read().decode("utf-8", "ignore")
    return h.replace('\\"', '"').replace('\\\\', '\\')


def objects(h):
    out = []
    for m in re.finditer(r'\{"contentfulId":"', h):
        s = m.start(); depth = 0; i = s; instr = False; esc = False
        while i < len(h):
            c = h[i]
            if instr:
                if esc: esc = False
                elif c == '\\': esc = True
                elif c == '"': instr = False
            else:
                if c == '"': instr = True
                elif c == '{': depth += 1
                elif c == '}':
                    depth -= 1
                    if depth == 0: break
            i += 1
        try:
            out.append(json.loads(h[s:i + 1]))
        except Exception:
            pass
    return out


def main():
    h = fetch()
    seen = {}
    for o in objects(h):
        if o.get("slug") and o.get("project"):
            seen[o["slug"]] = o
    free = [o for o in seen.values() if o.get("kyc") is False and not o.get("pausedAt")]
    free.sort(key=lambda o: o.get("launchDate", ""), reverse=True)
    rows = []
    for o in free:
        t = o.get("tags") or {}
        rows.append({
            "project": o["project"], "slug": o["slug"],
            "maxBountyUsd": o.get("maxBounty"),
            "launchDate": (o.get("launchDate") or "")[:10],
            "updatedDate": (o.get("updatedDate") or "")[:10],
            "languages": t.get("language") or [],
            "ecosystems": t.get("ecosystem") or [],
            "productTypes": t.get("productType") or [],
        })
    if "--json" in sys.argv:
        print(json.dumps(rows, indent=1))
        return 0
    print(f"{len(rows)} active no-KYC programs (source {URL}, fetched now)")
    print("| launch | max $ | project | languages | ecosystems |")
    print("|---|---|---|---|---|")
    for r in rows:
        print(f'| {r["launchDate"]} | {r["maxBountyUsd"] or 0:,} | {r["project"]} | '
              f'{",".join(r["languages"]) or "-"} | {",".join(r["ecosystems"]) or "-"} |')
    return 0


if __name__ == "__main__":
    sys.exit(main())
