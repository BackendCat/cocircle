"""A shell search path must not redirect setup into another checkout."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class Setup(unittest.TestCase):
    def test_download_directory(self):
        script = Path(__file__).resolve().parents[1] / "tools/setup.sh"
        for shadow in ["tools", ".cache"]:
            with self.subTest(shadow=shadow), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                (root / "tools").mkdir()
                shutil.copy(script, root / "tools")
                other = root / "other"
                (other / shadow).mkdir(parents=True)
                curl = root / "curl"
                curl.write_text('#!/bin/sh\npwd > "$LOG"\nexit 9\n')
                curl.chmod(0o755)
                log = root / "download"
                env = dict(os.environ, CDPATH=str(other), LOG=str(log), PATH=f"{root}:/usr/bin:/bin")
                run = subprocess.run(["bash", "tools/setup.sh"], cwd=root, env=env, timeout=5)
                self.assertEqual(run.returncode, 9)
                self.assertEqual(Path(log.read_text().strip()), root / ".cache")


if __name__ == "__main__":
    unittest.main()
