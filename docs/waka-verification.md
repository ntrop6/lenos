# Waka 1.0.0 · Nothing Phone (3a)

This [preview](https://github.com/ntrop6/lenos/releases/tag/v1.0.0-waka) is a
**rooted fastboot image set** for the Phone (3a), model A059. It is not a
recovery OTA. The (3a) Pro is untested.

**Turn off USB debugging after verification.** In this preview, a previously
authorized computer can keep using ADB while the screen is locked.

## Clean install

Back up your data first. **Installation erases the phone.** Use an unlocked
bootloader, current Android Platform Tools and matching Nothing firmware
(`Asteroids_C5.0-261106-1007`). Keep your previous screen lock available:
Android may request it after a reset.

1. [Download the OS archive (1.59 GB)](https://github.com/ntrop6/lenos/releases/download/v1.0.0-waka/lenOS-Waka-1.0.0-Phone3a-BakaSU-fastboot.tar.xz).
   This is the only file needed for installation.
2. Verify and extract the archive. On Linux, run these commands
   in the download folder. Stop if any command fails:

   ```sh
   rom=lenOS-Waka-1.0.0-Phone3a-BakaSU-fastboot.tar.xz
   echo "d16de78783c0304ec618f12d11a471e18eccfdb8fc21bfe061426870d573d0a1  $rom" | sha256sum --check
   mkdir waka
   tar -xJf "$rom" -C waka
   cd waka
   sha256sum --check SHA256SUMS
   ```

3. Connect only the intended Phone (3a) in bootloader mode. Confirm that
   `fastboot devices` lists it and `fastboot getvar current-slot` returns
   `a`. Stop if any check fails. With slot A active, run:

   ```sh
   ANDROID_PRODUCT_OUT="$PWD" fastboot --skip-secondary -w flashall
   ```

   Allow fastboot to switch to fastbootd. Stop if a firmware check fails.
   Boot Android unlocked before deciding whether to relock.

## Optional relock · experimental

**Relocking wipes the phone again.** A wrong key or an unbootable image
can leave you unable to recover. An earlier Phone (3a) build booted locked
with this key; this exact release has not been tested locked. BakaSU root
remains active after locking. Do not relock modified images.

1. Download the [public AVB key](https://github.com/ntrop6/lenos/releases/download/v1.0.0-waka/avb_pkmd.bin)
   beside the OS archive. Enable USB debugging and confirm OEM unlocking is available and enabled.
   From the extracted `waka` folder, verify the key and running OS:

   ```sh
   sha256sum ../avb_pkmd.bin
   adb shell getprop ro.boot.veritymode
   adb shell getprop ro.boot.vbmeta.digest
   ```

   Stop unless all three match:

   - Key: `47713fd31181b572973210bdc91b7bf057ca7f077b4cbcb41377984ef3d03748`
   - Verity: `enforcing`
   - OS: `026759e8b65403b64963cc78ba91217a76b47bcc19fa836a15fc2d567a0bd635`

2. Run `adb reboot bootloader`. Check `fastboot getvar current-slot` (`a`),
   `fastboot getvar slot-successful:a` (`yes`), `fastboot getvar slot-unbootable:b`
   (`no`) and `fastboot flashing get_unlock_ability` (`1`). Stop on any
   mismatch or error. Install the public key and test another unlocked boot:

   ```sh
   fastboot flash avb_custom_key ../avb_pkmd.bin
   fastboot reboot
   ```

3. Repeat steps 1 and 2 **through the checks only**. If Android booted
   normally and every check still passes, run `fastboot flashing lock` in
   bootloader mode and confirm the wipe on the phone. Expect a yellow
   custom-key warning. After setup, `adb shell getprop ro.boot.flash.locked`
   should return `1` and `adb shell getprop ro.boot.verifiedbootstate` should
   return `yellow`.

## What was tested

The release images passed AVB verification;
the repackaged recovery and a clean install from this archive have not been
tested on hardware.
