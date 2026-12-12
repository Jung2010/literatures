#!/usr/bin/env python3
"""Maxwell's P-521 claims tested against P2MR spend sizes, migration capacity and dust, with our own model.

Model (stated so it can be attacked): one P2MR script-path input, depth-1 single-leaf tree, one input,
two P2MR outputs.
  non-witness bytes = 4 (version) + 41 (outpoint 36 + scriptSig len 1 + sequence 4)
                      + 1 (in count) + 2*43 (value 8 + script len 1 + 34-byte P2MR output) + 4 (locktime) = 136
  vB = 136 + witness_bytes/4        (weight = 4*136 + witness)
  witness_bytes = 1 (item count) + sig(s) + script (push key(s) + opcode) + 33 (control block, depth 1)
Run: python3 work/e30/hashcover.py
"""
import json
import math
import urllib.request

UA = {"user-agent": "Mozilla/5.0"}
NON_WITNESS = 136
BLOCK_VB = 1_000_000          # 4,000,000 WU at 4 WU/vB
BLOCKS_DAY = 144


def witness(items, script):
    return 1 + items + script + 33


# --- a. sizes ------------------------------------------------------------------
# sig sizes: Schnorr 64 B; P-521 r||s = 2*66 B; hybrid = P-521 + Schnorr; SHRINCS measured on this box
# (work/e12/shrincs_bench_run2.txt: stateful 548 B, stateless 5,777 B; shrincs-rs @ e4b37e8)
SIG = {"schnorr": 64, "p521": 132, "hybrid": 196, "shrincs_stateful": 548, "shrincs_stateless": 5777}
# key material carried in the leaf script / stack: x-only 32 + CHECKSIG; P-521 compressed 67; SHRINCS pk 32
SCRIPT = {"schnorr": 1 + 32 + 1, "p521": 1 + 67 + 1, "hybrid": 1 + 67 + 1 + 32 + 1 + 1,
          "shrincs_stateful": 1 + 32 + 1, "shrincs_stateless": 1 + 32 + 1}
KEY = {"schnorr": 32, "p521": 67, "hybrid": 67 + 32, "shrincs_stateful": 32, "shrincs_stateless": 32}

rows = {}
for k in SIG:
    wb = witness(SIG[k], SCRIPT[k])
    rows[k] = {"sig": SIG[k], "key": KEY[k], "witness": wb, "vb": NON_WITNESS + wb / 4}
print("== a. one-input, two-output P2MR script-path spend")
print(f"{'type':<18}{'sig B':>7}{'key B':>7}{'witness B':>11}{'vB':>9}")
for k, r in rows.items():
    print(f"{k:<18}{r['sig']:>7}{r['key']:>7}{r['witness']:>11}{r['vb']:>9.2f}")

st = rows["shrincs_stateless"]["witness"]
print("\nratios for stateless SHRINCS (witness B = %d, vB = %.1f):" % (st, rows["shrincs_stateless"]["vb"]))
for k in ("p521", "hybrid", "schnorr"):
    print(f"  vs {k:<8} witness {st/rows[k]['witness']:>5.1f}x | vB {rows['shrincs_stateless']['vb']/rows[k]['vb']:>5.1f}x | "
          f"sig+key {(5777)/(SIG[k]+KEY[k]):>5.1f}x | sig {(5777)/SIG[k]:>5.1f}x")
print("  sig-only of P-521 = 132 -> 5777/132 = %.1fx; sig+key 199 -> %.1fx; hybrid sig+key 295 -> %.1fx"
      % (5777 / 132, 5777 / 199, 5777 / 295))
print("  P-521 vs secp256k1: sig %.2fx, witness %.2fx, vB %.2fx; hybrid: sig %.2fx, witness %.2fx, vB %.2fx"
      % (132 / 64, rows["p521"]["witness"] / rows["schnorr"]["witness"], rows["p521"]["vb"] / rows["schnorr"]["vb"],
         196 / 64, rows["hybrid"]["witness"] / rows["schnorr"]["witness"], rows["hybrid"]["vb"] / rows["schnorr"]["vb"]))
print("  cross-check vs the bounty's/post's figures: stateful ~298 vB -> ours %.1f; stateless ~1,605 vB -> ours %.1f"
      % (rows["shrincs_stateful"]["vb"], rows["shrincs_stateless"]["vb"]))

# --- b. capacity ---------------------------------------------------------------
def snap():
    def g(u):
        return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read().decode())
    s = g("https://bitview.space/api/utxo-set")
    B = [("0", "amount_0_sats"), ("1-10", "amount_1_to_10_sats"), ("10-100", "amount_10_to_100_sats"),
         ("100-1k", "amount_100_to_1k_sats"), ("1k-10k", "amount_1k_to_10k_sats"),
         ("10k-100k", "amount_10k_to_100k_sats"), ("100k-1M", "amount_100k_to_1m_sats"),
         ("1M-10M", "amount_1m_to_10m_sats"), ("10M-100M", "amount_10m_to_100m_sats")]
    bands = []
    for label, pref in B:
        try:
            c = g(f"https://bitview.space/api/series/{pref}_utxo_count/height/latest")
            v = g(f"https://bitview.space/api/series/{pref}_supply/height/latest")
        except Exception:
            continue
        bands.append({"band": label, "count": int(c), "supply": float(v)})
    return s, bands


sn, bands = snap()
N = sn["count"]
print(f"\n== b/c. set at block {sn['height']} ({sn['date']}): {N:,} UTXOs, {sn['supply']:,.2f} BTC")
total_vb_day = BLOCK_VB * BLOCKS_DAY
print(f"{'mix':<18}{'vB/move':>9}{'days@100%':>11}{'days@50%':>10}{'days@25%':>10}")
cap = {}
for k in ("shrincs_stateless", "p521", "hybrid", "schnorr"):
    vb = rows[k]["vb"]
    d = [N * vb / (total_vb_day * s) for s in (1.0, 0.5, 0.25)]
    cap[k] = d
    print(f"{k:<18}{vb:>9.1f}{d[0]:>11.0f}{d[1]:>10.0f}{d[2]:>10.0f}")
print("20x claim: stateless/P-521 = %.2fx by vB, %.2fx by witness, %.2fx by sig only"
      % (rows["shrincs_stateless"]["vb"] / rows["p521"]["vb"],
         st / rows["p521"]["witness"], 5777 / 132))
at_rest = 44598 + 51912029 + 2568547
print(f"at-rest-exposed subset (P2PK+P2TR+P2MS = {at_rest:,} outputs): stateless {at_rest*rows['shrincs_stateless']['vb']/total_vb_day:.0f} d @100%, "
      f"P-521 {at_rest*rows['p521']['vb']/total_vb_day:.0f} d")

# --- c. small outputs ----------------------------------------------------------
EDGE = {"0": (0, 0), "1-10": (1, 10), "10-100": (10, 100), "100-1k": (100, 1000),
        "1k-10k": (1000, 10_000), "10k-100k": (10_000, 100_000), "100k-1M": (100_000, 1_000_000),
        "1M-10M": (1_000_000, 10_000_000), "10M-100M": (10_000_000, 100_000_000)}


def below(threshold_sats):
    """Outputs and sats below a value, bands assumed uniform inside their edges."""
    cnt = val = 0.0
    for b in bands:
        lo, hi = EDGE[b["band"]]
        if hi <= lo:
            if lo <= threshold_sats:
                cnt += b["count"]
                val += b["supply"]
            continue
        if threshold_sats >= hi:
            cnt += b["count"]
            val += b["supply"]
        elif threshold_sats > lo:
            f = (threshold_sats - lo) / (hi - lo)
            cnt += b["count"] * f
            val += b["supply"] * f
    return cnt, val


print("\n== c. outputs a spend cannot pay for (fee = vB x feerate, whole value consumed)")
print(f"{'type':<18}{'vB':>8} | " + " | ".join(f"{r:>4} sat/vB: outputs / BTC" for r in (10, 50, 200)))
strand = {}
for k in ("schnorr", "p521", "hybrid", "shrincs_stateful", "shrincs_stateless"):
    line = f"{k:<18}{rows[k]['vb']:>8.1f} | "
    strand[k] = {}
    for fee in (10, 50, 200):
        th = rows[k]["vb"] * fee
        c, v = below(th)
        strand[k][fee] = {"threshold_sats": round(th), "outputs": round(c), "btc": round(v, 4)}
        line += f"{c/1e6:>8.1f}M / {v:>8.1f} | "
    print(line)

json.dump({"sizes": rows, "set": {"height": sn["height"], "date": sn["date"], "count": N, "supply": sn["supply"]},
           "capacity_days": cap, "strand": strand, "bands": bands},
          open("work/e30/hashcover.json", "w"), indent=1)
print("\nwrote work/e30/hashcover.json")
