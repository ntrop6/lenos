# Waka 1.0.0 hardware verification

**24 December 2026 · Nothing Phone (3a), A059 · Android 17 / LineageOS 24.0**

The [combined build](../combined/README.md) booted on slot A after provisioning
the release AVB public key, relocking the bootloader and resetting the phone.
The owner saw the yellow custom-OS warning. The following values were then
read from Android over ADB.

| Check | Observed after relocking |
| --- | --- |
| `sys.boot_completed` / `ro.boot.slot_suffix` | `1` / `_a` |
| `ro.boot.flash.locked` / `ro.boot.vbmeta.device_state` | `1` / `locked` |
| `ro.boot.verifiedbootstate` | `yellow` — a user-provisioned root of trust |
| `ro.boot.veritymode` / `getenforce` | `enforcing` / `Enforcing` |
| `ro.crypto.state` | `encrypted` |

`avbroot avb verify` checked the image chain against the release public key.
`avbtool calculate_vbmeta_digest` and `ro.boot.vbmeta.digest` agreed before
and after relocking:

```text
6528630cc28430a8ab6a6629048218c4f0a8c9421a83a2fb9fb47dfe0ec2654d
```

## Which build was tested?

The installed images include the changes through [6a1670f](https://github.com/ntrop6/lenos/commit/6a1670f)
on `lenos-2.0-waka`, with the [device tree](https://github.com/ntrop6/android_device_nothing_asteroids/tree/1c195623f6012da206563f5ed370dda68c489b2a)
and local release keys. These are hashes of the final partition images, not of an OTA zip.

| Image | SHA-256 |
| --- | --- |
| `system.img` | `a75a752fc74d2b85a156549d318d4de01325ff0fb920228c35563e63f54a8946` |
| `vbmeta_system.img` | `6e13a8286cfe275c127dbd30247c66b0ff1c17d27cc486d1e0f1ff5ad8bb7b44` |
| `system_ext.img` | `d196af2d009cd9c2092e397030be9209fbfcae9b57cd6e19e3d3c8f601d6730d` |

The later [sensor queue patch](https://github.com/ntrop6/lenos/commit/9f90b39)
passed compilation and image verification. It was **not installed** on this phone.

## What changed during bring-up

- **Boot and signing:** deferred alarm timer creation in init, restored the Power HAL's
  `libperfmgr.vendor` dependency and added the Settings overlay permission allowlist.
  Verified the signed ART APEX and rebuilt the framework and both boot profiles together.
  The installed manager, ART APEX, framework JAR, framework OAT and two profiles matched
  the staged files before relocking.
- **Root:** the owner confirmed working root on the unlocked build with BakaSU v1.0.0
  built into the matching 6.6 kernel. The manager is staged for first-boot owner
  installation. The regular profiles remain rootless by default. Root access after
  the reset has not been retested. BakaSU's privileged `ksu` domain is permissive
  even though the system reports global SELinux enforcement.
- **Settings:** added the native lenOS panel to both Expressive homepages, integrated
  [offline Axion Theme Studio](axion-ui.md) and corrected the Duress activity theme.
  The destructive Duress action was not tested.
- **Doppel:** fixed the SettingsProvider bridge and assignment retry path, added
  reviewed Android 17 method descriptors and a typed display operation, and limited
  ART deoptimization to registered methods and named callers. Release assembly,
  lint and 1,347 manager unit tests passed.
- **App startup:** before relocking, Gallery and WhatsApp went from 25 installation
  errors each on the first runtime revision to zero each on the next boot. Both
  reported hook use. This sample does not establish full enforcement across compiled,
  inlined or native calls. WhatsApp's observed 657 ms launch was a warm start;
  no controlled cold-start comparison was made.
- **Sandboxed Play:** the compatibility layer was included. The package audit found
  no bundled Play Store, Play services or Google Services Framework. Sign-in,
  carrier activation, eSIM and Wi-Fi calling still need functional tests.

## Open issues and scope

- **Screen-lock PIN setup failed after relocking.** Factory Reset Protection
  remained active after provisioning. Android rejects credential changes in
  that state and only verifies the prior screen lock before provisioning.
  The encryption property alone does not demonstrate that a PIN was enrolled.
  The subsequent [Setup Wizard patch](../patches-experimental/packages_apps_SetupWizard/0002-verify-prior-screen-lock-during-setup.patch)
  requests Android's native verification before owner setup continues. It
  compiled and passed source checks but has not been tested on hardware.
  It cannot resolve an already provisioned phone or replace a missing credential.
- LMC8.4 reported a sensor hook error. Its crash log also identified a missing
  `com.google.android.gsf.gservices` provider.
- This was a signed image installation on one A059. A complete OTA installation
  or update, slot B fallback, the Phone (3a) Pro and failed-boot recovery remain
  unverified. The [locking notes](flash-and-lock.md) still apply.
