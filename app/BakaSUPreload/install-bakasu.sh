#!/system/bin/sh
# BakaSU's tracker authenticates the signed base.apk in /data/app.
# Only provision user 0 during initial setup. Never replace an installed manager.
set -eu
apk=/system/etc/lenos/BakaSU.apk
[ "$(settings get global device_provisioned)" = 0 ] || exit 0
if pm path --user 0 com.resukisu.resukisu | grep -q '^package:'; then
    exit 0
fi
size=$(stat -c %s "$apk")
pm install --user 0 -S "$size" - < "$apk"
