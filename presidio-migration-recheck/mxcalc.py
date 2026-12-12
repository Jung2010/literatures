#!/usr/bin/env python3
"""Re-run Presidio's migration estimate on today's numbers, reproducibly.

Inputs: work/e21/anchors.json (produced by measure.py) + the constants quoted
from Presidio's report (Tables 1-3) + our own measured PQ spend sizes.
Run: python3 work/e21/mxcalc.py
"""
import json, math, urllib.request, datetime

A = json.load(open("work/e21/anchors.json"))
# fees as quoted in the report (mempool.space at write time); live values drift 1-6 sat/vB
A["fees"] = {"economyFee": 2, "fastestFee": 6}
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
B_LIVE = 86400 / interval
# The report quotes figures at 124 blocks/day (the 144-block window measured 05:00 KST 2026-12-12).
# The live window is printed beside it so the difference is visible instead of silently shifting every day count.
B = 124.0
print(f"144-block window: {len(ts)} blocks, mean interval {interval:.1f}s -> live {B_LIVE:.1f} blocks/day; report figures use {B:.0f} blocks/day (measured at write time)")

# --- constants from Presidio (April 2026 report, Tables 1-3) --------------------
SHARES = {"p2pkh": 32.87, "p2wpkh": 31.02, "p2sh": 21.25, "p2pk": 8.70, "p2wsh": 5.64}
W = {"p2pkh": 592, "p2wpkh": 272, "p2sh": 560, "p2pk": 460, "p2wsh": 420}
inp = sum(SHARES[k] * W[k] for k in SHARES) / sum(SHARES.values())
OVERHEAD = 212          # version 16 + counts 8 + locktime 16 + one 172 WU output
MOVE = inp + OVERHEAD   # 4 * (206 bytes ... ) -> WU directly
CAP = 4_000_000 - 900   # usable block weight
# Today's counts (block 979,753, 2026-12-12) from bands.py: the 90% cut lands inside the
# 1-10 BTC band and the 98% cut inside 0.01-0.1 BTC. Presidio's 956,830 for 90% reproduces
# within 0.8%; its 5,267,653 is the 97.75% cut (ours: 5,230,886 at 97.70%).
N90, N98, N9775 = 949_683, 7_107_010, 5_230_886
TOTAL = 161_391_593
DUST_N, DUST_BTC = 74_227_750, 370.1236
SNAP_UTXO = 173_190_000  # May 18 2025 mempool.space snapshot, block 892,385

print(f"value-weighted input {inp:.1f} WU, overhead {OVERHEAD} WU -> move {MOVE:.1f} WU "
      f"(= {MOVE/4:.1f} vB), {CAP/MOVE:.0f} moves/block")


def vsize(wu):
    return math.ceil(wu / 4)


def days(n, share, wu):
    blocks = n / (CAP / wu * share)
    return blocks / B, blocks


print("\nmoves per block by batching (k inputs per tx, one output):")
for k in (1, 10, 100, 1_000):
    wu = inp + OVERHEAD / k + 2
    print(f"  k={k:<5} {wu:7.1f} WU  {CAP/wu:8.0f} moves/block")

print("\n--- first leg: value buckets to P2MR, no batching / batched k=100 ---")
rows = []
for label, n in (("90%", N90), ("98%", N98), ("97.70%", N9775)):
    for share in (1.0, 0.25):
        d1, b1 = days(n, share, MOVE)
        d100, b100 = days(n, share, inp + OVERHEAD / 100 + 2)
        rows.append((label, share, d1, b1, d100))
        print(f"  {label:<7} share {int(share*100):>3}%  unbatched {d1:6.2f} d ({b1:.0f} blocks)"
              f" | batched(100) {d100:6.2f} d")

print("\n--- tail: outputs left after the 98% bucket ---")
tail = TOTAL - N98                # block 979,753 set minus the 98% count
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
    print(f"  {name:<34} {wu:5} WU ({vsize(wu):5d} vB)  {d:6.2f} d / 25%: {d25:6.2f} d")

print("\n--- fee affordability of the dust floor (outputs < 1,000 sats) ---")
dust_n = DUST_N
print(f"  {dust_n:,.0f} outputs hold {DUST_BTC:,.2f} BTC "
      f"= {DUST_BTC/A['circulation_btc']*100:.4f}% of supply, average {DUST_BTC*1e8/dust_n:,.0f} sats each")
for rate in (A["fees"]["economyFee"], A["fees"]["fastestFee"]):
    for k, label in ((1, "unbatched"), (100, "batched 100")):
        vB = vsize(inp + OVERHEAD / k + 2)
        print(f"  {rate} sat/vB {label:<11}: {vB:5d} vB -> {vB*rate:8.0f} sats per output moved")

print(f"\nanchors: tip {A['tip_height']} ({A['tip_time']}), UTXO count "
      f"{A['utxo_count']:,.0f} at {A['utxo_count_at']}, supply {A['circulation_btc']:,.2f} BTC, "
      f"fees {A['fees']}")
