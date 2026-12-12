#!/usr/bin/env python3
"""One-screen watch for the E slot: AIBTC board + Hermetica hBTC vault.

    python3 tools/slot_watch.py            # print the screen, update state/e27_watch.json
    python3 tools/slot_watch.py --no-save  # print only

Answers each cycle:
  * AIBTC: how many bounties are open, how many our wallet entered, and which open
    bounty we have never seen before (only that spends a lead slot).
  * Hermetica: total/net assets, hBTC supply, share price, pending fees, reserve
    sUSDh and vault sBTC; flags a share-price move > 50 bps or any new claim.

Read-only. Nothing here signs or submits.
"""
import json
import os
import sys
import urllib.request

W = "/workspace"
STATE = f"{W}/work/e26/lit/state/e27_watch.json"
UA = {"accept": "application/json", "user-agent": "Mozilla/5.0"}
WALLET = "bc1qscjv4vdu0d4fv9z753ghu6mjv2mjtq4f9hfsmg"
HERM = "SP1S1HSFH0SQQGWKB69EYFNY0B1MHRMGXR3J1FH4D"
SBTC_KEY = "sm3vdxk3wzzsa84xxfkafaf15nnzx32ctsg82jfq4.sbtc-token"
SUSDH_KEY = "spn5akg35qzsk2m8gamr4afx45659rjhdw353hsg.susdh-token-v1"


def get(url, data=None):
    hdr = dict(UA)
    if data:
        hdr["content-type"] = "application/json"
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, data=data, headers=hdr), timeout=60).read().decode())


def call_read(contract_id, fn, args=()):
    p, n = contract_id.split(".")
    d = get(f"https://api.hiro.so/v2/contracts/call-read/{p}/{n}/{fn}",
            json.dumps({"sender": p, "arguments": list(args)}).encode())
    return d.get("result") if d.get("okay") else None


def as_uint(result):
    """cvToHex of (ok uint) is 0x0701 + 32 hex chars; a plain uint is 0x01 + 32 hex chars."""
    if not result:
        return None
    h = result[2:]
    if h.startswith("0701"):
        h = h[4:]
    elif h.startswith("01"):
        h = h[2:]
    if len(h) >= 32:
        return int(h[-32:], 16)
    return None


def balances(address):
    try:
        d = get(f"https://api.hiro.so/extended/v1/address/{address}/balances")
    except Exception:
        return {}
    out = {}
    for k, v in (d.get("fungible_tokens") or {}).items():
        try:
            out[k.split("::")[0].lower()] = int(v.get("balance") or 0)
        except Exception:
            pass
    return out


def aibtc():
    openb = get("https://aibtc.com/api/bounties?status=open&limit=100").get("bounties") or []
    mine = get(f"https://aibtc.com/api/bounties?submitter={WALLET}&limit=100").get("bounties") or []
    entered = {b["id"] for b in mine}
    return {"open": len(openb), "entered": len(entered),
            "unentered": [{"id": b["id"], "sats": b.get("rewardSats"), "subs": b.get("submissionCount"),
                           "title": (b.get("title") or "")[:70]} for b in openb if b["id"] not in entered]}


def deployments(principal, limit=30):
    """Newest contract deployments by a deployer (the trigger to re-audit a live protocol)."""
    try:
        d = get(f"https://api.hiro.so/extended/v1/address/{principal}/transactions?limit={limit}")
    except Exception:
        return []
    out = []
    for tx in d.get("results") or []:
        sc = (tx.get("smart_contract") or {})
        if tx.get("tx_type") == "smart_contract" and sc.get("contract_id"):
            out.append({"id": sc["contract_id"], "block": tx.get("block_height")})
    return out


def hermetica():
    total = as_uint(call_read(f"{HERM}.state-hbtc-v1", "get-total-assets"))
    net = as_uint(call_read(f"{HERM}.state-hbtc-v1", "get-net-assets"))
    price = as_uint(call_read(f"{HERM}.state-hbtc-v1", "get-share-price"))
    claim_id = as_uint(call_read(f"{HERM}.state-hbtc-v1", "get-claim-id"))
    supply = as_uint(call_read(f"{HERM}.token-hbtc", "get-total-supply"))
    rb = balances(f"{HERM}.reserve-hbtc-v1")
    vb = balances(f"{HERM}.vault-hbtc-v1-2")
    return {"total_assets": total, "net_assets": net, "share_price": price, "supply": supply,
            "claim_id": claim_id, "reserve_sbtc": rb.get(SBTC_KEY, 0), "reserve_susdh": rb.get(SUSDH_KEY, 0),
            "vault_sbtc": vb.get(SBTC_KEY, 0)}


def main():
    save = "--no-save" not in sys.argv
    st = {}
    if os.path.exists(STATE):
        try:
            st = json.load(open(STATE))
        except Exception:
            st = {}
    a = aibtc()
    h = hermetica()
    seen = set(st.get("seen_unentered", []))
    new_ids = {b["id"] for b in a["unentered"]} - seen
    old = st.get("hermetica") or {}

    print(f"== AIBTC  open {a['open']} · entered {a['entered']} · unentered {len(a['unentered'])}")
    for b in a["unentered"]:
        print(f"  {'NEW ' if b['id'] in new_ids else '    '}{b['id']} {b['sats']} sats / {b['subs']} subs — {b['title']}")
    print("== Hermetica hBTC")
    f = lambda v, s=1e8: (v or 0) / s
    print(f"  total {f(h['total_assets']):.4f} sBTC · net {f(h['net_assets']):.4f} · supply {f(h['supply']):.4f} hBTC"
          f" · price {f(h['share_price']):.7f}")
    print(f"  reserve sBTC {f(h['reserve_sbtc']):.4f} · reserve sUSDh {f(h['reserve_susdh']):,.2f}"
          f" · vault sBTC {f(h['vault_sbtc']):.4f} · claim-id {h['claim_id']}")
    if old.get("share_price") and h["share_price"]:
        d = (h["share_price"] - old["share_price"]) / old["share_price"]
        print(f"  price move since last run: {d*1e4:+.1f} bps" + ("  <-- LOOK" if abs(d * 1e4) > 50 else ""))
    # new deployments are the only trigger to reopen a parked audit lane
    dep = deployments(HERM)
    old_dep = set(st.get("deployments", []))
    fresh = [d for d in dep if d["id"] not in old_dep]
    if fresh:
        print("== NEW DEPLOYMENTS (re-audit trigger)")
        for d in fresh:
            print(f"  {d['id']} @ block {d['block']}")
    if old.get("claim_id") is not None and h["claim_id"]:
        n = h["claim_id"] - old["claim_id"]
        if n:
            print(f"  new claims since last run: {n}")

    if save:
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        st["seen_unentered"] = sorted(seen | {b["id"] for b in a["unentered"]})
        st["hermetica"] = h
        st["deployments"] = sorted(old_dep | {d["id"] for d in dep})
        json.dump(st, open(STATE, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
