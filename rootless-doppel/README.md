# Rootless Doppel management lab

This lab is designed to run the management app and its database service without
Xposed, Magisk, or a root daemon. It stages Doppel's actual manager and service behind
Android's `SettingsProvider`. **It does not load the app-process hook engine.**
Assignments set here have no effect on other apps. This patch is outside the
normal lenOS build profiles.

The platform loads only `/system/app/LenosDoppel/LenosDoppel.apk` for the
service implementation and bundled definitions. Package updates under `/data`
can neither replace the service nor provide its built-in definitions. The
manager is a regular preinstalled APK with its own UID. The service uses the
original Binder caller, the image APK's signing certificates, and Doppel's
per-operation user checks. Ordinary app UIDs have no engine endpoint in this
lab. The service keeps its database under `/data/system_de/0/lenos_doppel`,
separate from any existing Xposed installation.

## Wire into a disposable Android 17 build

1. Check out [Doppel](https://github.com/akano12/Doppel) at
   `61477bc593222a8420e7a93596e8c1e4c9e64ac9` and apply `doppel-manager.patch`
   at its repository root. Build `:app:assembleRelease` with Doppel's pinned
   Gradle wrapper, JDK 21, and Android SDK 37.1. Leave `keystore.properties`
   absent so Soong signs the resulting APK.
2. In the Android source tree, apply `frameworks-base.patch` at the
   `frameworks/base` repository root. In a new build-input directory such as
   `vendor/lenos-doppel-lab`, copy `Android.bp.in` to `Android.bp` and the
   unsigned APK from `app/build/outputs/apk/release/` to `Doppel-unsigned.apk`.
3. Add `PRODUCT_PACKAGES += LenosDoppel` to the lab product. `m SettingsProvider
   LenosDoppel` builds the components; booting a lab image is required to test
   the Binder path.

On that image, test the manager in Owner and a secondary user, including
Doppel's `ProfileTest` with an instrumentation APK signed by the same lab key
as the installed manager. Verify that a different package and the shell cannot
read or mutate the service, that uninstall and user removal clean up their
records, and that a manager APK update cannot redirect code loading under
`system_server`.

## Remaining runtime work

The Vector lab results tested a rooted Xposed runtime. Porting that loader
would still leave its ART text patching and `system_server` trampolines, which
conflict with Android's `execmod` and physical-device `execmem` restrictions.
The app hook backend needs an ART integration built from matching Android 17
sources and device validation under enforcing SELinux. Only then can lenOS
enable hook assignment by default and verify that the policy takes effect
before an app's code runs. Imported scripts must stay out of `system_server`.
