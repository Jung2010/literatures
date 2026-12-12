#!/usr/bin/env python3
"""Signature-type exposure at the same height index (bitview series)."""
import json, os, urllib.request
UA={"user-agent":"Mozilla/5.0"}
def g(n):
    try: return json.loads(urllib.request.urlopen(urllib.request.Request(
        f"https://bitview.space/api/series/{n}/height/latest",headers=UA),timeout=30).read().decode())
    except Exception: return None
S=["p2pk_utxo_count","p2pk_supply","p2pk_exposed_address_supply","p2pk_reused_address_supply",
   "p2tr_utxo_count","p2tr_supply","p2tr_exposed_address_supply","p2tr_reused_address_supply",
   "p2pkh_utxo_count","p2pkh_supply","p2wpkh_utxo_count","p2wpkh_supply",
   "p2ms_utxo_count","p2ms_supply","p2sh_utxo_count","p2sh_supply","p2wsh_utxo_count","p2wsh_supply",
   "utxo_count","utxo_amount_gini"]
out={}
for s in S:
    v=g(s); out[s]=v
    print(f"{s:<32} {v}")
json.dump(out,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"exposure.json"),"w"),indent=1)
