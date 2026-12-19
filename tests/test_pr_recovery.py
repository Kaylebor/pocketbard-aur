# SPDX-License-Identifier: 0BSD
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/open-update-pr.sh"


class PullRequestRecoveryTests(unittest.TestCase):
    def test_recovers_after_push_when_pr_creation_failed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo = root / "repo"
            remote = root / "remote.git"
            repo.mkdir()
            subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
            subprocess.run(["git", "init", "-b", "main", str(repo)], check=True, capture_output=True)
            env = os.environ.copy()
            # Keep the test independent of the host's signing setup and remotes.
            env.update({
                "GIT_CONFIG_COUNT": "2",
                "GIT_CONFIG_KEY_0": "commit.gpgsign", "GIT_CONFIG_VALUE_0": "false",
                "GIT_CONFIG_KEY_1": "remote.origin.url", "GIT_CONFIG_VALUE_1": str(remote),
                "GH_TOKEN": "test", "BASE_BRANCH": "main",
                "GH_ATTEMPT": str(root / "attempt"),
                "PATH": f"{root}:{env['PATH']}",
            })
            gh = root / "gh"
            gh.write_text("""#!/bin/bash
if [[ $1 == pr && $2 == list ]]; then
  echo 0
elif [[ $1 == pr && $2 == create ]]; then
  if [[ ! -e $GH_ATTEMPT ]]; then
    touch "$GH_ATTEMPT"
    exit 1
  fi
else
  exit 2
fi
""")
            gh.chmod(0o755)
            def git(*args):
                return subprocess.run(["git", *args], cwd=repo, env=env, check=True,
                                      capture_output=True, text=True)
            def run():
                return subprocess.run(["bash", str(SCRIPT)], cwd=repo, env=env,
                                      capture_output=True, text=True)
            files = {"PKGBUILD": "pkgver=1.0\n_build=1\n",
                     ".SRCINFO": "old\n", "native-deps.json": "{}\n"}
            for name, value in files.items():
                (repo / name).write_text(value)
            git("add", ".")
            git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-m", "Initial")
            for name in files:
                (repo / name).write_text(files[name] + "# update\n")
            first = run()
            self.assertNotEqual(first.returncode, 0)
            self.assertTrue((root / "attempt").exists())
            git("switch", "main")
            for name in files:
                (repo / name).write_text(files[name] + "# update\n")
            second = run()
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertIn("Recovering PR creation", second.stdout)
            (repo / "PKGBUILD").write_text("pkgver=1.0\n_build=1\n# different\n")
            self.assertNotEqual(run().returncode, 0)


if __name__ == "__main__":
    unittest.main()
