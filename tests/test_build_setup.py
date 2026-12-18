"""Exercise the guided menu without a full Android checkout or a device."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from harness import VENDOR


class TestBuildSetup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="lenos-setup-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.tree = self.root / "Android source"
        self.patchkit = self.root / "patchkit"
        for directory in ("tools", "config", "rro", "app/LenosCleanShare", "app/LenosPrivateData"):
            (self.patchkit / directory).mkdir(parents=True)
        for directory in ("build", "device/nothing/asteroids"):
            (self.tree / directory).mkdir(parents=True)
        (self.tree / "device/nothing/asteroids/lineage_asteroids.mk").touch()
        (self.patchkit / "tools/lenos-patch.py").write_text(
            "import os, sys\n"
            "with open(os.environ['LENOS_TEST_LOG'], 'a') as record:\n"
            "    print(sys.argv[1:], file=record)\n"
        )
        (self.tree / "build/envsetup.sh").write_text(
            'lunch() { printf "lunch %s\\n" "$*" >> "$LENOS_TEST_LOG"; }\n'
            'm() { printf "m %s; experimental=%s; play=%s; root=%s\\n" "$*" '
            '"$LENOS_EXPERIMENTAL" "$LENOS_SANDBOXED_PLAY" "$LENOS_ROOT" >> "$LENOS_TEST_LOG"; }\n'
        )
        self.log = self.root / "commands"
        self.env = dict(os.environ, LENOS_VENDOR=str(self.patchkit),
                        LENOS_SOURCE=str(self.tree), LENOS_TEST_LOG=str(self.log))

    def run_setup(self, answers):
        return subprocess.run(
            ["bash", str(VENDOR / "lenos-1.0-shizuku.sh"), "setup"],
            input=answers, env=self.env, capture_output=True, text=True, timeout=15,
        )

    def test_default_is_read_only_and_accepts_a_path_with_spaces(self):
        result = self.run_setup("\n\n\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("'--check'", self.log.read_text())
        self.assertFalse((self.tree / "vendor").exists())

    def test_cancel_does_not_apply_patches(self):
        result = self.run_setup("1\n2\n\nn\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.log.exists())
        self.assertFalse((self.tree / "vendor").exists())

    def test_play_profile_reports_missing_dependencies_before_patching(self):
        (self.patchkit / "config/sandboxed-play-manifest.xml").write_text(
            '<manifest><project path="packages/apps/GmsCompat" '
            'revision="0123456789012345678901234567890123456789" /></manifest>'
        )
        result = self.run_setup("2\n2\n\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Missing or wrong revision: packages/apps/GmsCompat", result.stderr)
        self.assertIn("docs/sandboxed-play.md", result.stderr)
        self.assertFalse(self.log.exists())

    def test_build_uses_the_selected_profile_and_jobs(self):
        self.env["LENOS_ROOT"] = "bakasu"
        result = self.run_setup("3\n3\n\n6\ny\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        log = self.log.read_text()
        self.assertIn("'--experimental', '--apply'", log)
        self.assertIn("lunch lenos_asteroids-user", log)
        self.assertIn("m -j6 bacon; experimental=1; play=0; root=none", log)
        self.assertTrue((self.tree / "vendor/lenos/app").is_dir())
        self.assertTrue((self.tree / "vendor/lenos/app/LenosCleanShare").is_dir())
        self.assertTrue((self.tree / "vendor/lenos/app/LenosPrivateData").is_dir())
