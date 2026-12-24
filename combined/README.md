# Waka combined build (Android 17, CP2A)

[Verified on a Nothing Phone (3a)](../docs/waka-verification.md) with a custom
AVB key and locked bootloader. Read the PIN setup issue before attempting
installation. The tested image used a matched built-in BakaSU kernel.

This is the source stack for the asteroids integration build. Use a separate
checkout from the numbered profiles. The device, Nothing hardware and vendor
changes are patches against the original projects, not replacement trees.
The device base is `ntrop6/android_device_nothing_asteroids` at
`1c195623f6012da206563f5ed370dda68c489b2a`.

## Prepare

1. Start with the [Android source tree](../docs/build.md), with this patchkit
   at `vendor/lenos`. Include the five projects pinned in
   [the Play manifest](../config/sandboxed-play-manifest.xml) and provision
   the dedicated `gmscompat_lib` signing key as described in the
   [Sandboxed Play guide](../docs/sandboxed-play.md).
2. Build the [Doppel manager](../rootless-doppel/README.md) and stage its
   unsigned APK and `Android.bp` in `vendor/lenos-doppel-lab`. The combined
   command handles the platform, ART, libcore and product changes; do not
   apply those lab patches separately.
3. From the Android tree root, check before applying:

```bash
python3 vendor/lenos/tools/lenos-patch.py --tree . --combined --check
python3 vendor/lenos/tools/lenos-patch.py --tree . --combined --apply
```

The order is stable, experimental, Doppel, Play, then the integration fixes
in this directory. The combined stack excludes the Metalava severity override.
New system and module APIs use a read-only, enabled CP2A release flag.
The GmsCompat helper process is excluded from Doppel startup.

## Build the base OTA

```bash
export LENOS_EXPERIMENTAL=1 LENOS_SANDBOXED_PLAY=1 LENOS_COMBINED_PLAY=1
source build/envsetup.sh
source vendor/lineage/vars/aosp_target_release
lunch "lenos_asteroids-${aosp_target_release}-user"
m bacon
```

This target removes the Google eSIM, Wi-Fi calling activation and hotword
enrollment APKs. Android's IMS entitlement app handles the replacement
activation intents. eSIM provisioning, carrier activation and emergency
address handling require device and carrier testing.

Check the expanded target files from the completed build, before signing:

```bash
python3 vendor/lenos/combined/check-target-files.py \
  out/target/product/asteroids/obj/PACKAGING/target_files_intermediates/lenos_asteroids-target_files
```

This checks package names, including required compatibility components.
It does not establish signing provenance or inspect APKs nested in APEX files.

On memory-constrained hosts only, `host-limits.patch` is an optional patch
for `build/soong` that sets four Go workers, a 14 GiB soft heap limit and
`GOGC=30` in a deterministic order. It is outside the combined series.

`m bacon` produces a build-key OTA, not a signed BakaSU release. Keep the
signing keys outside Git. For the [built-in manager](../docs/root.md#waka-built-in-kernel-first-boot-manager),
set `LENOS_ROOT=bakasu LENOS_BAKASU_BUILTIN=1` before the build and stage
the verified manager. Those flags do not compile BakaSU into the kernel.
Verify the base and final OTA signatures, AVB chain,
ramdisk and APK inventory before treating an artifact as complete. Neither
hardware boot nor runtime privacy enforcement is established by compilation.
