# System connections

These are the network settings lenOS is known to change or expose. This is a
source inventory, not a network capture. It does not cover proprietary firmware,
every vendor component, user-installed software, or websites that those apps
contact.

| Component | Trigger and destination | Control |
|---|---|---|
| Private DNS | Android DNS resolution; new installs use strict DNS-over-TLS to `dns.quad9.net` | The stock Private DNS dialog is available in **Settings → lenOS → Privacy → Network and users**. Choose the resolver explicitly or configure DNS in your VPN. lenOS does not silently downgrade strict DNS. |
| Internet and captive-portal probes | When enabled, network validation contacts `cp.cloudflare.com/generate_204` | Off for new installs. The device-wide switch is under **lenOS → Privacy**. Reconnect for the setting to apply to a network monitor. |
| Internet time | When enabled, Android SNTP queries the configured host (`pool.ntp.org` offered by default) | Off by default. Network and users offers a switch, editable endpoint and cached-sample status. The phone can still use other Android time sources, including its carrier. |
| GNSS assistance | SUPL and PSDS can contact carrier or vendor servers when explicitly enabled | Off by default. See **Settings → Location → Network assistance**. GNSS can work without network assistance. |
| OS maintenance | lenOS has no updater polling service | Signed updates are installed manually. WebView and Android security updates still need to be maintained through new builds. |
| Google Play | When installed and permitted, Play can contact Google from its Android user | The base image contains no Google packages. Optional sandboxed Play uses Android app permissions and per-user VPN rules. The warning is informational; VPN lockdown is the enforcement control. |
| Local diagnostics and sharing | Explicit user action; cleaning files and links does not open or upload them | Share or export deliberately from the standard Android interface. |

Mobile carrier registration, DHCP, Wi-Fi association, and connections made by
apps you allow are outside the no-background-service goal. Switching Android
users does not separate modem or SIM identity. This inventory should be compared
against a capture on the target phone before making broader claims.
