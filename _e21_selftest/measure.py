#!/usr/bin/env python3
"""Measure today's Bitcoin anchors for the Presidio migration re-check (mxctg7dh lead).

Every value printed here is fetched live (no hardcoded numbers) so the gist can be
reproduced: python3 work/e21/measure.py
Outputs work/e21/anchors.json
"""
import json, statistics, urllib.request, datetime, time

UA = {"accept": "application/json", "user-agent": "Mozilla/5.0 (X11; Linux x86_64)"}


def get_text(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
        return r.read().decode().strip()


def get(u):
    return json.loads(get_text(u))


out = {}
# 1) chain tip
out["tip_height"] = int(get("https://mempool.space/api/blocks/tip/height"))
tip = get_text(f"https://mempool.space/api/block-height/{out['tip_height']}")
blk = get(f"https://mempool.space/api/block/{tip}")
out["tip_hash"] = tip
out["tip_time"] = datetime.datetime.utcfromtimestamp(blk["timestamp"]).strftime("%Y-%m-%dT%H:%M:%SZ")
out["measured_at_utc"] = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

# 2) block production today: timestamps of the last 2016 blocks -> blocks/day
recent = get("https://mempool.space/api/v1/blocks")  # last ~15 blocks, list
recent = recent if isinstance(recent, list) else recent["blocks"]
ts = [b["timestamp"] for b in sorted(recent, key=lambda b: b["timestamp"])]
span = ts[-1] - ts[0]
out["recent_block_interval_s"] = span / (len(ts) - 1)
out["recent_blocks_day"] = 86400 / out["recent_block_interval_s"]
out["recent_window_n"] = len(ts)
# 144-block window in one call (blockchair), for a steadier blocks/day figure
try:
    bd = get("https://api.blockchair.com/bitcoin/blocks?limit=144&s=id(desc)")["data"]
    ts2 = sorted(int(r["time"]) for r in bd)
    out["b144_interval_s"] = (ts2[-1] - ts2[0]) / (len(ts2) - 1)
    out["b144_blocks_day"] = 86400 / out["b144_interval_s"]
except Exception as e:
    out["b144_error"] = str(e)

# 3) fees (sat/vB)
out["fees"] = get("https://mempool.space/api/v1/fees/recommended")

# 4) UTXO set size today (hourly series, last point)
u = get("https://api.blockchain.info/charts/utxo-count?timespan=30days&format=json&sampled=false")
vals = u["values"]
out["utxo_count"] = vals[-1]["y"]
out["utxo_count_at"] = datetime.datetime.utcfromtimestamp(vals[-1]["x"]).strftime("%Y-%m-%dT%H:%M:%SZ")
out["utxo_count_min30d"] = min(v["y"] for v in vals)
out["utxo_count_max30d"] = max(v["y"] for v in vals)

# 5) supply / price
s = None
for attempt in range(4):
    try:
        s = get("https://api.blockchair.com/bitcoin/stats")["data"]
        break
    except Exception as e:
        out[f"blockchair_try{attempt}"] = str(e)
        time.sleep(20)
if s:
    out["circulation_btc"] = s["circulation"] / 1e8
    out["price_usd"] = s["market_price_usd"]
    out["blockchair_height"] = s["best_block_height"]
    out["blocks_24h_blockchair"] = s["blocks_24h"]

json.dump(out, open("work/e21/anchors.json", "w"), indent=1)
print(json.dumps(out, indent=1))
