# SPDX-License-Identifier: 0BSD
import sys
import tempfile
import unittest
from pathlib import Path
from subprocess import CalledProcessError
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import update
from update import current, discover


class DiscoveryTests(unittest.TestCase):
    url = ("https://downloads.pocketbard.app/desktop/releases/v3.2.4-b245/"
           "pocketbard-3.2.4-245-linux-amd64.tar.gz")

    def test_discovers_official_link(self):
        self.assertEqual(discover(f'<a href="{self.url}">Linux</a>'),
                         ("3.2.4", 245, self.url))

    def test_duplicate_links_are_ok(self):
        self.assertEqual(discover(f'"{self.url}" "{self.url}"')[1], 245)

    def test_rejects_missing_inconsistent_and_ambiguous_links(self):
        for page in ("no download", self.url.replace("3.2.4-245", "3.2.5-245"),
                     f'"{self.url}" "{self.url.replace("245", "246")}"'):
            with self.subTest(page=page), self.assertRaises(ValueError):
                discover(page)

    def test_reads_recipe_without_executing_it(self):
        self.assertEqual(current("pkgver=3.2.4\n_build=245\n"), ("3.2.4", 245))
        with self.assertRaises(ValueError):
            current("pkgver=3.2.4\n_build=245\n_build=246\n")

    def test_prepares_version_and_build_updates(self):
        for version, build, expected_rel in (("3.2.5", 250, 1), ("3.2.4", 246, 4)):
            with self.subTest(version=version, build=build), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "PKGBUILD").write_text(
                    "pkgver=3.2.4\npkgrel=3\n_build=245\nsha256sums=('" + "0" * 64 + "')\n"
                )
                url = (f"https://downloads.pocketbard.app/desktop/releases/v{version}-b{build}/"
                       f"pocketbard-{version}-{build}-linux-amd64.tar.gz")
                def fetch(address, limit):
                    return f'"{url}"'.encode() if address == update.PAGE else b"archive"
                with patch.object(update, "ROOT", root), \
                     patch.object(update, "fetch", side_effect=fetch), \
                     patch.object(update, "inspect_archive", return_value={"external_needed": []}), \
                     patch.object(update.subprocess, "run", return_value=SimpleNamespace(stdout="metadata\n")), \
                     patch.object(sys, "argv", ["update.py", "--apply"]):
                    update.main()
                recipe = (root / "PKGBUILD").read_text()
                self.assertEqual(current(recipe), (version, build))
                self.assertIn(f"pkgrel={expected_rel}\n", recipe)
                self.assertEqual((root / ".SRCINFO").read_text(), "metadata\n")
                self.assertTrue((root / "native-deps.json").exists())

    def test_metadata_failure_leaves_original_files_intact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = {
                "PKGBUILD": "pkgver=3.2.4\npkgrel=1\n_build=245\nsha256sums=('" + "0" * 64 + "')\n",
                ".SRCINFO": "old metadata\n",
                "native-deps.json": "old inventory\n",
            }
            for name, content in original.items():
                (root / name).write_text(content)
            url = self.url.replace("3.2.4", "3.2.5").replace("245", "250")
            def fetch(address, limit):
                return f'"{url}"'.encode() if address == update.PAGE else b"archive"
            with patch.object(update, "ROOT", root), \
                 patch.object(update, "fetch", side_effect=fetch), \
                 patch.object(update, "inspect_archive", return_value={"external_needed": []}), \
                 patch.object(update.subprocess, "run", side_effect=CalledProcessError(1, "makepkg")), \
                 patch.object(sys, "argv", ["update.py", "--apply"]):
                with self.assertRaises(CalledProcessError):
                    update.main()
            for name, content in original.items():
                self.assertEqual((root / name).read_text(), content)


if __name__ == "__main__":
    unittest.main()
