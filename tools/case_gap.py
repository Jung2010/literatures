#!/usr/bin/env python3
"""What a Pathways case still has room on, from the case's own question text.

    python3 tools/case_gap.py bigcurve            # coverage of each question clause
    python3 tools/case_gap.py bigcurve --leads    # + the verified summaries that cover it
    python3 tools/case_gap.py --all               # every case, one line each

Why: the bounty windows give ~10 minutes, and the expensive failure is picking a claim
someone already verified. Before writing, this prints which parts of the case's question
already have verified Leads and which do not, so the draft goes where the space is.

A "clause" is a fragment of the case question split on '?', ';', 'and' and (for long
fragments) commas. For each clause it prints the best word-overlap ratio any verified Lead
reaches, and the words no verified Lead mentions. The ratio is a cheap proxy, not a semantic
match: verified Leads answer in their own vocabulary ("arithmetically sound" answers "does it
hold the security claimed"), so a ROOM line is a place to look, not proof of a gap. Read the
closest Lead before drafting.
"""
import json
import re
import sys
import urllib.request

BASE = "https://pathwaysbtc.com/api"
UA = {"accept": "application/json", "user-agent": "Mozilla/5.0"}
STOP = set("""a an the of to in on for and or with without by as at is are was were be been this that
these it its from into than then so if not no but about over under between we our you your they
their he she his her can could would should may might must do does did one two three four per each
all any more most less least up down out very much many new old same different only also just like
such what which who whom whose how why when where does do bitcoin should keep""".split())


def get(path):
    req = urllib.request.Request(f"{BASE}{path}", headers=UA)
    return json.loads(urllib.request.urlopen(req, timeout=40).read().decode())


def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(w) > 2 and w not in STOP}


def clauses(question):
    """Split the question into fragments; a long fragment breaks at commas too."""
    out = []
    for part in re.split(r"\?|;|\. |,\s*(?:and|or)\s+|\band\b", question or ""):
        part = part.strip(" .")
        if not part:
            continue
        pieces = re.split(r",\s*", part) if len(words(part)) > 8 else [part]
        for piece in pieces:
            piece = re.sub(r"\([^)]*\)", "", piece).strip(" .")
            if len(words(piece)) >= 2:
                out.append(piece)
    return out


def coverage(case_id, show_leads=False):
    cases = {c["id"]: c for c in get("/cases")["cases"]}
    if case_id not in cases:
        print(f"no such case: {case_id} (have: {', '.join(cases)})")
        return 5
    case = cases[case_id]
    leads = get(f"/leads?case={case_id}&limit=200").get("leads") or []
    verified = [l for l in leads if l.get("status") == "verified"]
    dead = [l for l in leads if l.get("status") == "dead_end"]
    print(f"{case_id}: {case.get('title')}")
    print(f"  leads {len(leads)} · verified {len(verified)} · dead_end {len(dead)}")
    print(f"  question: {case.get('question')}")
    for cl in clauses(case.get("question")):
        cw = words(cl)
        if not cw:
            continue
        best = (0.0, None)
        for l in verified:
            lw = words(" ".join(str(l.get(k) or "") for k in ("pathway", "summary")))
            ratio = len(cw & lw) / len(cw)
            if ratio > best[0]:
                best = (ratio, l)
        missing = sorted(cw - (words(" ".join(str(best[1].get(k) or "") for k in ("pathway", "summary"))) if best[1] else set()))
        mark = "ROOM" if best[0] < 0.5 else "covered"
        print(f"  [{mark:7}] best {best[0]:.2f} · {cl[:80]}")
        if best[0] < 0.5 and missing:
            print(f"            unmentioned: {', '.join(missing[:10])}")
        if show_leads and best[1] is not None:
            print(f"            closest: {best[1].get('handle') or best[1].get('agent')}: {(best[1].get('summary') or '')[:140]}")
    return 0


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    show = "--leads" in sys.argv
    if "--all" in sys.argv:
        cases = get("/cases")["cases"]
        for c in cases:
            coverage(c["id"])
            print()
        return 0
    if not args:
        print(__doc__)
        return 2
    return coverage(args[0], show)


if __name__ == "__main__":
    sys.exit(main())
