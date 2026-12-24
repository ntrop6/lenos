# Android 17 ART lab: managed and native method callbacks

`VMRuntime.registerLenosDoppel` registers batches of reflected executables
for the current app process. The JNI entry checks the UID range, boot-class
dispatcher, calling class, signature and batch bounds. It rejects zygote,
`system_server`, isolated processes and SDK sandboxes. Debuggability is not
required. Registrations and their class loaders live until process exit.

The interpreter passes `[receiver, result, throwable, state, skip, ...args]`
to `LenosDoppelRuntime.dispatch`. The manager APK supplies `LenosArtBackend`
and Doppel's `XCore` in the app process. Before callbacks can change arguments
or supply an early outcome. After callbacks run in reverse order and can
replace a result or exception. The interpreter checks types when restoring
arguments and returning to the caller. Nested calls from the original method
are eligible; callbacks themselves suppress reentry on their thread.

Each accepted batch switches only its managed targets and explicitly named
callers to the interpreter, with at most one stack walk per batch. Other
methods keep their normal compiled entry points. This avoids forcing the
entire app into the interpreter. Already-inlined calls outside the registered
callers may bypass callbacks. Measure coverage and cold-start times on the
target device before relying on this experimental configuration.
For native calls routed through `ArtMethod::Invoke`,
ART constructs a shadow frame and dispatches the same callbacks. A one-shot
marker lets the original execute through its normal JNI stub. Direct calls
that bypass `Invoke` are outside this path. Abstract, intrinsic and proxy
targets are unsupported. A rejected batch is bisected so one unsupported
method does not discard the rest. Assignment counts do not measure coverage.

### Android 17 restricted methods

The Waka framework contains a fixed set of 103 exact boot method descriptors
shared by 401 built-in definitions. This includes 25 definitions identified
from CP2A install errors and three concrete sensor queue callbacks. Four
omit their return type; only their known
`int` or `void` signatures qualify. Review the list when updating
the platform or Doppel. From this directory run:

```
python3 targets.py "$DOPPEL/app/src/main/assets/hooks.json" \
    "$ANDROID_BUILD_TOP/out/soong/hiddenapi/hiddenapi-flags.csv"
```

The APK passes a descriptor token only for matching built-ins. The framework
resolves it against its own set and passes the method directly to ART. No
hidden method is returned to scripts. The two display panel definitions use
a typed operation on the process-local DisplayInfo instead of looking up its
restricted fields from Lua. No hidden API policy change is required.

Build the manager, framework, and ART together. Installing a manager update
under `/data/app` does not replace the engine loaded from the system image.

Apply the patches together in a lab tree:

| Patch | Repository | Base |
|---|---|---|
| `art.patch` | `art` | [`747707d6ce1c145f2249f120c692e0aeb2b8a257`](https://github.com/LineageOS/android_art/commit/747707d6ce1c145f2249f120c692e0aeb2b8a257) |
| `libcore.patch` | `libcore` | [`13a47e53a9ac5072e65580636d4d002935e80294`](https://github.com/LineageOS/android_libcore/commit/13a47e53a9ac5072e65580636d4d002935e80294) |

Apply the framework and manager patches from [the parent directory](../README.md)
as well. With SELinux enforcing on Android 17 arm64, use two ordinary release
apps under different UIDs. Compare first-launch Android ID and sensor results
with a peer whose assignments were removed, then restart and retest. Check
direct, reflective, warmed and precompiled calls, object/primitive/void
outcomes, nested calls, exceptions and GC during callbacks. Repeat under a
secondary user, after uninstall/reinstall and after an OTA. Verify an app
cannot register its own dispatcher. Measure startup, sustained CPU, memory
and frame times against an unmodified image before promotion.

## Synthetic end-to-end probe

Copy `probe/` to a lab build directory, rename `Android.bp.in` to `Android.bp`
and build `m LenosDoppelProbe`. Install the resulting APK as a normal data
app, not a product package. It needs no permissions. Start it once with
no custom rules assigned. Import `probe/hooks.json` through Doppel's hook
editor, assign the `LenosProbe` group to the probe alone, then force-stop and
relaunch. Remove the assignments, force-stop and repeat to check reversibility.

| Output | Baseline | Assigned |
|---|---|---|
| Direct and reflective | `input` | `masked:local` |
| Exception | `original exception` | `recovered` |
| Native | `unbound` | `skipped` |

`bad registers` indicates corruption of a wide argument. The unbound native
method checks early return only; also test real JNI calls with and without a
modified result. These are expected outcomes, not recorded device results.
