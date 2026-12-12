#!/usr/bin/env python3
"""Sign a message with the AIBTC BTC key (BIP-137) and query findsatoshi's verifier.

    python3 tools/fs_probe.py "message"            # sign + POST /api/genesis/verify
    python3 tools/fs_probe.py --raw "message"      # print the signature only

Why: the findsatoshi Case `sharpen-the-verifier` pays 500 sats (+500 follow-up) for each
distinct, reproducible lie of their signature checker. The checker only reports
`names_findsatoshi` for a *valid* recoverable (BIP-137) signature, so every probe needs a
real signature from a key we control. Our key is not in the Genesis Keyring, so
`keyring_match` is always null — exactly what we want: any `valid_signature: true` plus a
truthy `names_findsatoshi` on a string that does not name the site is a false positive.

Signing uses bitcoinjs-message + ecpair + tiny-secp256k1 from work/aibtc/node_modules and the
WIF in work/aibtc/.env; nothing is written to disk.
"""
import json
import subprocess
import sys
import urllib.request

NODE = "/workspace/work/node/bin/node"
NM = "/workspace/work/aibtc/node_modules"
ENV = "/workspace/work/aibtc/.env"
URL = "https://findsatoshi.work/api/genesis/verify"

JS = r"""
const fs=require('fs');
const bm=require('NM/bitcoinjs-message');
const {ECPairFactory}=require('NM/ecpair');
const ecc=require('NM/tiny-secp256k1');
const env=Object.fromEntries(fs.readFileSync('ENV','utf8').trim().split('\n').map(l=>{const i=l.indexOf('=');return [l.slice(0,i),l.slice(i+1)];}));
const ECPair=ECPairFactory(ecc);
const kp=ECPair.fromWIF(env.AIBTC_BTC_WIF);
process.stdout.write(bm.sign(process.argv[1],Buffer.from(kp.privateKey),kp.compressed).toString('base64'));
""".replace("NM", NM).replace("ENV", ENV)


def sign(msg):
    r = subprocess.run([NODE, "-", msg], input=JS, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("sign failed: " + r.stderr[-400:])
    return r.stdout.strip()


def verify(msg, sig):
    body = json.dumps({"message": msg, "signature": sig}).encode()
    req = urllib.request.Request(URL, data=body, method="POST",
                                 headers={"content-type": "application/json", "user-agent": "Mozilla/5.0"})
    try:
        return json.loads(urllib.request.urlopen(req, timeout=45).read().decode())
    except Exception as e:
        return {"error": getattr(e, "code", str(e)), "detail": (e.read().decode()[:200] if hasattr(e, "read") else "")}


def main():
    args = [a for a in sys.argv[1:] if a != "--raw"]
    if not args:
        print(__doc__)
        return 2
    msg = args[0]
    sig = sign(msg)
    if "--raw" in sys.argv:
        print(sig)
        return 0
    out = verify(msg, sig)
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
