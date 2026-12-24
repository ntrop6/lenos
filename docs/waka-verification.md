# Waka hardware status

The [combined build](../combined/README.md) booted on a Nothing Phone (3a)
with a locked bootloader and custom AVB key. Encryption, verity and SELinux
were active. The Phone (3a) Pro and OTA updates remain untested.

**Known issue:** Factory Reset Protection can block setting a PIN after a reset.
The Setup Wizard change for this issue has not been tested on hardware.
[Relocking wipes data](flash-and-lock.md).
