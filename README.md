![lenOS 2 · Waka — Nothing Phone (3a) and (3a) Pro](docs/waka.svg)

# lenOS · Waka

**Android 17 · LineageOS 24.0 · `asteroids`**

lenOS is a personal Android build for keeping work, browsing and Google apps in separate users. It starts rootless and Google-free. Network access, private data and offline appearance settings live in **Settings → lenOS**.

[Build guide](docs/build.md) · [Feature reference](docs/features.md) · [System connections](docs/system-connections.md) · [Device tree](https://github.com/ntrop6/android_device_nothing_asteroids)

> [!IMPORTANT]
> **Bring-up in progress.** This repository contains source patches and build tools. No Waka OTA has been verified on either phone. Bootloader relocking is unsupported. An unlocked bootloader allows someone with physical access to replace the OS. Read the [device and verified boot notes](docs/flash-and-lock.md) before flashing.

## What changes on the phone

| Area | Defaults and controls |
| --- | --- |
| **Network** | Strict Quad9 DNS-over-TLS. Internet time and connectivity probes start off. Choose whether new apps get Network access in each user. |
| **Separate users** | Create Personal, Browsing or Google Apps users. Each has its own app data, permission choices and VPN configuration. |
| **Private app data** | Ordinary apps get empty standard contacts, calendar and call-history reads by default. Cross-app clipboard access is restricted. Grant exceptions per app and category. |
| **VPN visibility** | Local warnings flag recognized Google apps with a direct route and identify apps that could expose your IP before you disconnect through Android Settings. Use VPN lockdown to block traffic. |
| **Offline controls** | The Owner can add the Offline tile. An optional device-wide limit keeps zero cached processes; active services and scheduled jobs can still run. |
| **Appearance** | [Axion Theme Studio](docs/axion-ui.md) brings offline palettes, accent colors and previews into Settings. Customize Quick Settings, notifications and the launcher locally. |

The base omits Updater, Jelly, Etar, Twelve, Recorder, Glimpse and AudioFX. [Optional root packaging](docs/root.md) is a separate post-build step.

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

### Android 17 runtime lab

The [rootless Doppel lab](rootless-doppel/README.md) connects Doppel’s rule manager to Android app startup and ART. It is **outside all three profiles**. The [runtime notes and probe](rootless-doppel/art17/README.md) describe callback coverage, process-wide interpretation costs and the tests still needed on Android 17. The standard Private app data controls work independently of this lab.

The separate [Waka combined build](combined/README.md) layers Experimental, Sandboxed Play and the Doppel lab on Android 17 CP2A. It is an opt-in source integration, not a verified release.

## Review and test

| Path | Contents |
| --- | --- |
| [`patches/`](patches/) | Ordered changes grouped by upstream Android project |
| [`config/`](config/) · [`rro/`](rro/) · [`sepolicy/`](sepolicy/) | Product configuration, resource overlays and SELinux policy |
| [`app/`](app/) · [`tools/`](tools/) | System apps, patch tooling and build helpers |
| [`tests/`](tests/) | Host checks for patch application, source and resources |

Run the source suite against a pristine compatible checkout:

```bash
LENOS_WORKSPACE=/path/to/lineage bash tests/run-tests.sh
```

These checks do not boot Android. See [GrapheneOS porting notes](docs/graphene-porting.md), [experimental provenance](experimental/docs/provenance.md) and [Axion attribution](docs/axion-ui.md) for upstream sources and deviations.

## License and credits

The patchkit is [Apache-2.0](LICENSE). Upstream components retain their respective licenses, including [Doppel](https://github.com/akano12/Doppel) under GPL-3.0-or-later. lenOS is an independent project, unaffiliated with Nothing, LineageOS, GrapheneOS or AxionOS.
