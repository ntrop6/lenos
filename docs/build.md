# Building lenOS

lenOS is a patch set, not a full source tree. You supply a LineageOS 24.0 tree,
the normal Android build environment, and your own signing keys.

The series was developed against the `6.6/lineage-24.0` device trees in the
[NullDebris manifest](https://github.com/NullDebris/manifest). It is not a
general-purpose patch set for every LineageOS revision: `--check` will stop if
the surrounding source has drifted.

## Guided setup

After syncing the Android tree as described below, run this from a lenOS
patchkit checkout **outside** that tree:

```bash
./lenos-1.0-shizuku.sh setup
```

Choose **1 Stable**, **2 Sandboxed Google Play**, or **3 Experimental**. Then
choose **1 Check setup**, **2 Prepare source**, or **3 Prepare and build**,
and enter the path to your Android checkout. Enter by itself selects the
displayed default. A build uses Android's normal `lunch` and `m bacon`; it
does not require the external signing wizard.

The check is read-only. Prepare and build ask for confirmation before
patching, and can be rerun on the same checkout without resetting it.
Use a separate checkout per profile. Setup does not sync Android sources,
replace existing build inputs, sign release OTAs, or interact with a phone.
For profile 2, sync the pinned projects and set up the build key in
[Sandboxed Google Play](sandboxed-play.md).

## 1. Get a compatible tree

Follow the normal LineageOS build setup for your host, using the
`lineage-24.0` branch. Add the device manifest before the first sync:

```bash
repo init -u https://github.com/LineageOS/android.git -b lineage-24.0
mkdir -p .repo/local_manifests
curl -fsSL -o .repo/local_manifests/asteroids.xml \
  https://raw.githubusercontent.com/NullDebris/manifest/main/asteroids-6.6-lineage-24.0.xml
sed -i '/<manifest>/a\    <remote name="ntrop6" fetch="https://github.com/ntrop6/" />' .repo/local_manifests/asteroids.xml
sed -i '/path="device\/nothing\/asteroids"/s/remote="nulldebris" revision="6.6\/lineage-24.0"/remote="ntrop6" revision="1c195623f6012da206563f5ed370dda68c489b2a"/' .repo/local_manifests/asteroids.xml
repo sync -c -j"$(nproc --all)"
```

The device override pins [ntrop6's asteroids tree](https://github.com/ntrop6/android_device_nothing_asteroids/tree/1c195623f6012da206563f5ed370dda68c489b2a).
That fork currently labels this revision `6.6/lineage-23.2`. The device
patches apply, but compatibility with the Android 17 platform still needs
a build and a boot test. Keep the platform on `lineage-24.0`.

The manifest tracks `kernel/nothing/sm7635-devicetrees` at `6.6/lineage-23.2`
and `ParanoidGlyph`/`GlyphAdapter` at `lineage-23.1`/`15`. Those are the newest
upstream branches available for those projects; they are kernel/device sources
and standalone apps, not Android framework code, so they do not need a 24.0
branch. Leave the manifest pins as-is unless NullDebris publishes newer ones.

This initial sync is expected. Do **not** run `repo sync` again after applying
the patches; reset the tree first if you need to move it.

## 2. Apply the patch series

Clone the patchkit into `vendor/lenos` and apply the default series:

```bash
git clone https://github.com/ntrop6/lenos.git vendor/lenos
python3 vendor/lenos/tools/lenos-patch.py --tree . --check
python3 vendor/lenos/tools/lenos-patch.py --tree . --apply
```

`--check` is read-only. `--apply` writes the patches with strict `git apply`;
a patch that does not match is a hard error, not a warning. Do not edit the
tree by hand and do not apply the patches with plain `git apply`.

To undo the series:

```bash
python3 vendor/lenos/tools/lenos-patch.py --tree . --reset
```

`--reset` restores tracked files and deletes files the series created. It will
discard local edits in the patched projects, so commit or save your work first.

## 3. Build

```bash
source build/envsetup.sh
lunch lenos_asteroids-user
m bacon
```

The build uses the signing and OTA setup configured in your tree. No signing
keys are stored in this repository. If you use custom AVB keys or the
rootless/avbroot packaging flow, use the same procedure you use for any other
LineageOS build.

## Experimental series

For the separate opt-in build with GrapheneOS’s compatibility layer,
see [Sandboxed Google Play](sandboxed-play.md). It is independent of the
experimental series described below.

The experimental work is a second series applied only after the default one.
It is not part of a normal build. Read
[`experimental.md`](experimental.md) for the full apply/reset contract.

Manual apply:

```bash
python3 vendor/lenos/tools/lenos-patch.py --tree . --experimental --check
python3 vendor/lenos/tools/lenos-patch.py --tree . --experimental --apply
```

Build with the same experimental flag:

```bash
LENOS_EXPERIMENTAL=1 mka bacon
```

To switch back, reset the experimental series before resetting the default series:

```bash
python3 vendor/lenos/tools/lenos-patch.py --tree . --experimental --reset
python3 vendor/lenos/tools/lenos-patch.py --tree . --reset
```

If the patchkit is not inside the build tree, copy `config/`, `app/`, and
`rro/` into `$SRC/vendor/lenos/` before building.

## Legacy build and signed packaging commands

The explicit `doctor`, `apply`, `build`, and `package` commands retain the
original build/signing workflow. They use the LineageOS signing wizard,
avbroot 3.33.0+ for packaging, and a key directory. The wrapper
pins the exact external wizard it was audited with by SHA-256; set
`LENOS_WIZARD_SHA256` only for a different copy you have reviewed yourself.
`package` verifies the input OTA against your `ota.crt`/`avb_pkmd.bin`, and both
the rootless and root paths verify the final `init_boot` ramdisk and OTA/AVB
chain.
If you use it, keep the patchkit outside the build tree:

```bash
git clone https://github.com/ntrop6/lenos.git ~/lenos
LENOS_SOURCE=$HOME/lineage ~/lenos/lenos-1.0-shizuku.sh doctor
LENOS_SOURCE=$HOME/lineage ~/lenos/lenos-1.0-shizuku.sh apply
LENOS_SOURCE=$HOME/lineage ~/lenos/lenos-1.0-shizuku.sh build
```

The legacy `apply` command replaces `$LENOS_SOURCE/vendor/lenos` with its build inputs during
`apply`, so do not run it from a checkout that lives inside the build tree.
Use the manual path above in that case.

## Root (optional)

The default output is rootless. An opt-in root OTA is produced after the normal
rootless build, from the exact signed base OTA:

```bash
LENOS_SOURCE=$HOME/lineage LENOS_ROOT=bakasu \
  LENOS_ROOT_LKM=/path/to/kernelsu.ko \
  ~/lenos/lenos-1.0-shizuku.sh root-prepare
LENOS_SOURCE=$HOME/lineage LENOS_ROOT=bakasu \
  ~/lenos/lenos-1.0-shizuku.sh package
```

Use `LENOS_ROOT=kernelsu` for the fallback. The LKM must be built against the
kernel this tree produces (`LENOS_ROOT_LKM`); the pinned GKI module is only
accepted with `LENOS_ALLOW_UNVALIDATED_LKM=1`. `root-prepare` needs avbroot
3.33.0 or newer, network access for the pinned assets, and the `asteroids`
device tree. It verifies the base OTA against your configured OTA/AVB keys, does
not modify the source tree, and does not include a root manager in the system
image.
Packaging re-signs `init_boot` and the OS AVB partitions, then verifies the final
OTA and its init_boot ramdisk.

Read [`root.md`](root.md) before using it. The [A059 test](waka-verification.md)
used built-in BakaSU, not this external module workflow. Relocking remains unsupported.

## Tests

From the patchkit checkout, the tests expect a pristine tree and do not build
Android:

```bash
LENOS_WORKSPACE=/path/to/lineage bash tests/run-tests.sh
```

`LENOS_PYTHON` can point at a Python with tree-sitter installed; Java syntax
checks are skipped when tree-sitter is unavailable, never silently passed as a
different check.

## After a build

Read-only helpers:

```bash
OUT=/path/to/out/target/product/asteroids tools/verify-build.sh
ANDROID_SERIAL=... tools/verify-device.sh
```

The device checklist, including the items that cannot be checked without a
cable or a reboot, is in
[`experimental/docs/verification.md`](../experimental/docs/verification.md).
Flashing and locking rules are in
[`flash-and-lock.md`](flash-and-lock.md).
