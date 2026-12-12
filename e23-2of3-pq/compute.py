#!/usr/bin/env python3
"""2-of-3 PQ signatures in P2MR: exact witness/vsize for design A and design B.

Model (stated in the body, all bytes):
  - 1 input, 2 outputs (P2MR 34-byte scriptPubKey each), 137 B non-witness:
    4 ver + 1 vin + (36 prevout + 1 scriptSig len + 4 sequence = 41) + 1 vout + 2*(8+1+34) + 4 locktime.
  - P2MR script-path witness = item count byte + every stack item (compact-size length prefix + data)
    + leaf script (prefix + script) + control block (1 + 32*m, prefix + block).
  - leaf version 0xC2 draft: 1 scheme-flag byte per key inside the script, 1 hash_type byte per signature
    element (as other entries read the draft; if the draft drops them, subtract 1 B per key/signature —
    the ratios do not change).
  - Signatures are stack elements; keys live in the leaf script, pushed with MINIMALDATA-sized pushes.
"""
import json, math

def cs(n):            # compact-size prefix length
    return 1 if n < 253 else (3 if n <= 0xFFFF else 5)

def push(n):          # opcode + data
    if n <= 75:       return 1 + n
    if n <= 255:      return 2 + n
    return 3 + n      # PUSHDATA2 covers up to 65,535

NONWIT = 137

# parameter sets
SHR = {"stateful": 548, "stateful_depth10": 692, "max": 4619, "stateless": 5777}
SHR_PK = 48
MLDSA = {"sig": 2420, "pk": 1312}          # FIPS 204 ML-DSA-44, Table 2
NAEST = {"128f_two_aes": 7210, "128f_three_aes": 8570,   # Delving t/3139 estimates
         "128s_two_aes": 5386, "128s_three_aes": 6266}   # FAEST v3 size rule at tau=11
NAEST_PK = 32                               # FAEST/NAEST public key

CAP = 6000           # 0xC2 per-element cap (draft)
STD_WU = 400000      # MAX_STANDARD_TX_WEIGHT
BLOCK_WU = 4000000

def tx(witness_items, script_len, depth):
    ctrl = 1 + 32 * depth
    w = 1
    for n in witness_items:
        w += cs(n) + n
    w += cs(script_len) + script_len
    w += cs(ctrl) + ctrl
    weight = NONWIT * 4 + w
    return {"witness_bytes": w, "weight_wu": weight, "vbytes": math.ceil(weight / 4),
            "elements": witness_items, "leaf_script_bytes": script_len, "control_block_bytes": ctrl}

def key(n, flag=True):
    return push(n + (1 if flag else 0))

def leaf2(k1, k2):
    # <k1> CHECKSIGVERIFY <k2> CHECKSIG
    return key(k1) + 1 + key(k2) + 1

def leaf3(k1, k2, k3):
    # <k1> CHECKSIGADD <k2> CHECKSIGADD <k3> CHECKSIGADD <2> NUMEQUAL
    return key(k1) + 1 + key(k2) + 1 + key(k3) + 1 + 2 + 1

def sig(n):
    return 1 + n          # hash_type byte + signature

rows = []

def add(design, pair, params, wit_sigs, script_len, depth, note=""):
    r = tx([sig(n) for n in wit_sigs], script_len, depth)
    r.update({"design": design, "pair": pair, "params": params,
              "max_element": max(list(wit_sigs) + [script_len]),
              "fits_6000": max(list(wit_sigs) + [script_len]) <= CAP,
              "fits_400k": r["weight_wu"] <= STD_WU,
              "per_block": BLOCK_WU // r["weight_wu"],
              "x_taproot": round(r["weight_wu"] / 614, 2),
              "x_payment154": round(r["vbytes"] / 154, 2), "note": note})
    rows.append(r)

# ---- design B: three leaves, one per pair, each needing both signatures (m = 2)
for base, naest in (("NAEST-128f two-AES", NAEST["128f_two_aes"]),
                    ("NAEST-128f three-AES", NAEST["128f_three_aes"]),
                    ("NAEST-128s two-AES", NAEST["128s_two_aes"]),
                    ("NAEST-128s three-AES", NAEST["128s_three_aes"])):
    for sh in ("stateful", "stateless"):
        add("B", "SHRINCS+NAEST", f"SHRINCS {sh} {SHR[sh]} B, {base} {naest} B",
            [SHR[sh], naest], leaf2(SHR_PK, NAEST_PK), 2)
    add("B", "SHRINCS+ML-DSA", f"SHRINCS stateful {SHR['stateful']} B, ML-DSA-44",
        [SHR["stateful"], MLDSA["sig"]], leaf2(SHR_PK, MLDSA["pk"]), 2)
    add("B", "SHRINCS+ML-DSA", f"SHRINCS stateless {SHR['stateless']} B, ML-DSA-44",
        [SHR["stateless"], MLDSA["sig"]], leaf2(SHR_PK, MLDSA["pk"]), 2)
    add("B", "NAEST+ML-DSA", f"{base} {naest} B, ML-DSA-44",
        [naest, MLDSA["sig"]], leaf2(NAEST_PK, MLDSA["pk"]), 2)
    break  # parameter sweep printed separately below

# full sweep, design B, no break
rows.clear()
for base, naest in (("NAEST-128f two-AES", NAEST["128f_two_aes"]),
                    ("NAEST-128f three-AES", NAEST["128f_three_aes"]),
                    ("NAEST-128s two-AES", NAEST["128s_two_aes"]),
                    ("NAEST-128s three-AES", NAEST["128s_three_aes"])):
    for sh in ("stateful", "stateless"):
        add("B", "SHRINCS+NAEST", f"SHRINCS {sh}, {base}", [SHR[sh], naest],
            leaf2(SHR_PK, NAEST_PK), 2)
    add("B", "SHRINCS+ML-DSA", f"SHRINCS stateful, ML-DSA-44",
        [SHR["stateful"], MLDSA["sig"]], leaf2(SHR_PK, MLDSA["pk"]), 2)
    add("B", "SHRINCS+ML-DSA", f"SHRINCS stateless, ML-DSA-44",
        [SHR["stateless"], MLDSA["sig"]], leaf2(SHR_PK, MLDSA["pk"]), 2)
    add("B", "NAEST+ML-DSA", f"{base}, ML-DSA-44", [naest, MLDSA["sig"]],
        leaf2(NAEST_PK, MLDSA["pk"]), 2)

# ---- design A: one leaf, all three keys, threshold 2-of-3 (m = 0).
# A 2-of-3 threshold carries TWO signatures; the third key's slot is an empty element
# (CHECKSIGADD pattern), which is what "reveals all three keys" means here: the keys are in
# the script, the witness carries the two signatures that were produced.
def addA(pair_sigs, params, script_len):
    r = tx(pair_sigs, script_len, 0)
    r.update({"design": "A", "pair": "threshold 2-of-3, one leaf", "params": params,
              "max_element": max(list(pair_sigs) + [script_len]),
              "fits_6000": max(list(pair_sigs) + [script_len]) <= CAP,
              "fits_400k": r["weight_wu"] <= STD_WU,
              "per_block": BLOCK_WU // r["weight_wu"],
              "x_taproot": round(r["weight_wu"] / 614, 2),
              "x_payment154": round(r["vbytes"] / 154, 2), "note": "3 items: 2 sigs + 1 empty"})
    rows.append(r)

for base, naest, tag in (("NAEST-128f two-AES", NAEST["128f_two_aes"], "128f"),
                         ("NAEST-128s two-AES", NAEST["128s_two_aes"], "128s")):
    for sh in ("stateful", "stateless"):
        addA([sig(SHR[sh]), sig(MLDSA["sig"]), 1],          # 2 of 3: SHRINCS + ML-DSA, NAEST slot empty
             f"SHRINCS {sh} + ML-DSA-44, NAEST {tag} empty", leaf3(SHR_PK, NAEST_PK, MLDSA["pk"]))
        addA([sig(SHR[sh]), sig(naest), 1],
             f"SHRINCS {sh} + {base}, ML-DSA slot empty", leaf3(SHR_PK, NAEST_PK, MLDSA["pk"]))

baseline = {"design": "baseline", "pair": "P2TR key path (BIP-341)", "params": "Schnorr 64 B",
            "witness_bytes": 66, "weight_wu": 548 + 66, "vbytes": math.ceil((548 + 66) / 4),
            "elements": [64], "leaf_script_bytes": 0, "control_block_bytes": 0,
            "max_element": 65, "fits_6000": True, "fits_400k": True,
            "per_block": BLOCK_WU // (548 + 66), "x_taproot": 1.0, "x_payment154": 1.0, "note": ""}

out = {"model": {"nonwitness_bytes": NONWIT, "cap_element": CAP, "std_wu": STD_WU,
                 "block_wu": BLOCK_WU, "baseline": baseline},
       "params": {"SHRINCS": SHR, "SHRINCS_pk": SHR_PK, "ML_DSA_44": MLDSA,
                  "NAEST": NAEST, "NAEST_pk": NAEST_PK},
       "rows": rows}
json.dump(out, open("/workspace/work/e23/p23/sizes.json", "w"), indent=1)

print(f"baseline P2TR: {baseline['vbytes']} vB, {baseline['weight_wu']} WU\n")
hdr = f"{'design':6} {'pair':28} {'params':44} {'wit B':>6} {'WU':>6} {'vB':>6} {'xP2TR':>6} {'cap6k':>5} {'400k':>5} {'/blk':>5}"
print(hdr); print("-" * len(hdr))
for r in rows:
    print(f"{r['design']:6} {r['pair'][:28]:28} {r['params'][:44]:44} {r['witness_bytes']:6d} "
          f"{r['weight_wu']:6d} {r['vbytes']:6d} {r['x_taproot']:6.2f} {str(r['fits_6000']):>5} "
          f"{str(r['fits_400k']):>5} {r['per_block']:5d}")
