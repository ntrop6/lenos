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

The first accepted batch requests process-wide interpretation to cover
compiled callers with inlined targets. This can significantly slow apps and
increase power use. The cost, compiled-call coverage and virtual-thread
behavior are unmeasured. For native calls routed through `ArtMethod::Invoke`,
ART constructs a shadow frame and dispatches the same callbacks. A one-shot
marker lets the original execute through its normal JNI stub. Direct calls
that bypass `Invoke` are outside this path. Abstract, intrinsic and proxy
targets are unsupported. A rejected batch is bisected so one unsupported
method does not discard the rest. Assignment counts do not measure coverage.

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
