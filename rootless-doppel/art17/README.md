# Android 17 ART lab: boolean returns

These are paired source patches for the first native primitive of the Doppel
backend. `VMRuntime.setLenosDoppelBooleanResult(Method, int)` replaces the
successful result of a managed, non-intrinsic boot-class boolean method inside
the current debuggable app process. `0` and `1` set the result; `-1` removes the
override. The JNI entry rejects the zygote, `system_server`, isolated processes,
and non-debuggable apps.

The implementation uses ART's method-exit instrumentation. It temporarily
deoptimizes the app process so compiled callers cannot bypass the listener by
inlining the method. Removing the last override removes the listener and its
deoptimization request. This does not rewrite executable pages or require
Magisk, Zygisk, or an SELinux policy change.

Apply the patches together in a lab tree:

| Patch | Repository | Base |
|---|---|---|
| `art.patch` | `art` | [`747707d6ce1c145f2249f120c692e0aeb2b8a257`](https://github.com/LineageOS/android_art/commit/747707d6ce1c145f2249f120c692e0aeb2b8a257) |
| `libcore.patch` | `libcore` | [`13a47e53a9ac5072e65580636d4d002935e80294`](https://github.com/LineageOS/android_libcore/commit/13a47e53a9ac5072e65580636d4d002935e80294) |

The device test is a debuggable ordinary-UID app built against the patched
platform. First confirm `TextUtils.isDigitsOnly("a")` is `false`, register `1`
for `TextUtils.isDigitsOnly(CharSequence)`, confirm it becomes `true`, and
remove the override and confirm `false` again. A separate process should still
return `false` while the first has its override. Test both direct and
reflective calls, including a warmed call site.

This is not connected to the [Doppel management lab](../README.md) or to a
shipping lenOS profile. The patches cover one result type and successful
returns. They do not yet marshal arguments, run Doppel callbacks, skip original
methods, or change exceptions. Production integration also needs trusted
per-app registration, a less costly way to handle compiled callers, and tests
on the built Android 17 runtime with SELinux enforcing.
