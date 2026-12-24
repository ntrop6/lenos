# Waka 1.0.0 · Nothing Phone (3a)

This [preview](https://github.com/ntrop6/lenos/releases/tag/v1.0.0-waka) is a
**rooted fastboot image set** for the Phone (3a), model A059. It is not a
recovery OTA. The (3a) Pro is untested.

## Clean install

Back up your data first. **Installation erases the phone.** Use an unlocked
bootloader, current Android Platform Tools and matching Nothing firmware
(`Asteroids_C5.0-261106-1007`). Keep your previous screen lock available:
Android may request it after a reset.

1. Download the **fastboot** archive and `SHA256SUMS` from the release.
2. Verify the download, then extract it into an empty folder. On Linux:

   ```sh
   sha256sum --check --ignore-missing SHA256SUMS
   mkdir waka
   tar -xJf lenOS-Waka-1.0.0-Phone3a-BakaSU-fastboot.tar.xz -C waka
   cd waka
   sha256sum --check SHA256SUMS
   ```

3. Connect only the intended Phone (3a) in bootloader mode. Confirm that
   `fastboot devices` lists it. With slot A active, run:

   ```sh
   ANDROID_PRODUCT_OUT="$PWD" fastboot --skip-secondary -w flashall
   ```

   Allow fastboot to switch to fastbootd. Stop if a firmware check fails.
   Leave the bootloader unlocked.

## What was tested

An earlier Waka build booted with a locked bootloader and custom AVB key.
PIN setup works on the current test phone. Active Factory Reset Protection
can still block enrollment. The release images passed AVB verification;
the repackaged recovery and a clean install from this archive have not been
tested on hardware.
