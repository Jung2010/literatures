#!/usr/bin/env python3
"""Re-run Presidio's migration estimate on today's numbers, reproducibly.

Inputs: work/e21/anchors.json (produced by measure.py) + the constants quoted
from Presidio's report (Tables 1-3) + our own measured PQ spend sizes.
Run: python3 work/e21/mxcalc.py
"""
import json, math, urllib.request, datetime

A = json.load(open("work/e21/anchors.json"))
UA = {"accept": "application/json", "user-agent": "Mozilla/5.0"}


def get(u):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read().decode())


if "circulation_btc" not in A:  # blockchair rate-limited; same series from blockchain.info
    tb = get("https://api.blockchain.info/charts/total-bitcoins?timespan=2days&format=json&sampled=false")
    A["circulation_btc"] = tb["values"][-1]["y"]
    A["circulation_source"] = "blockchain.info total-bitcoins, last point"
    json.dump(A, open("work/e21/anchors.json", "w"), indent=1)


# --- 144-block block-production window (mempool.space, 10 blocks per call) -------
def block_window(n=144):
    ts, h = [], A["tip_height"]
    while len(ts) < n:
        page = get(f"https://mempool.space/api/v1/blocks/{h}")
        page = page if isinstance(page, list) else page["blocks"]
        page = [b for b in page if b.get("height")]
        if not page:
            break
        ts += [b["timestamp"] for b in page]
        h = min(b["height"] for b in page) - 1
    ts = sorted(set(ts))[-n:]
    return ts


ts = block_window(144)
interval = (ts[-1] - ts[0]) / (len(ts) - 1)
B = 86400 / interval
print(f"144-block window: {len(ts)} blocks, mean interval {interval:.1f}s -> {B:.1f} blocks/day")

# --- constants from Presidio (April 2026 report, Tables 1-3) --------------------
SHARES = {"p2pkh": 32.87, "p2wpkh": 31.02, "p2sh": 21.25, "p2pk": 8.70, "p2wsh": 5.64}
W = {"p2pkh": 592, "p2wpkh": 272, "p2sh": 560, "p2pk": 460, "p2wsh": 420}
inp = sum(SHARES[k] * W[k] for k in SHARES) / sum(SHARES.values())
OVERHEAD = 212          # version 16 + counts 8 + locktime 16 + one 172 WU output
MOVE = inp + OVERHEAD   # 4 * (206 bytes ... ) -> WU directly
CAP = 4_000_000 - 900   # usable block weight
N90, N98 = 956_830, 5_267_653
SNAP_UTXO = 173_190_000  # May 18 2025 mempool.space snapshot, block 892,385

print(f"value-weighted input {inp:.1f} WU, overhead {OVERHEAD} WU -> move {MOVE:.1f} WU "
      f"(= {MOVE/4:.1f} vB), {CAP/MOVE:.0f} moves/block")


def days(n, share, wu):
    blocks = n / (CAP / wu * share)
    return blocks / B, blocks


print("\nmoves per block by batching (k inputs per tx, one output):")
for k in (1, 10, 100, 1_000):
    wu = inp + OVERHEAD / k + 2
    print(f"  k={k:<5} {wu:7.1f} WU  {CAP/wu:8.0f} moves/block")

print("\n--- first leg: value buckets to P2MR, no batching / batched k=100 ---")
rows = []
for label, n in (("90%", N90), ("97.75%", N98)):
    for share in (1.0, 0.25):
        d1, b1 = days(n, share, MOVE)
        d100, b100 = days(n, share, inp + OVERHEAD / 100 + 2)
        rows.append((label, share, d1, b1, d100))
        print(f"  {label:<7} share {int(share*100):>3}%  unbatched {d1:6.2f} d ({b1:.0f} blocks)"
              f" | batched(100) {d100:6.2f} d")

print("\n--- tail: outputs left after the 97.75% bucket ---")
tail = 162_652_733 - N98          # today's set (blockchain.info, 12-09 06:14Z) minus the 97.75% count
for share in (1.0, 0.25):
    d, b = days(tail, share, MOVE)
    d100, _ = days(tail, share, inp + OVERHEAD / 100 + 2)
    print(f"  {tail:,} outputs, share {int(share*100):>3}%: unbatched {d:8.1f} d ({d/365:.2f} y)"
          f" | batched(100) {d100:8.1f} d")

print("\n--- second leg: spending what we migrated (1-in-2-out vsize, measured) ---")
SPEND = {  # WU per 1-in-2-out spend, from measured signature sizes
    "P2TR key-path (Schnorr 64 B)": 230,
    "P2MR SHRINCS stateful (548 B)": 818,
    "P2MR SHRINCS last leaf (4,619 B)": 4_889,
    "P2MR SHRINCS stateless (5,777 B)": 6_047,
}
for name, wu in SPEND.items():
    d, b = days(N98, 1.0, wu)
    d25, _ = days(N98, 0.25, wu)
    print(f"  {name:<34} {wu:5} WU ({wu/4:5.0f} vB)  {d:6.2f} d / 25%: {d25:6.2f} d")

print("\n--- fee affordability of the dust half (49.12% of the set < 1,000 sats) ---")
dust_n = 0.4912 * 162_652_733
print(f"  {dust_n:,.0f} outputs hold at most {dust_n*1000/1e8:,.1f} BTC "
      f"= {dust_n*1000/1e8/A['circulation_btc']*100:.4f}% of supply")
for rate in (A["fees"]["economyFee"], A["fees"]["fastestFee"]):
    for k, label in ((1, "unbatched"), (100, "batched 100")):
        vB = (inp + OVERHEAD / k + 2) / 4
        print(f"  {rate} sat/vB {label:<11}: {vB:6.1f} vB -> {vB*rate:8.0f} sats per output moved")

print(f"\nanchors: tip {A['tip_height']} ({A['tip_time']}), UTXO count "
      f"{A['utxo_count']:,.0f} at {A['utxo_count_at']}, supply {A['circulation_btc']:,.2f} BTC, "
      f"fees {A['fees']}")
