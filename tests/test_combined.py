"""Regression checks for the opt-in CP2A integration."""
import subprocess
import sys
import tempfile
import unittest

from harness import VENDOR


class TestCombined(unittest.TestCase):
    def run_tool(self, *args):
        return subprocess.run(
            [sys.executable, VENDOR / "tools/lenos-patch.py", *args],
            text=True, capture_output=True,
        )

    def test_doppel_and_play_are_ordered_without_lowering_api_lint(self):
        result = self.run_tool("--combined", "--list")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("tools/metalava\t", result.stdout)
        framework = [line.split("\t")[1] for line in result.stdout.splitlines()
                     if line.startswith("frameworks/base\t")]
        self.assertEqual(framework[-3:], [
            "frameworks-base.patch", "0001-lenos-android17-gmscompat.patch",
            "frameworks_base.patch",
        ])
        for flag in ([], ["--experimental"], ["--sandboxed-play"]):
            regular = self.run_tool("--list", *flag)
            self.assertEqual(regular.returncode, 0, regular.stderr)
            self.assertNotIn("frameworks-base.patch", regular.stdout)
            self.assertNotIn("vendor/nothing/asteroids\t", regular.stdout)

    def test_missing_lab_input_blocks_apply_before_source_changes(self):
        with tempfile.TemporaryDirectory() as tree:
            result = self.run_tool("--combined", "--tree", tree, "--apply")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("missing Doppel lab input", result.stderr)
