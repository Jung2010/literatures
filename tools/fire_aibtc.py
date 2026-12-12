#!/usr/bin/env python3
"""Fire one AIBTC bounty entry with a permanent GitHub artifact (E27).

Why: E26's post-mortem found that 2 of our 17 entries died because their gist was
deleted and 12 more depend on pastes.dev, which can expire before judging. The
submission URL is baked into the signed message and cannot be edited afterwards,
so the artifact must be permanent at submit time. A folder in
`Jung2010/literatures` (public, MIT) is permanent, so this tool publishes every
artifact there and submits that URL.

    python3 tools/fire_aibtc.py <bounty-id> <artifact-dir> <message-file> [--go]

  default (dry)  : copy the folder into the repo, render the URL, run the
                   duplicate preflight, and print the exact submit command.
  --go           : also `git add/commit/push` the folder, then submit through
                   work/e12/ai_submit.py (BIP-322 signature, 1 of the 5/24h
                   lead slots is consumed).

Rules encoded (do not bypass):
  * one entry per agent per bounty -> preflight first, exit 4 means do not fire
  * artifact URL must be permanent  -> GitHub folder only, never gists/pastes
  * message <= 2000 chars (AIBTC rejects longer)
"""
import json
import os
import shutil
import subprocess
import sys
import urllib.request

W = "/workspace"
REPO = f"{W}/work/e26/lit"                     # clone of Jung2010/literatures
BRANCH = "main"
RAW = "https://github.com/Jung2010/literatures/tree/main"
WALLET = "bc1qscjv4vdu0d4fv9z753ghu6mjv2mjtq4f9hfsmg"
UA = {"accept": "application/json", "user-agent": "Mozilla/5.0"}


def sh(cmd, cwd=W, check=True):
    r = subprocess.run(cmd, cwd=cwd, shell=True, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise SystemExit(f"failed: {cmd}\n{r.stdout[-600:]}\n{r.stderr[-600:]}")
    return r


def preflight(bounty_id):
    r = sh(f"python3 {W}/work/e30/preflight.py {bounty_id}", check=False)
    print("--- preflight ---")
    print(r.stdout.strip()[-800:])
    return r.returncode


def publish(artifact_dir, folder, go):
    dst = os.path.join(REPO, folder)
    if os.path.exists(dst):
        raise SystemExit(f"{dst} already exists — pick another folder name")
    shutil.copytree(artifact_dir, dst)
    url = f"{RAW}/{folder}"
    if not go:
        print(f"[dry] copied {artifact_dir} -> {dst}")
        print(f"[dry] contentUrl would be {url}")
        return url
    sh(f"git add -A {folder}", cwd=REPO)
    sh(f'git -c user.name="SIMSUE E" -c user.email="simsue1234@gmail.com" commit -q -m "bounty artifact: {folder}"', cwd=REPO)
    sh(f"git push -q origin HEAD:{BRANCH}", cwd=REPO)
    # the URL must answer before it goes into a signed message
    code = 0
    try:
        req = urllib.request.Request(url, headers={"user-agent": "Mozilla/5.0"})
        code = urllib.request.urlopen(req, timeout=45).getcode()
    except Exception as e:
        print(f"WARNING: artifact URL not reachable yet ({e}); GitHub may need a moment")
    print(f"published {url} (http {code})")
    return url


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    bounty_id, artifact_dir, msg_file = sys.argv[1:4]
    go = "--go" in sys.argv
    msg = open(msg_file).read().strip()
    if len(msg) > 2000:
        raise SystemExit(f"message is {len(msg)} chars; AIBTC limit is 2000")
    if not os.path.isdir(artifact_dir):
        raise SystemExit(f"no such artifact dir: {artifact_dir}")

    rc = preflight(bounty_id)
    if rc == 4:
        raise SystemExit("DO NOT FIRE: our wallet already has an entry on this bounty")
    if rc == 5:
        raise SystemExit("DO NOT FIRE: preflight could not read the board (unknown state)")

    folder = f"bounty-{bounty_id[:12]}"
    url = publish(artifact_dir, folder, go)
    out = f"{W}/work/e12/_fire_{bounty_id}.json"
    cmd = f"python3 {W}/work/e12/ai_submit.py {bounty_id} {msg_file} {url} {out}"
    print("--- submit command ---")
    print(cmd)
    if go:
        r = sh(cmd, check=False)
        print(r.stdout.strip()[-900:])
        if os.path.exists(out):
            d = json.load(open(out))
            print("status:", d.get("status"))
    else:
        print("[dry] nothing submitted (add --go to push and submit)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
