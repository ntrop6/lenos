![lenOS 2 · Waka — Nothing Phone (3a) and (3a) Pro](docs/waka.svg)

# lenOS · Waka

**Android 17 · LineageOS 24.0 · `asteroids`**

lenOS is a personal Android build for keeping work, browsing and Google apps in separate users. It starts rootless and Google-free. Network access, private data and offline appearance settings live in **Settings → lenOS**.

[Hardware verification](docs/waka-verification.md) · [Build guide](docs/build.md) · [Feature reference](docs/features.md) · [System connections](docs/system-connections.md) · [Device tree](https://github.com/ntrop6/android_device_nothing_asteroids)

## Verified on Nothing Phone (3a) · 24 December 2026

**Waka 1.0.0 booted with a locked bootloader on an A059.** Android reported
`yellow` (custom AVB key), enforcing verity and SELinux, and encrypted storage.
The running AVB digest matched the signed images after the factory reset.
See the [verification record](docs/waka-verification.md) for the exact build and checks.

> [!WARNING]
> **Known issue: PIN setup is blocked when Factory Reset Protection remains active after setup.**
> This result covers one combined build on the Phone (3a). The (3a) Pro, a complete OTA update
> and recovery from a failed locked boot remain unverified. [Relocking wipes data](docs/flash-and-lock.md)
> and is not a supported installation procedure.

## What changes on the phone

| Area | Defaults and controls |
| --- | --- |
| **Network** | Strict Quad9 DNS-over-TLS. Internet time and connectivity probes start off. Choose whether new apps get Network access in each user. |
| **Separate users** | Create Personal, Browsing or Google Apps users. Each has its own app data, permission choices and VPN configuration. |
| **Private app data** | Ordinary apps get empty standard contacts, calendar and call-history reads by default. Cross-app clipboard access is restricted. Grant exceptions per app and category. |
| **VPN visibility** | Local warnings flag recognized Google apps with a direct route and identify apps that could expose your IP before you disconnect through Android Settings. Use VPN lockdown to block traffic. |
| **Offline controls** | The Owner can add the Offline tile. An optional device-wide limit keeps zero cached processes; active services and scheduled jobs can still run. |
| **Appearance** | [Axion Theme Studio](docs/axion-ui.md) brings offline palettes, accent colors and previews into Settings. Customize Quick Settings, notifications and the launcher locally. |

The base omits Updater, Jelly, Etar, Twelve, Recorder, Glimpse and AudioFX. [Root is optional](docs/root.md).

## Choose a build

| Menu | Profile | What it adds |
| --- | --- | --- |
| **1** | [Stable](docs/features.md) | The default patch series. Start here for a Google-free build. |
| **2** | [Sandboxed Google Play](docs/sandboxed-play.md) | Compatibility for ordinary Google-signed apps installed in a chosen user. No Google APKs are bundled. |
| **3** | [Experimental](docs/experimental.md) | Additional privacy changes under development. Use a separate checkout from profile 2. |

### Build from source

First [sync a compatible LineageOS tree](docs/build.md#1-get-a-compatible-tree). Clone this patchkit **outside** that tree:

```bash
git clone https://github.com/ntrop6/lenos.git
cd lenos
./lenos-1.0-shizuku.sh setup
```

Choose a profile, then **1 Check setup**, **2 Prepare source** or **3 Prepare and build**. Supply the Android source path when asked. The build uses `lunch lenos_asteroids-user` and `m bacon`. Release signing is separate.

### Combined build tested on hardware

The [combined build](combined/README.md) is separate from the numbered profiles.
It brings together Experimental, Sandboxed Play compatibility and [Doppel](rootless-doppel/README.md)
on Android 17 CP2A. The tested variant also used a matched kernel with [built-in BakaSU v1.0.0](docs/root.md#waka-built-in-kernel-first-boot-manager).
No Play Store, Play services or Google Services Framework APKs were bundled.

Doppel runs through Android app startup and ART without requiring root or Xposed.
ART now interprets selected methods and named callers instead of the entire app.
Gallery and WhatsApp both reported hook use with **zero installation errors** in the
post-fix startup sample. See [runtime coverage and limitations](rootless-doppel/art17/README.md).

## Review and test

| Path | Contents |
| --- | --- |
| [`patches/`](patches/) | Ordered changes grouped by upstream Android project |
| [`config/`](config/) · [`rro/`](rro/) · [`patches/system_sepolicy/`](patches/system_sepolicy/) | Product configuration, resource overlays and SELinux policy |
| [`app/`](app/) · [`tools/`](tools/) | System apps, patch tooling and build helpers |
| [`tests/`](tests/) | Host checks for patch application, source and resources |

Run the source suite against a pristine compatible checkout:

```bash
LENOS_WORKSPACE=/path/to/lineage bash tests/run-tests.sh
```

These checks do not boot Android. See [GrapheneOS porting notes](docs/graphene-porting.md), [experimental provenance](experimental/docs/provenance.md) and [Axion attribution](docs/axion-ui.md) for upstream sources and deviations.

## License and credits

The patchkit is [Apache-2.0](LICENSE). Upstream components retain their respective licenses, including [Doppel](https://github.com/akano12/Doppel) under GPL-3.0-or-later. lenOS is an independent project, unaffiliated with Nothing, LineageOS, GrapheneOS or AxionOS.
