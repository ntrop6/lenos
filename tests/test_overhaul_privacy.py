"""Regression checks for the lenOS network, compartment and sharing controls."""

from xml.etree import ElementTree
import unittest

from harness import LenosPatchTest, VENDOR, java_syntax_errors


class TestNetworkPrivacy(LenosPatchTest):
    PROJECT = "frameworks/base"
    PATCHES = [
        "0025-lenos-network-permission.patch",
        "0032-lenos-network-privacy-defaults.patch",
    ]

    def test_new_app_default_is_per_user_and_not_reapplied_to_updates(self):
        self.assert_contains(
            "services/core/java/com/android/server/pm/permission/SpecialRuntimePermUtils.java",
            "Settings.Secure.LENOS_ALLOW_NEW_APP_NETWORK, 1, userId",
        )
        self.assert_contains(
            "services/permission/java/com/android/server/permission/access/permission/"
            "PermissionService.kt",
            "params.isNewlyInstalledInUserId(userId)",
            "!permissionStates.contains(perm)",
        )

    def test_ntp_gates_transport_as_well_as_scheduled_polls(self):
        self.assert_contains(
            "core/java/android/util/NtpTrustedTime.java",
            "Settings.Global.LENOS_NETWORK_TIME_ENABLED, 0",
        )
        self.assert_contains(
            "services/core/java/com/android/server/timedetector/NetworkTimeUpdateService.java",
            "Settings.Global.LENOS_NETWORK_TIME_ENABLED, 0",
            "mAlarmManager.cancel(mOnAlarmListener);",
        )


class TestScreenOffClipboard(LenosPatchTest):
    PROJECT = "frameworks/base"
    PATCHES = [
        "0015-lenos-secure-paste.patch",
        "0016-lenos-cross-profile-clipboard.patch",
        "0033-lenos-screen-off-clipboard.patch",
    ]

    def test_screen_off_uses_the_local_clipboard_overload(self):
        self.assert_contains(
            "services/core/java/com/android/server/clipboard/ClipboardService.java",
            "Settings.Secure.CLIPBOARD_CLEAR_ON_SCREEN_OFF, 0, userId",
            "setPrimaryClipInternalLocked(clipboard, null,",
        )


class TestCleanShare(unittest.TestCase):
    def test_sharing_app_is_preinstalled_without_privileges(self):
        source = VENDOR / "app/LenosCleanShare"
        manifest = ElementTree.parse(source / "AndroidManifest.xml")
        self.assertEqual(manifest.findall("uses-permission"), [])
        android = "{http://schemas.android.com/apk/res/android}"
        self.assertIsNone(manifest.getroot().get(android + "sharedUserId"))
        provider = manifest.find("application/provider")
        self.assertEqual(provider.get(android + "exported"), "false")
        self.assertIn("PRODUCT_PACKAGES += LenosCleanShare",
                      (VENDOR / "config/lenos.mk").read_text())


class TestOfflineTile(LenosPatchTest):
    PROJECT = "frameworks/base"
    PATCHES = ["0034-lenos-offline-tile.patch"]

    def test_tile_is_registered_and_available_to_add_but_not_default(self):
        config = ElementTree.fromstring(self.text("packages/SystemUI/res/values/config.xml"))
        for name in ("quick_settings_tiles_stock", "quick_settings_tiles_default"):
            tile_specs = config.find(f"./string[@name='{name}']").text.strip().split(",")
            self.assertEqual("lenos_offline" in tile_specs, name == "quick_settings_tiles_stock")
        self.assert_contains(
            "packages/SystemUI/src/com/android/systemui/statusbar/connectivity/ConnectivityModule.kt",
            "@StringKey(LenosOfflineTile.TILE_SPEC)",
            "fun bindLenosOfflineTile(",
            "fun provideLenosOfflineTileConfig(",
            "labelRes = R.string.lenos_offline_tile_label",
        )
        self.assert_java_syntax("packages/SystemUI/src/com/android/systemui/qs/tiles/LenosOfflineTile.java")
        self.assert_xml("packages/SystemUI/res/values/strings_lenos_offline.xml")

    def test_radio_changes_use_stock_confirmation_and_recheck_policy(self):
        tiles = "packages/SystemUI/src/com/android/systemui/qs/tiles"
        self.assert_contains(
            f"{tiles}/AirplaneModeTile.java",
            "TelephonyProperties.in_ecm_mode()", "mayStartSatelliteWarningDialog(",
        )
        self.assert_contains(
            f"{tiles}/LenosOfflineTile.java", "requestAirplaneMode(!offline)",
            "keyguard.isMethodSecure() && keyguard.isShowing()", "users.isSystemUser()",
            "UserManager.DISALLOW_CHANGE_WIFI_STATE", "UserManager.DISALLOW_CONFIG_BLUETOOTH",
            "WifiManager.WIFI_STATE_DISABLED", "BluetoothAdapter.STATE_OFF",
        )


class TestPrivateDataPolicy(LenosPatchTest):
    PROJECT = "frameworks/base"
    PATCHES = [
        "0001-ssaid-rotate-on-reinstall.patch",
        "0015-lenos-secure-paste.patch",
        "0033-lenos-screen-off-clipboard.patch",
        "0035-lenos-private-app-data.patch",
    ]

    def test_rules_are_per_user_and_require_a_match_to_the_current_install(self):
        policy = "services/core/java/com/android/server/pm/permission/LenosPrivateDataPolicy.java"
        settings = "core/java/com/android/internal/privacy/LenosPrivateDataSettings.java"
        self.assert_contains(policy, "UserHandle.getUserId(uid)",
                             "getPackageInfoAsUser(packageName, 0, userId)", "info.uid != uid")
        self.assert_contains(settings, "Settings.Secure.getStringForUser",
                             "Settings.Secure.putStringForUser", "app.firstInstallTime",
                             "!value.startsWith(generation)")
        self.assert_contains(
            "packages/SettingsProvider/src/com/android/providers/settings/SettingsProvider.java",
            "LenosPrivateDataSettings.isPolicyKey(name)",
            "Manifest.permission.WRITE_SECURE_SETTINGS) == PackageManager.PERMISSION_GRANTED",
        )
        for path in (policy, settings):
            self.assert_java_syntax(path)

    def test_policy_soft_denies_provider_reads_and_keeps_secure_paste(self):
        permissions = "services/core/java/com/android/server/pm/permission/PermissionManagerService.java"
        clipboard = "services/core/java/com/android/server/clipboard/ClipboardService.java"
        self.assert_contains(
            permissions,
            "fromDatasource && forDataDelivery",
            "hidePrivateData ? AppOpsManager.MODE_IGNORED",
            "return PermissionChecker.PERMISSION_SOFT_DENIED;",
        )
        self.assert_contains(
            clipboard,
            "ExtSettings.ALLOW_CLIPBOARD_READ_BY_DEFAULT.get(getContext())",
            "|| LenosPrivateDataPolicy.allows(getContext(), uid, packageName,",
            "LenosPrivateDataSettings.CLIPBOARD",
            "|| privateDataAllowsClipboard(li.mUid, li.mPackageName)",
        )
        self.assert_java_syntax(permissions)
        self.assert_java_syntax(clipboard)


class TestPrivateDataApp(unittest.TestCase):
    def test_preinstalled_app_has_only_its_required_permissions(self):
        source = VENDOR / "app/LenosPrivateData"
        manifest = ElementTree.parse(source / "AndroidManifest.xml")
        android = "{http://schemas.android.com/apk/res/android}"
        self.assertEqual({p.get(android + "name") for p in manifest.findall("uses-permission")}, {
            "android.permission.QUERY_ALL_PACKAGES",
            "android.permission.WRITE_SECURE_SETTINGS",
        })
        self.assertIn("PRODUCT_PACKAGES += LenosPrivateData",
                      (VENDOR / "config/lenos.mk").read_text())
        self.assertEqual(java_syntax_errors(
            source / "src/org/lenos/privatedata/PrivateDataActivity.java"), 0)
