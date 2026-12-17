"""Source-level regression checks for route warnings and local Settings controls."""

import unittest
from pathlib import Path
from xml.etree import ElementTree

from harness import LenosPatchTest


class TestGoogleAppNetworkWarning(LenosPatchTest):
    PROJECT = "packages/modules/Connectivity"
    PATCHES = ["0003-lenos-google-app-network-warning.patch"]
    SERVICE = "service/src/com/android/server/ConnectivityService.java"
    WARNING = "service/src/com/android/server/connectivity/GoogleAppNetworkWarning.java"

    def test_warning_uses_the_app_uid_and_rejects_bypassable_routes(self):
        self.assert_contains(
            self.SERVICE,
            "final NetworkAgentInfo direct = getDefaultNetworkForUid(uid);",
            "!hasInternetPermission(uid)",
            "final NetworkAgentInfo vpn = getVpnForUid(uid);",
            "vpn.networkAgentConfig.allowBypass",
            "range.contains(uid)",
            "route.getType() == RouteInfo.RTN_THROW",
            "return !hasIpv4Default || !hasIpv6Default;",
        )

    def test_notification_stays_in_the_apps_user(self):
        self.assert_contains(
            self.WARNING,
            "mHasDirectInternet.test(app.uid)",
            "mContext.createContextAsUser(user, 0)",
            "Settings.ACTION_VPN_SETTINGS",
            "Notification.VISIBILITY_SECRET",
        )


class TestLocalSettingsControls(LenosPatchTest):
    PROJECT = "packages/apps/Settings"
    PATCHES = [
        "0001-lenos-ext-settings-ui.patch",
        "0002-lenos-disable-user-apps.patch",
        "0003-lenos-user-app-installs.patch",
        "0004-lenos-panel.patch",
        "0005-lenos-usb-port-security.patch",
        "0006-lenos-axion-palette-controls.patch",
        "0007-lenos-connectivity-checks-setting.patch",
        "0008-lenos-axion-theme-studio.patch",
    ]
    PANEL = "src/com/android/settings/lenos/LenosSettingsFragment.java"
    XML = "res/xml/lenos_settings.xml"

    def test_palette_and_seed_are_independent_of_overlay_writes(self):
        panel = self.text(self.PANEL)
        style = panel.split("private boolean setMonetStyle(", 1)[1].split(
            "private JSONObject readMonetSettings(", 1)[0]
        seed = panel.split("private boolean setCustomMonetSeed(", 1)[1].split(
            "private String currentThemeValue(", 1)[0]
        self.assertNotIn("CATEGORY_SYSTEM_PALETTE", style)
        self.assertNotIn("CATEGORY_THEME_STYLE", seed)
        self.assertNotIn("setEnabled(", style + seed)
        self.assertIn('seed.matches("#?[0-9a-fA-F]{6}")', seed)
        self.assert_xml(self.XML)

    def test_probe_toggle_is_admin_only_and_device_wide(self):
        self.assert_contains(
            self.PANEL,
            "users.isAdminUser()",
            "Settings.Global.CAPTIVE_PORTAL_MODE_PROMPT",
            "Settings.Global.CAPTIVE_PORTAL_MODE_IGNORE",
        )

    def test_axion_studio_hosts_original_preview_components(self):
        studio = "src/com/android/settings/lenos/axion/AxionThemeStudio.kt"
        self.assert_contains(self.XML, 'android:fragment="com.android.settings.lenos.axion.AxionThemeStudio"')
        self.assert_contains(
            studio, "HorizontalPager(", "WorkspacePreview()", "CalculatorPreview()",
            "QuickSettingsPreview()", "AdvancedColorsCard(",
        )


class TestAxionPaletteEngine(LenosPatchTest):
    PROJECT = "frameworks/base"
    PATCHES = ["0031-lenos-axion-palette-engine.patch"]

    def test_tuning_is_opt_in_and_keeps_the_original_color_at_zero_boost(self):
        self.assert_contains(
            "packages/SystemUI/src/com/android/systemui/theme/ThemeOverlayController.java",
            'settings.optBoolean("_fidelity_enabled", false)',
            'settings, "_contrast_level", mContrast',
            "if (mAxionChromaBoost == 0) return color;",
            "CamUtils.lstarFromInt(color)",
        )


class TestLocalProductDefaults(unittest.TestCase):
    def test_fresh_installs_do_not_run_connectivity_probes(self):
        overlay = (Path(__file__).resolve().parents[1]
                   / "rro/LenosSettingsProviderOverlay/res/values/defaults.xml")
        value = ElementTree.parse(overlay).find(".//integer[@name='def_lenos_captive_portal_mode']")
        self.assertIsNotNone(value)
        self.assertEqual(value.text, "0")

    def test_play_components_are_only_added_by_the_optional_product_flag(self):
        root = Path(__file__).resolve().parents[1]
        makefile = (root / "config/lenos.mk").read_text()
        body = makefile.split("$(LENOS_SANDBOXED_PLAY)),)\n", 1)[1]
        product, _ = body.split("\nPRODUCT_PRODUCT_PROPERTIES += ro.lenos.sandboxed_play=true", 1)
        self.assertIn("PRODUCT_PACKAGES += GmsCompat AppCompatConfig LogViewer", product)
        manifest = ElementTree.parse(root / "config/sandboxed-play-manifest.xml")
        projects = manifest.findall("project")
        self.assertTrue(projects)
        for project in projects:
            self.assertRegex(project.get("revision"), r"^[0-9a-f]{40}$")
            self.assertNotIn("vendor/gms", project.get("path"))
