#!/usr/bin/env bash
# Guided frontend for the lenOS patchkit and the standard Android build.
set -euo pipefail

die() { printf '\nlenOS: %s\n' "$*" >&2; exit 1; }

case "${1:-}" in
  -h|--help)
    printf '%s\n' 'Guided lenOS setup: choose Stable, Sandboxed Google Play, or Experimental,' \
      'then check, prepare, or build a rootless OTA from your existing LineageOS checkout.'
    exit 0
    ;;
  "") ;;
  *) die "Setup takes no arguments. Use the numbered prompts." ;;
esac

vendor="${LENOS_SETUP_VENDOR:-$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)}"
patchkit="$vendor/tools/lenos-patch.py"
[[ -f "$patchkit" ]] || die "Patchkit not found at $vendor."

choose() {
  local prompt="$1" answer
  while true; do
    printf '%s [1] (0 to quit): ' "$prompt" >&2
    IFS= read -r answer || return 1
    case "${answer:-1}" in
      0) return 1 ;;
      1|2|3) printf '%s\n' "${answer:-1}"; return 0 ;;
      *) printf 'Please enter 1, 2, 3, or 0.\n' >&2 ;;
    esac
  done
}

printf '%s\n' \
  'lenOS setup — Nothing Phone (3a) / (3a) Pro' \
  '' \
  '1. Stable — recommended, no Google services' \
  '2. Sandboxed Google Play — opt-in compatibility, no Google APKs bundled' \
  '3. Experimental — extra privacy features under development'
profile="$(choose 'Build profile')" || exit 0

series=()
export LENOS_SANDBOXED_PLAY=0 LENOS_EXPERIMENTAL=0 LENOS_ROOT=none
case "$profile" in
  1) profile_name=Stable ;;
  2) profile_name='Sandboxed Google Play'; series=(--sandboxed-play); export LENOS_SANDBOXED_PLAY=1 ;;
  3) profile_name=Experimental; series=(--experimental); export LENOS_EXPERIMENTAL=1 ;;
esac

printf '%s\n' '' \
  '1. Check setup — read-only' \
  '2. Prepare source — install build inputs and apply patches' \
  '3. Prepare and build — compile a rootless OTA'
action="$(choose 'Action')" || exit 0

default_source="${LENOS_SOURCE:-${LENOS_WORKSPACE:-$HOME/lenos-workspace}/lineage}"
if [[ -z "${LENOS_SOURCE:-}" && -r "$PWD/build/envsetup.sh" ]]; then
  default_source="$PWD"
fi
printf '\nLineageOS 24.0 source directory [%s]: ' "$default_source"
IFS= read -r source_dir || exit 0
source_dir="${source_dir:-$default_source}"
case "$source_dir" in
  '~') source_dir="$HOME" ;;
  '~/'*) source_dir="$HOME/${source_dir:2}" ;;
esac
source_dir="$(cd -- "$source_dir" && pwd -P)" || die "Source directory not found."
[[ -r "$source_dir/build/envsetup.sh" ]] ||
  die "No build/envsetup.sh in $source_dir. Setup needs a full LineageOS tree. See docs/build.md."
[[ -f "$source_dir/device/nothing/asteroids/lineage_asteroids.mk" ]] ||
  die "The Nothing Phone (3a) device tree is missing. See docs/build.md."
command -v git >/dev/null && command -v python3 >/dev/null ||
  die "Install git and python3 on the build host."

inputs="$source_dir/vendor/lenos"
if [[ "$inputs" -ef "$vendor" ]]; then
  die "Run guided setup from a patchkit checkout outside the Android tree. See docs/build.md for an in-tree build."
fi

# Match source markers as well as the copied product files. This catches trees
# prepared by the manual tools, including layers left behind by an interrupted build.
if [[ "$profile" != 2 && -f "$source_dir/frameworks/base/core/java/android/app/compat/gms/GmsCompat.java" ]]; then
  die "This tree carries Sandboxed Google Play patches. Use a separate tree or reverse that layer first."
fi
if [[ "$profile" != 3 && -f "$source_dir/packages/apps/Settings/src/com/android/settings/lenos/CrashLogSettings.java" ]]; then
  die "This tree carries Experimental patches. Use a separate tree for this profile."
fi

if [[ "$profile" == 2 ]]; then
  if ! python3 - "$source_dir" "$vendor/config/sandboxed-play-manifest.xml" <<'PY'
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

tree, manifest = sys.argv[1:]
ready = True
for entry in ElementTree.parse(manifest).findall("project"):
    path = Path(tree) / entry.attrib["path"]
    revision = entry.attrib["revision"]
    result = subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"],
                            capture_output=True, text=True)
    if not (path / ".git").exists() or result.stdout.strip() != revision:
        print(f"  Missing or wrong revision: {entry.attrib['path']} ({revision[:12]})",
              file=sys.stderr)
        ready = False
sys.exit(0 if ready else 1)
PY
  then
    die "Sync the pinned Play dependencies into an unpatched tree first. See docs/sandboxed-play.md."
  fi
  key="$source_dir/build/make/target/product/security/gmscompat_lib"
  if [[ ! -s "$key.pk8" || ! -s "$key.x509.pem" ]]; then
    [[ "$action" != 3 ]] || die "The gmscompat_lib build key is missing. See docs/sandboxed-play.md."
    printf 'Note: building this profile will require the gmscompat_lib key.\n' >&2
  fi
fi

check_inputs() {
  [[ ! -e "$inputs" && ! -L "$inputs" ]] && return 0
  [[ -d "$inputs" && ! -L "$inputs" ]] || die "$inputs is not a regular directory."
  if ! diff -qr "$vendor/config" "$inputs/config" >/dev/null ||
     ! diff -qr "$vendor/rro" "$inputs/rro" >/dev/null ||
     ! diff -qr "$vendor/app/LenosCleanShare" "$inputs/app/LenosCleanShare" >/dev/null; then
    die "$inputs already exists with different contents. Back it up and move it before running setup."
  fi
  if [[ -e "$inputs/app/LenosOpsec" || -L "$inputs/app/LenosOpsec" ]]; then
    die "$inputs contains the older Offline tile app. Back it up and move it before running setup."
  fi
}

printf '\nProfile: %s\nSource:  %s\nRoot:    none\n\n' "$profile_name" "$source_dir"
check_inputs
patch_args=(--tree "$source_dir" --with-stable "${series[@]}")
if [[ "$action" == 1 ]]; then
  python3 "$patchkit" "${patch_args[@]}" --check
  printf '\nSetup check passed. Run setup again and choose 2 to prepare or 3 to build.\n'
  exit 0
fi

jobs="${LENOS_BUILD_JOBS:-4}"
if [[ "$action" == 3 ]]; then
  printf 'Parallel build jobs [%s]: ' "$jobs"
  IFS= read -r reply || exit 0
  jobs="${reply:-$jobs}"
  [[ "$jobs" =~ ^[1-9][0-9]*$ ]] || die "Enter a positive whole number of jobs."
fi

printf 'Apply patches and install build inputs into the source directory above? [y/N]: '
IFS= read -r confirmation || exit 0
case "$confirmation" in
  y|Y|yes|YES) ;;
  *) printf 'Canceled. Nothing changed.\n'; exit 0 ;;
esac

python3 "$patchkit" "${patch_args[@]}" --apply
if [[ ! -e "$inputs" && ! -L "$inputs" ]]; then
  mkdir -p -- "$source_dir/vendor"
  staging="$(mktemp -d "$source_dir/vendor/.lenos-setup.XXXXXX")"
  trap 'rm -rf -- "$staging"' EXIT
  cp -a -- "$vendor/config" "$vendor/rro" "$vendor/app" "$staging/"
  mv -T --no-clobber -- "$staging" "$inputs"
fi
check_inputs

if [[ "$action" == 2 ]]; then
  printf '\nSource prepared. Rerun setup with the same profile and choose 3 to build.\n'
  exit 0
fi

(
  cd -- "$source_dir"
  # Android's build functions are written for Bash without nounset.
  set +u
  source build/envsetup.sh
  lunch lenos_asteroids-user
  m -j"$jobs" bacon
)
output="${OUT_DIR:-out}"
[[ "$output" == /* ]] || output="$source_dir/$output"
printf '\nBuild finished. Look in %s/target/product/asteroids/ for the OTA.\n' \
  "$output"
printf 'Release signing is a separate step; see docs/build.md.\n'
