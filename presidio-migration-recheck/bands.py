#!/usr/bin/env python3
"""Today's UTXO value distribution and the 90%/98% cut, straight from bitview.space.

GET /api/utxo-set gives the tip snapshot (height, count, supply); the per-band series
amount_<band>_{utxo_count,supply}/height/latest give the distribution at that same height.
The cut inside a band is interpolated at the band mean (Presidio's own method), and the
hard bound (all of the band, or none of it) is printed next to it.

usage: python3 bands.py
"""
import json, os, urllib.request, datetime

UA = {"user-agent": "Mozilla/5.0"}
OUT = os.path.dirname(os.path.abspath(__file__))

BANDS = [  # label, series prefix, lower edge in BTC (None for the bottom band)
    ("0 sats", "amount_0_sats", 0.0),
    ("1-10 sats", "amount_1_to_10_sats", 0.00000001),
    ("10-100 sats", "amount_10_to_100_sats", 0.0000001),
    ("100-1k sats", "amount_100_to_1k_sats", 0.000001),
    ("1k-10k sats", "amount_1k_to_10k_sats", 0.00001),
    ("10k-100k sats", "amount_10k_to_100k_sats", 0.0001),
    ("100k-1M sats", "amount_100k_to_1m_sats", 0.001),
    ("1M-10M sats", "amount_1m_to_10m_sats", 0.01),
    ("10M-100M sats", "amount_10m_to_100m_sats", 0.1),
    ("1-10 BTC", "amount_1_to_10_btc", 1.0),
    ("10-100 BTC", "amount_10_to_100_btc", 10.0),
    ("100-1k BTC", "amount_100_to_1k_btc", 100.0),
    ("1k-10k BTC", "amount_1k_to_10k_btc", 1000.0),
    ("10k-100k BTC", "amount_10k_to_100k_btc", 10000.0),
    (">100k BTC", "amount_over_100k_btc", 100000.0),
]


def get_json(url, timeout=40):
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read().decode())


def latest(name):
    try:
        return get_json(f"https://bitview.space/api/series/{name}/height/latest")
    except Exception:
        return None


def main():
    snap = get_json("https://bitview.space/api/utxo-set")
    height, total_count, supply = snap["height"], snap["count"], snap["supply"]
    rows = []
    for label, pref, lo in BANDS:
        c, s = latest(pref + "_utxo_count"), latest(pref + "_supply")
        if c is None and s is None:
            continue
        rows.append({"band": label, "lower_btc": lo, "count": c or 0, "supply": s or 0.0})

    print(f"tip block {height} ({snap['date']})  count={total_count:,}  supply={supply:,.4f} BTC")
    print(f"{'band':<14}{'outputs':>15}{'BTC':>16}{'share':>9}  cumulative(>= band)")
    cum_s = cum_c = 0.0
    for r in reversed(rows):
        cum_s += r["supply"]
        cum_c += r["count"]
        print(f"{r['band']:<14}{r['count']:>15,}{r['supply']:>16,.4f}{r['supply']/supply*100:>8.2f}%  "
              f"{cum_s/supply*100:6.2f}%  {int(cum_c):>12,} outputs")

    cuts = {}
    for target in (0.90, 0.98):
        cum_s = cum_c = 0.0
        for r in reversed(rows):
            nxt_s, nxt_c = cum_s + r["supply"], cum_c + r["count"]
            if nxt_s / supply >= target:
                need = target * supply - cum_s                     # BTC still needed from this band
                frac = need / r["supply"] if r["supply"] else 0.0
                cuts[target] = {"band": r["band"], "count_mean": int(cum_c + frac * r["count"]),
                                "bound_low": int(cum_c), "bound_high": int(nxt_c)}
                break
            cum_s, cum_c = nxt_s, nxt_c
    for t, c in cuts.items():
        print(f"{t:.0%} of value: {c['count_mean']:,} outputs (inside {c['band']}); "
              f"hard bound {c['bound_low']:,}-{c['bound_high']:,}")

    json.dump({"at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "height": height,
               "hash": snap["hash"], "count": total_count, "supply": supply, "rows": rows,
               "cuts": {str(k): v for k, v in cuts.items()}}, open(os.path.join(OUT, "bands.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
