# SPDX-License-Identifier: 0BSD
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_loader import interpreter


class InterpreterTests(unittest.TestCase):
    def test_missing_interpreter_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "main.c"
            source.write_text("int main(void) { return 0; }\n")
            executable = root / "program"
            subprocess.run(["cc", "-Wl,--dynamic-linker=/missing-pocketbard-loader",
                            "-o", str(executable), str(source)], check=True)
            with self.assertRaisesRegex(SystemExit, "Invalid ELF interpreter"):
                interpreter(executable)


if __name__ == "__main__":
    unittest.main()
