#!/usr/bin/env python3
"""Hashcover / Maxwell check: are 521r "2x", the hybrid "3x", stateless SHRINCS "29x / 20x",
and is the migration "20x slower"?  Exact witness/vsize for a single-key P2MR leaf, then
capacity and small-output counts on today's UTXO census.

Model (same as work/e23/p23/compute.py, stated in the entry):
  1 input, 2 outputs (P2MR 34-byte scriptPubKey) -> 137 B non-witness = 548 WU.
  P2MR script-path witness = item count + each stack element (compact-size prefix + data)
  + leaf script (prefix + script) + control block (1 + 32*m).
  Depth m = 1 for every leaf here (BIP-360 discourages depth-0 trees), key pushes are minimal.
  Signature elements carry no 0xC2 flag in this draft of the comparison; adding one byte each
  changes no ratio below by more than 0.1.
"""
import json, math

NONWIT = 137
CAP_WU = 3_999_100           # usable block weight (4M minus 900)
BLOCK_WU = 4_000_000
LANE_25 = CAP_WU * 0.25
BLOCKS_DAY = 124.0           # 144-block window measured 2026-12-12 05:00 KST
DEPTH = 1
CTRL = 1 + 32 * DEPTH        # 65 B

# --- current UTXO census (bitview.space at block 979,753, 2026-12-12) -------------
TIP = 979_753
COUNT = 161_391_593
SUPPLY = 20_124_001.0711
BANDS = [  # label, count, btc, lower edge in BTC
    ("0",        15_417, 0.0,           0.0),
    ("1-10",     1_032_672, 0.0153,     0.00000001),
    ("10-100",   330_208, 0.0978,       0.0000001),
    ("100-1k",   72_849_453, 370.0084,  0.000001),
    ("1k-10k",   23_500_314, 904.9570,  0.00001),
    ("10k-100k", 25_002_518, 9_098.0159, 0.0001),
    ("100k-1M",  21_509_860, 74_121.3176, 0.001),
    ("1M-10M",   11_920_265, 377_381.4983, 0.01),
    ("10M-100M", 4_154_189, 1_234_997.8246, 0.1),
    ("1-10BTC",  913_410, 2_269_080.1386, 1.0),
    ("10-100BTC", 141_221, 4_580_168.9451, 10.0),
    ("100-1kBTC", 20_216, 5_567_087.4400, 100.0),
    ("1k-10kBTC", 1_769, 3_888_384.3797, 1000.0),
    ("10k-100kBTC", 80, 1_992_396.3544, 10000.0),
    (">100kBTC", 1, 130_010.0784, 100000.0),
]
N90, N98 = 949_683, 7_107_010        # 90% / 98% of value, band-mean interpolation


def cs(n):
    return 1 if n < 253 else (3 if n <= 0xFFFF else 5)


def push(n):
    return (1 + n) if n <= 75 else (2 + n if n <= 255 else 3 + n)


def spend(name, sigs, keys, ops=1, depth=DEPTH):
    """marginal vsize of one 1-in-2-out P2MR script-path spend, and the full tx."""
    leaf = sum(push(k) for k in keys) + ops          # <key>...opcodes
    ctrl = 1 + 32 * depth
    w = 1
    for s in sigs:
        w += cs(s) + s
    w += cs(leaf) + leaf
    w += cs(ctrl) + ctrl
    weight = NONWIT * 4 + w
    return {"name": name, "sig_bytes": sum(sigs), "key_bytes": sum(keys),
            "leaf": leaf, "witness": w, "weight": weight, "vbytes": math.ceil(weight / 4),
            "sigkey": sum(sigs) + sum(keys)}


SIG = {
    "secp256k1 Schnorr": ([64], [32], 1),          # BIP-340 x-only key, CHECKSIG
    "P-521": ([132], [67], 1),                     # 66-byte r||s, 0x02/0x03 + 66-byte x, CHECKSIG
    "P-521/secp256k1 hybrid": ([132, 64], [67, 32], 2),   # both must verify
    "SHRINCS stateful": ([548], [48], 1),
    "SHRINCS stateless": ([5777], [48], 1),
}
rows = {k: spend(k, *v) for k, v in SIG.items()}

print(f"census: block {TIP}, {COUNT:,} outputs, {SUPPLY:,.2f} BTC\n")
hdr = f"{'spend':26} {'sig B':>6} {'key B':>6} {'sig+key':>8} {'witness B':>9} {'WU':>7} {'vB':>6}"
print(hdr); print("-" * len(hdr))
for r in rows.values():
    print(f"{r['name']:26} {r['sig_bytes']:6d} {r['key_bytes']:6d} {r['sigkey']:8d} "
          f"{r['witness']:9d} {r['weight']:7d} {r['vbytes']:6d}")

base = rows["secp256k1 Schnorr"]
p521 = rows["P-521"]
hyb = rows["P-521/secp256k1 hybrid"]
st = rows["SHRINCS stateless"]
sf = rows["SHRINCS stateful"]


def ratio(a, b, field):
    return a[field] / b[field]


print("\n-- Maxwell's ratios, recomputed two ways ------------------------------")
print(f"521r / k1        sig+key {ratio(p521, base, 'sigkey'):5.2f}x   vB {ratio(p521, base, 'vbytes'):5.2f}x"
      f"   (claim 2x)")
print(f"hybrid / k1      sig+key {ratio(hyb, base, 'sigkey'):5.2f}x   vB {ratio(hyb, base, 'vbytes'):5.2f}x"
      f"   (claim 3x)")
print(f"stateless / 521r sig+key {ratio(st, p521, 'sigkey'):5.2f}x   vB {ratio(st, p521, 'vbytes'):5.2f}x"
      f"   (claim 29x)")
print(f"stateless / hyb  sig+key {ratio(st, hyb, 'sigkey'):5.2f}x   vB {ratio(st, hyb, 'vbytes'):5.2f}x"
      f"   (claim 20x)")
print(f"stateful / 521r  sig+key {ratio(sf, p521, 'sigkey'):5.2f}x   vB {ratio(sf, p521, 'vbytes'):5.2f}x")

print("\n-- capacity: 1-in-2-out migration of the 90% head, three mixes --------")
moves = {"no 521r (stateless SHRINCS)": st["weight"],
         "521r available": p521["weight"],
         "521r/k1 hybrid": hyb["weight"]}
cap = {}
for label, wu in moves.items():
    per_block = CAP_WU / wu
    for share in (0.25, 1.0):
        blocks = N90 / (per_block * share)
        cap[(label, share)] = blocks / BLOCKS_DAY
        print(f"  {label:30} {int(share*100):>3}% lane: {per_block*share:8.0f} moves/block "
              f"-> {blocks:8.0f} blocks = {blocks/BLOCKS_DAY:7.2f} days")
print(f"  20x claim check: {cap[('no 521r (stateless SHRINCS)', 0.25)] / cap[('521r available', 0.25)]:.2f}x "
      f"slower with stateless only, {cap[('no 521r (stateless SHRINCS)', 0.25)] / cap[('521r/k1 hybrid', 0.25)]:.2f}x "
      f"against the hybrid, at a 25% lane")

print("\n-- small outputs: UTXOs whose value is below one spend at a fee rate ---")
print(f"{'rate':>6} " + " ".join(f"{k:>18}" for k in rows))
for rate in (10, 50, 200):
    line = f"{rate:>4}sv"
    for r in rows.values():
        fee = r["vbytes"] * rate
        # count outputs with value < fee, walking bands from the bottom at the band mean
        left, n = fee / 1e8, 0        # fee in BTC
        for label, cnt, btc, low in BANDS:
            if cnt == 0:
                continue
            mean = (btc / cnt) if btc > 0 else 0.0
            hi_edge = None
            # the band's upper edge is the next band's lower edge; approximate with mean
            if mean <= 0:
                n += 0
            elif mean < left:
                n += cnt
            else:
                break
        line += f" {n:>18,}"
    print(line)

tot_below = {}
for rate in (10, 50, 200):
    for name, r in rows.items():
        fee = r["vbytes"] * rate
        n = 0
        for label, cnt, btc, low in BANDS:
            mean = (btc / cnt) if cnt else 0
            if mean and mean * 1e8 < fee:
                n += cnt
        tot_below[(name, rate)] = n
print("\n  (counts use the band mean; a band that straddles the fee is not split)")

out = {"tip": TIP, "count": COUNT, "supply": SUPPLY, "rows": rows,
       "ratios": {"p521_vs_k1_sigkey": ratio(p521, base, "sigkey"),
                  "hybrid_vs_k1_sigkey": ratio(hyb, base, "sigkey"),
                  "stateless_vs_p521_sigkey": ratio(st, p521, "sigkey"),
                  "stateless_vs_hybrid_sigkey": ratio(st, hyb, "sigkey"),
                  "p521_vs_k1_vb": ratio(p521, base, "vbytes"),
                  "stateless_vs_p521_vb": ratio(st, p521, "vbytes"),
                  "stateless_vs_hybrid_vb": ratio(st, hyb, "vbytes")},
       "days": {f"{k[0]}|{int(k[1]*100)}%": v for k, v in cap.items()},
       "below_fee": {f"{k[0]}|{k[1]}": v for k, v in tot_below.items()}}
json.dump(out, open("/workspace/work/e23/hashcover/sizes.json", "w"), indent=1)
