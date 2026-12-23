#!/usr/bin/env python3
"""Stage the manager for the built-in Waka BakaSU kernel, never an LKM profile."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess

from lenos_root import download, latest_bakasu, sha256_file, verify_manager, write_atomic

COMMIT = "5a0e8dd6cbfe62690d8060a3c3e98d35fe686eac"
SHA256 = "5c6bcda2f965bdefbdbb80ed4e9ebe0999c8619985beef4aee1c37bc4932a8da"
SIGNER = "d3469712b6214462764a1d8d3e5cbe1d6819a0b629791b9f4101867821f1df64"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--apk", type=Path, help="offline copy of the exact official release")
    args = parser.parse_args()
    root = args.source.resolve()
    apk = args.apk
    if apk is None:
        release = latest_bakasu()
        if release["source_commit"] != COMMIT or release["sha256"] != SHA256:
            parser.error("new stable release requires matching kernel and manager pins")
        apk = download(release["url"], root / "out/lenos-manager" / release["name"], SHA256)
    if sha256_file(apk) != SHA256:
        parser.error("unexpected manager hash")
    verify_manager(apk, {"cert_size": 887, "cert_sha256": SIGNER})
    java = root / "prebuilts/jdk/jdk21/linux-x86/bin/java"
    jar = root / "prebuilts/sdk/tools/linux/lib/apksigner.jar"
    output = subprocess.check_output(
        [java, "-jar", jar, "verify", "--print-certs", apk], text=True, timeout=60
    )
    if set(re.findall(r"certificate SHA-256 digest: ([a-f0-9]{64})", output)) != {SIGNER}:
        parser.error("unexpected APK signer")
    dest = root / "vendor/lenos/app/BakaSUPreload/BakaSU.apk"
    payload = apk.read_bytes()
    if hashlib.sha256(payload).hexdigest() != SHA256:
        parser.error("manager changed during verification")
    write_atomic(dest, payload, 0o644)
    print("Verified BakaSU ARM64 preload:", dest)


if __name__ == "__main__":
    main()
