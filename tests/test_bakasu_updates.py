import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from harness import VENDOR

sys.path.insert(0, str(VENDOR / "tools"))
import lenos_root as root


class TestReleaseCheck(unittest.TestCase):
    def setUp(self):
        self.name = "BakaSU_v1.0.0_35341-arm64-v8a-release.apk"
        self.asset = dict(name=self.name, size=42, digest="sha256:" + "a" * 64,
                          browser_download_url="https://github.com/Baka-SU/BakaSU/releases/download/v1.0.0/" + self.name)
        self.release = dict(tag_name="v1.0.0", draft=False, prerelease=False,
                            assets=[self.asset])

    def test_resolves_official_latest_across_version_renumbering(self):
        responses = [self.release, {"sha": "b" * 40}]
        with patch.object(root.urllib.request, "urlopen", side_effect=[
            io.BytesIO(json.dumps(body).encode()) for body in responses
        ]):
            self.assertEqual(root.latest_bakasu()["source_commit"], "b" * 40)

    def test_rejects_redirected_asset_and_ambiguous_release(self):
        for assets in ([dict(self.asset, browser_download_url="https://example.org/a.apk")],
                       [self.asset, self.asset], [dict(self.asset, digest="")]):
            with self.subTest(assets=assets), patch.object(
                root.urllib.request, "urlopen",
                return_value=io.BytesIO(json.dumps(dict(self.release, assets=assets)).encode()),
            ), self.assertRaises(root.RootError):
                root.latest_bakasu()

    def test_new_candidate_staged_only_after_verification_and_not_promoted(self):
        _, profile = root.load_profiles(root.DEFAULT_PROFILES, "bakasu")
        release = dict(tag="v1.0.0", sha256="a" * 64, name=self.name,
                       source_commit="b" * 40, url=self.asset["browser_download_url"])
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            root, "latest_bakasu", return_value=release
        ), patch.object(root, "download"), patch.object(root, "verify_manager"), patch.object(
            root.subprocess, "run"
        ) as verify:
            cache = Path(tmp)
            candidate = cache / "releases" / release["sha256"]
            candidate.mkdir(parents=True)
            verify.return_value = subprocess.CompletedProcess([], 1, "")
            with self.assertRaisesRegex(root.RootError, "signature"):
                root.check_bakasu_release(profile, cache, cache)
            self.assertFalse((candidate / "release.json").exists())
            verify.return_value = subprocess.CompletedProcess(
                [], 0, "V2 Signer: certificate SHA-256 digest: " + profile["manager"]["cert_sha256"])
            with self.assertRaisesRegex(root.RootError, "pins differ"):
                root.check_bakasu_release(profile, cache, cache)
            self.assertEqual(json.loads((candidate / "release.json").read_text()), release)
