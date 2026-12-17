"""Source checks for the local image and link share targets."""
from __future__ import annotations

import unittest

from harness import SourceTreeTest

APP = "app/LenosCleanShare"
SRC = f"{APP}/src/org/lenos/cleanshare"


class TestOpsecTools(SourceTreeTest):
    def test_image_scrubber_reencodes_without_metadata(self):
        self.assert_contains(
            f"{SRC}/ImageScrubber.java",
            "ImageDecoder.decodeBitmap",
            "bitmap.compress",
            "UUID.randomUUID()",
            "MAX_DIMENSION",
            "image/png",
            "image/webp",
            "image/jpeg",
        )
        self.assert_not_contains(
            f"{SRC}/ImageScrubber.java",
            "ExifInterface",
            "setAttribute",
            "TAG_GPS",
        )

    def test_share_target_and_save_path(self):
        self.assert_contains(
            f"{SRC}/ScrubActivity.java",
            "Intent.ACTION_SEND",
            "Intent.ACTION_SEND_MULTIPLE",
            "FileProvider.getUriForFile",
            "FLAG_GRANT_READ_URI_PERMISSION",
            "MediaStore.Images.Media",
            "RELATIVE_PATH",
            "IS_PENDING",
            "ClipData",
        )
        self.assert_contains(
            f"{APP}/AndroidManifest.xml",
            'android:name=".ScrubActivity"',
            'android:name="android.intent.action.SEND"',
            'android:name="android.intent.action.SEND_MULTIPLE"',
            'android:mimeType="image/*"',
            'androidx.core.content.FileProvider',
        )

    def test_manifest_exports_are_intentional(self):
        self.assert_contains(
            f"{APP}/AndroidManifest.xml",
            'android:name=".ScrubActivity"',
            'android:name=".ScrubTextActivity"',
            'android:authorities="org.lenos.cleanshare.files"',
            'android:exported="false"',
            'android:grantUriPermissions="true"',
        )

    def test_app_has_no_network_permission_or_code(self):
        manifest = self.text(f"{APP}/AndroidManifest.xml")
        self.assertNotIn("android.permission.INTERNET", manifest)
        for rel in (
                f"{SRC}/ImageScrubber.java",
                f"{SRC}/ScrubActivity.java",
                f"{SRC}/LinkScrubber.java",
                f"{SRC}/ScrubTextActivity.java"):
            body = self.text(rel)
            self.assertNotIn("java.net.", body, rel)
            self.assertNotIn("HttpURLConnection", body, rel)
            self.assertNotIn("Socket", body, rel)

    def test_resources_and_java_parse(self):
        for rel in (
                f"{APP}/AndroidManifest.xml",
                f"{APP}/res/layout/activity_scrub.xml",
                f"{APP}/res/values/strings.xml",
                f"{APP}/res/xml/file_paths.xml"):
            self.assert_xml(rel)
        for rel in (
                f"{SRC}/ImageScrubber.java",
                f"{SRC}/ScrubActivity.java",
                f"{SRC}/LinkScrubber.java",
                f"{SRC}/ScrubTextActivity.java"):
            self.assert_java_syntax(rel)


if __name__ == "__main__":
    unittest.main()
