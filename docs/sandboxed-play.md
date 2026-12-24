# Sandboxed Google Play on lenOS

This is an opt-in Android 17 source integration. The regular lenOS product
does not enable the compatibility stack. Audit vendor APKs separately: the
asteroids vendor tree includes eSIM and Wi-Fi calling apps from Google.
The [combined lab](../combined/README.md) excludes these and both Google
hotword enrollment apps. The optional
build adds GrapheneOS's GmsCompat framework, companion and support library.
It does not add Play services, the Play Store, or Google Services Framework
to the system image. The [combined build booted on A059](waka-verification.md);
Play sign-in and compatibility still need testing.

## Source and build

1. Use a full LineageOS 24.0 build tree. Before syncing and patching, copy
   `vendor/lenos/config/sandboxed-play-manifest.xml` to
   `.repo/local_manifests/lenos-sandboxed-play.xml`. The manifest pins the
   companion, configuration APKs, and local log viewer to the versions used
   with this framework port. The APKs in these config repositories contain
   compatibility data, not Google services.
2. Apply the regular lenOS patches, then check and apply the separate layer:

   ```sh
   python3 vendor/lenos/tools/lenos-patch.py --tree . --check
   python3 vendor/lenos/tools/lenos-patch.py --tree . --apply
   python3 vendor/lenos/tools/lenos-patch.py --tree . --sandboxed-play --check
   python3 vendor/lenos/tools/lenos-patch.py --tree . --sandboxed-play --apply
   ```

3. Generate a dedicated `gmscompat_lib` build key with Android's
   `development/tools/make_key` into the local
   `build/make/target/product/security/gmscompat_lib` key pair. Keep that pair
   out of Git. For release signing, supply the corresponding dedicated
   `gmscompat_lib` pair in your release key directory; the signing-tools
   patch adds its key mapping. The rest of the lenOS signing requirements are
   unchanged.
4. Export `LENOS_SANDBOXED_PLAY=1` before `lunch lenos_asteroids-user` and
   the build command. This adds `GmsCompat`, its required config and library,
   `AppCompatConfig`, and `LogViewer`. It also activates framework
   compatibility in the variant. Do not mix this stack with
   `LENOS_EXPERIMENTAL` manually; use the separate combined lab for that
   configuration. Use a separate checkout for the regular build, or
   remove only this stack with `--sandboxed-play --apply --reverse`.

## Installing and using Play

Create a secondary Android user and set up its VPN or Orbot VPN routing first
if you require a tunnel. You can create a **Google Apps** compartment in
**Settings → lenOS → Privacy → Network and users**. New apps in that user start
without Network access; grant it to Play services or the Store only if needed.
`Settings → lenOS → Privacy → Sandboxed Google Play`
links to the compatibility companion once it is available for that user.

Install only the official Google-signed Play services (`com.google.android.gms`)
and Play Store (`com.android.vending`) APK sets, using Android's installer
sessions through `adb install-multiple --user <id>` for split packages.
Use a trusted source and verify package names, version sets, and signing
lineage. The package manager also checks the Google signing identity before
activating GmsCompat. Install and update each package in its intended user.
No Google sign-in is required to set up Android itself. Don’t install the
separate Google Services Framework APK.

The Google packages use the standard app sandbox. Use Android app permissions
and per-user network settings to decide what they get. If Google apps can
reach the Internet directly, the local VPN warning identifies the user at
risk; it does not block packets. Use the system's VPN lockdown option for
enforcement. Fused location can be rerouted to Android through GmsCompat;
lenOS does not add a remote network positioning provider. Turn off or stop
the Google user when its apps aren't needed; push notifications require the
user and the service to be running.

## Scope and provenance

The framework port and cross-project patch selection are based on GrapheneOS
17, using the Android 17 [LineageOS integration at `666a33f`](https://github.com/coffeegrind123/cancunf-lineage24-hardened/tree/666a33f)
as the merge reference. The listed patches retain the upstream origins where
they were used directly. The companion and configuration revisions are
recorded in the local manifest.

The lenOS integration retains the existing Network and Sensors permissions,
USB policy, radio timers, and VPN routing warning. It removes LineageOS's
Google defaults for location providers, managed provisioning, and migration.
It does not carry the reference's PairIP change, integrity spoofing, Android
Auto integration, or SMS OTP access extension. It does not provide any
guarantee that apps requiring Google certification, payment, or device
integrity checks will work.
