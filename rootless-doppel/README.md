# Rootless Doppel Android 17 lab

This lab is designed to run the management app and its database service without
Xposed, Magisk, or a root daemon. It stages Doppel's actual manager and service behind
Android's `SettingsProvider`. `LoadedApk` starts the app-side engine before
`Instrumentation.newApplication`. The [paired ART and libcore patches](art17/)
provide the interpreter callbacks. The experimental Waka build boots with
this integration. Boot and the management service alone do not prove that
an individual hook runs.

The platform loads only `/system/app/LenosDoppel/LenosDoppel.apk` for the
service implementation and bundled definitions. Package updates under `/data`
can neither replace the service nor provide its built-in definitions. The
manager is a regular preinstalled APK with its own UID. The service uses the
original Binder caller, the image APK's signing certificates, and Doppel's
per-operation user checks. Assigned apps can request their engine data and
send reports, using upstream's UID and package checks. Code in the same UID
can also make those requests. The service keeps its database under `/data/system_de/0/lenos_doppel`,
separate from any existing Xposed installation.

On first launch or when the manager lists the app, the service checks the
installed package and initializes available built-in definitions from the
user's active collection. **Restrict new apps** defaults to on. An install
marker preserves edits, including removing all assignments, across restarts
and updates. Reinstallation starts a new generation. This is lazy initialization:
changing the setting affects apps that have not yet been initialized.
System apps, updated system apps, isolated and SDK sandbox processes, the
manager and restricted backup launches are excluded. Scripts run in the
target app, not in `system_server`.

## Startup and registration failures

The ART adapter uses the same assignment retry policy as the upstream engine.
Transient service failures are retried after 100 and 300 ms, then in the
background after 2, 5, 15 and 30 seconds. A successful delayed fetch publishes
one batch and reports the late start. Calls before publication are unprotected.
No assignments is a normal result and does not schedule retries.

Only ART's `Invalid privacy target` response triggers batch splitting. A bad
dispatcher or invalid batch must surface as a registration error rather than
discarding every method individually. The `LenosArtBackendTest` cases cover
both cases and a delayed service response with a Lua result replacement.

## Wire into a disposable Android 17 build

1. Check out [Doppel](https://github.com/akano12/Doppel) at
   `61477bc593222a8420e7a93596e8c1e4c9e64ac9` and apply `doppel-manager.patch`
   at its repository root. Build `:app:assembleRelease` with Doppel's pinned
   Gradle wrapper, JDK 21, and Android SDK 37.1. Leave `keystore.properties`
   absent so Soong signs the resulting APK.
2. Apply both patches in `art17/` to their matching Android repositories.
   In the Android source tree, apply `frameworks-base.patch` at the
   `frameworks/base` repository root. In a new build-input directory such as
   `vendor/lenos-doppel-lab`, copy `Android.bp.in` to `Android.bp` and the
   unsigned APK from `app/build/outputs/apk/release/` to `Doppel-unsigned.apk`.
3. Add `PRODUCT_PACKAGES += LenosDoppel` to the lab product. Build a full
   matching image including the modified ART module, boot class path,
   framework and SettingsProvider. Installing only the APK cannot enable it.

On that image, test the manager in Owner and a secondary user, including
Doppel's `ProfileTest` with an instrumentation APK signed by the same lab key
as the installed manager. Run `XProviderDataTest` for install defaults and
profile isolation. Verify that a different UID and the shell cannot read
another app's data or mutate its rules, that uninstall and user removal clean up their
records, and that a manager APK update cannot redirect code loading under
`system_server`.

## Validation boundary

`LenosArtBackendTest` drives the Java adapter, including a Lua rule, with
simulated ART frames. The earlier Vector tests used a rooted Android 16 image.
Neither tests Android 17 native enforcement. Startup errors are logged and the
app can continue without protection. App component factories and class-loader
initialization can run before this entry point. See `art17/README.md` for
coverage and device checks before enabling a shipping profile.
