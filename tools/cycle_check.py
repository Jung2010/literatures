#!/usr/bin/env python3
"""E-slot cycle check: everything the slot must notice, printed only when it changes.

    python3 tools/cycle_check.py [--wait 240]

Checks per cycle:
  1. AIBTC open bounties: new ids (the only thing worth a lead slot) and our entry statuses.
  2. Hermetica: new contract deployments by the team (re-audit trigger) + share price move.
  3. Immunefi no-KYC program list: programs added or dropped since the snapshot.

State: state/e27_cycle.json. Prints one line when nothing changed (heartbeat).
"""
import json
import os
import sys
import time
import urllib.request

W = "/workspace"
STATE = f"{W}/work/e26/lit/state/e27_cycle.json"
SNAP = f"{W}/work/e26/lit/e27-arkadiko/immunefi-noKYC-20261213.json"
UA = {"accept": "application/json", "user-agent": "Mozilla/5.0"}
WALLET = "bc1qscjv4vdu0d4fv9z753ghu6mjv2mjtq4f9hfsmg"
HERM = "SP1S1HSFH0SQQGWKB69EYFNY0B1MHRMGXR3J1FH4D"


def get(url):
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45).read().decode())


def now_kst():
    return time.strftime("%H:%M", time.gmtime(time.time() + 9 * 3600))


def load():
    try:
        return json.load(open(STATE))
    except Exception:
        return {}


def save(st):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(st, open(STATE, "w"), indent=1)


def aibtc(st):
    out = []
    openb = get("https://aibtc.com/api/bounties?status=open&limit=100").get("bounties") or []
    seen = set(st.get("aibtc_open", []))
    for b in openb:
        if b["id"] not in seen:
            tags = b.get("tags") or []
            tagtxt = (",".join(tags) if isinstance(tags, list) else str(tags))[:40]
            fs = " [FINDSATOSHI]" if "findsatoshi" in str(tags).lower() else ""
            out.append(f"NEW BOUNTY{fs} {b['id']} {b.get('rewardSats')} sats · {b.get('submissionCount')} subs · "
                       f"{tagtxt} · {(b.get('title') or '')[:60]}")
    mine = get(f"https://aibtc.com/api/bounties?submitter={WALLET}&limit=100").get("bounties") or []
    st["aibtc_open"] = [b["id"] for b in openb]
    st["aibtc_status"] = {b["id"]: b.get("status") for b in mine}
    return out


def hermetica(st):
    out = []
    try:
        d = get(f"https://api.hiro.so/extended/v1/address/{HERM}/transactions?limit=30")
    except Exception:
        return ["hermetica: deployment list unavailable"]
    seen = set(st.get("herm_deployments", []))
    for tx in d.get("results") or []:
        sc = tx.get("smart_contract") or {}
        cid = sc.get("contract_id")
        if tx.get("tx_type") == "smart_contract" and cid and cid not in seen:
            out.append(f"NEW DEPLOYMENT {cid} @ {tx.get('block_height')}")
            seen.add(cid)
    st["herm_deployments"] = sorted(seen)
    try:
        p, n = "SP1S1HSFH0SQQGWKB69EYFNY0B1MHRMGXR3J1FH4D.state-hbtc-v1".split(".")
        r = get(f"https://api.hiro.so/v2/contracts/call-read/{p}/{n}/get-share-price")
        # handle call-read POST separately below
    except Exception:
        pass
    return out


def share_price(st):
    p, n = f"{HERM}.state-hbtc-v1".split(".")
    body = json.dumps({"sender": p, "arguments": []}).encode()
    req = urllib.request.Request(f"https://api.hiro.so/v2/contracts/call-read/{p}/{n}/get-share-price",
                                 data=body, headers={**UA, "content-type": "application/json"})
    d = json.loads(urllib.request.urlopen(req, timeout=45).read().decode())
    if not d.get("okay"):
        return None
    h = d["result"][2:]
    if h.startswith("0701"):
        h = h[4:]
    return int(h[-32:], 16)


def immunefi(st):
    out = []
    try:
        h = urllib.request.urlopen(urllib.request.Request("https://immunefi.com/bug-bounty/",
                                                          headers={"user-agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/120",
                                                                   "accept": "text/html"}), timeout=60).read().decode("utf-8", "ignore")
    except Exception:
        return ["immunefi: list unavailable"]
    import re
    h = h.replace('\\"', '"').replace('\\\\', '\\')
    slugs = set()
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
            o = json.loads(h[s:i + 1])
            if o.get("kyc") is False and not o.get("pausedAt"):
                slugs.add(o["slug"])
        except Exception:
            pass
    old = set(st.get("immunefi_nokyc", []))
    if old:
        for s in sorted(slugs - old):
            out.append(f"NEW no-KYC program: {s}")
        for s in sorted(old - slugs):
            out.append(f"dropped no-KYC program: {s}")
    st["immunefi_nokyc"] = sorted(slugs)
    return out


def main():
    st = load()
    changes = []
    for fn in (aibtc, hermetica, immunefi):
        try:
            changes += fn(st)
        except Exception as e:
            changes.append(f"{fn.__name__}: {type(e).__name__}")
    try:
        p = share_price(st)
        old = st.get("share_price")
        if p and old:
            bps = (p - old) / old * 1e4
            if abs(bps) > 50:
                changes.append(f"HERMETICA share price {bps:+.1f} bps ({old/1e8:.7f} -> {p/1e8:.7f})")
        if p:
            st["share_price"] = p
    except Exception:
        pass
    save(st)
    print(f"[{now_kst()} KST] " + ("; ".join(changes) if changes else "no change · open "
          f"{len(st.get('aibtc_open', []))} bounties · entries {len(st.get('aibtc_status', {}))}"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
