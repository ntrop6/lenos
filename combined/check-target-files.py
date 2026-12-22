#!/usr/bin/env python3
"""Check the asteroids combined target-files directory before signing."""
import argparse
from pathlib import Path
import subprocess
import sys

REQUIRED = {
    "sk.akano12.doppel", "app.grapheneos.gmscompat", "app.grapheneos.gmscompat.lib",
    "app.grapheneos.gmscompat.config", "app.grapheneos.AppCompatConfig",
    "app.grapheneos.logviewer", "com.android.imsserviceentitlement",
}
# Exact package/path pairs for source-built modules in this device tree.
LOCAL_MODULES = {
    "com.google.android.apps.googlecamera.fishfood": "PRODUCT/app/ApertureLensLauncher/ApertureLensLauncher.apk",
    "com.google.android.wallpaper.picker.overlay": "PRODUCT/overlay/AsteroidsWallpaperPicker2Overlay.apk",
    "com.google.android.wallpaper.picker.pixel.overlay": "PRODUCT/overlay/AsteroidsWallpaperPicker2PixelOverlay.apk",
    "com.google.android.wifi.resources.overlay.asteroids": "ODM/overlay/AsteroidsMainlineWifiOverlay.apk",
    "com.google.android.wifi.resources.overlay.asteroidspro": "ODM/overlay/AsteroidsProMainlineWifiOverlay.apk",
    "com.google.android.wifi.resources.overlay.common": "VENDOR/overlay/WifiResCommonMainline_Vendor.apk",
    "com.google.android.wifi.resources.overlay.target": "VENDOR/overlay/WifiResMainlineTarget.apk",
}


def inventory(target, aapt2):
    for part in ("SYSTEM", "PRODUCT", "SYSTEM_EXT", "VENDOR", "ODM"):
        directory = target / part
        if not directory.is_dir():
            raise SystemExit(f"Missing partition: {directory}")
        for apk in sorted(directory.rglob("*.apk")):
            name = subprocess.check_output(
                [aapt2, "dump", "packagename", apk], text=True
            ).strip()
            rel = apk.relative_to(target)
            if not name or name.startswith("com.android.hotwordenrollment.") or name == "com.android.vending":
                raise SystemExit(f"Unexpected APK: {rel}")
            if name.startswith("com.google.") and LOCAL_MODULES.get(name) != str(rel):
                raise SystemExit(f"Unexpected Google package: {name} ({rel})")
            yield name, rel


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("--aapt2", default="out/host/linux-x86/bin/aapt2")
    args = parser.parse_args()
    rows = sorted(inventory(args.target, args.aapt2))
    missing = REQUIRED - {name for name, _ in rows}
    if missing:
        raise SystemExit(f"Missing APKs: {sorted(missing)}")
    for name, path in rows:
        print(name, path, sep="\t")
    print(f"Checked {len(rows)} APK package names", file=sys.stderr)


if __name__ == "__main__":
    main()
