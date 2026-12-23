#!/usr/bin/env bash
#
# Post-build artifact checks for an experimental lenOS build.
#
# This script is read-only. It does NOT build, flash, wipe, relock, reboot or
# change any device setting. It only checks that the expected APKs and
# framework artifacts exist in an output directory.
#
# Usage:
#   OUT=/path/to/out/target/product/asteroids tools/verify-build.sh
#
set -u

OUT="${OUT:-out/target/product/asteroids}"
fail=0

check_file() {
    local label="$1"
    local path="$2"
    if [ -f "$path" ]; then
        printf 'ok   %-28s %s\n' "$label" "$path"
    else
        printf 'MISS %-28s %s\n' "$label" "$path"
        fail=1
    fi
}

check_any() {
    local label="$1"
    shift
    local path
    for path in "$@"; do
        if [ -f "$path" ]; then
            printf 'ok   %-28s %s\n' "$label" "$path"
            return
        fi
    done
    printf 'MISS %-28s %s\n' "$label" "$*"
    fail=1
}

printf 'lenOS experimental post-build artifact check\n'
printf 'output: %s\n\n' "$OUT"

check_file "framework" "$OUT/system/framework/framework.jar"
check_any "Settings" \
    "$OUT/system_ext/priv-app/Settings/Settings.apk" \
    "$OUT/system/priv-app/Settings/Settings.apk"
if [ -f "$OUT/vendor/bin/hw/android.hardware.power-service.lineage-libperfmgr" ]; then
    check_file "Power HAL dependency" "$OUT/vendor/lib64/libperfmgr.so"
fi
if [ -f "$OUT/system_ext/priv-app/Settings/Settings.apk" ]; then
    if ! python3 - "$OUT/system_ext/etc/permissions" <<'PY'
import pathlib, sys, xml.etree.ElementTree as ET
for path in pathlib.Path(sys.argv[1]).glob("*.xml"):
    root = ET.parse(path).getroot()
    if root.find("./privapp-permissions[@package='com.android.settings']/"
                 "permission[@name='android.permission.CHANGE_OVERLAY_PACKAGES']") is not None:
        print("ok   Settings overlay permission", path)
        break
else:
    sys.exit("MISS Settings overlay permission on system_ext")
PY
    then
        fail=1
    fi
fi
check_any "Seedvault" \
    "$OUT/system/app/Seedvault/Seedvault.apk" \
    "$OUT/system/priv-app/Seedvault/Seedvault.apk" \
    "$OUT/system_ext/app/Seedvault/Seedvault.apk" \
    "$OUT/system_ext/priv-app/Seedvault/Seedvault.apk"
check_any "SystemUI" \
    "$OUT/system/priv-app/SystemUI/SystemUI.apk" \
    "$OUT/system_ext/priv-app/SystemUI/SystemUI.apk"
check_file "LenosCleanShare" "$OUT/system/app/LenosCleanShare/LenosCleanShare.apk"
check_file "LenosPrivateData" "$OUT/system/app/LenosPrivateData/LenosPrivateData.apk"
check_file "system image" "$OUT/system.img"
check_file "build.prop" "$OUT/system/build.prop"

printf '\nlenOS build properties:\n'
prop_files=("$OUT/system/build.prop")
for candidate in "$OUT/product/build.prop" "$OUT/product/etc/build.prop" \
                 "$OUT/system/product/build.prop"; do
    [ -f "$candidate" ] && prop_files+=("$candidate")
done
for prop_file in "${prop_files[@]}"; do
    [ -f "$prop_file" ] || continue
    grep -H -E '^(ro\.build\.type|ro\.build\.version\.release|ro\.lenos\.)' \
        "$prop_file" || true
done

hardened="$(grep -h '^ro\.lenos\.hardened_thread_stacks=' \
    "${prop_files[@]}" 2>/dev/null | head -n 1 | cut -d= -f2-)"
printf '%-32s %s\n' "hardened thread stacks" "${hardened:-<unset>}"
if [ "${LENOS_EXPECT_HARDENED_STACKS:-0}" = "1" ] && [ "$hardened" != "1" ]; then
    printf 'MISS %-28s ro.lenos.hardened_thread_stacks=1\n' "HTS-1 property"
    fail=1
fi

printf '\n'
if [ "$fail" -ne 0 ]; then
    printf 'FAIL: one or more expected artifacts are missing.\n' >&2
    exit 1
fi
printf 'PASS: all expected artifacts are present (build/boot still unverified).\n'
