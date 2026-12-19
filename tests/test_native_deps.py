# SPDX-License-Identifier: 0BSD
import shutil
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from native_deps import inspect_archive


class InventoryTests(unittest.TestCase):
    def test_unrelated_files_and_symlinks_do_not_hide_system_libraries(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "test.tar.gz"
            executable = shutil.which("true")
            self.assertIsNotNone(executable)
            with tarfile.open(archive, "w:gz") as tar:
                tar.add(executable, arcname="pocketbard-1.0/bin/pocketbard")
                tar.add(executable, arcname="pocketbard-1.0/share/libc.so.6")
                link = tarfile.TarInfo("pocketbard-1.0/lib/runtime/lib/libc.so.6")
                link.type = tarfile.SYMTYPE
                link.linkname = "missing"
                tar.addfile(link)
            inventory = inspect_archive(archive)
            self.assertIn("libc.so.6", inventory["external_needed"])
            self.assertNotIn("libc.so.6", inventory["bundled_needed"])


if __name__ == "__main__":
    unittest.main()
