"""Check the installer without downloading the compiler."""

import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


class Setup(unittest.TestCase):
    def test_publish_only_after_unpack(self):
        script = Path(__file__).resolve().parents[1] / "tools/setup.sh"
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "tools").mkdir()
            setup = root / "tools/setup.sh"
            digest = hashlib.sha256(b"").hexdigest()
            setup.write_text(re.sub(r"sha256=[0-9a-f]+", f"sha256={digest}", script.read_text()))
            for name, body in [
                ("curl", ': > "${!#}"'),
                ("tar", 'echo new > "${!#}/file"\n'
                        'if [[ $MODE == fail ]]; then exit 42; fi\n'
                        'if [[ $MODE == race ]]; then mkdir upstream && echo old > upstream/file; fi'),
            ]:
                (root / name).write_text("#!/bin/bash\n" + body + "\n")
                (root / name).chmod(0o755)

            def run(mode):
                env = dict(os.environ, MODE=mode, PATH=f"{root}:/usr/bin:/bin")
                return subprocess.run(["bash", setup], cwd=root, env=env, capture_output=True, timeout=5)

            cache = root / ".cache"
            upstream = cache / "upstream"
            self.assertEqual(run("fail").returncode, 42)
            self.assertEqual(list(cache.iterdir()), [])
            self.assertEqual(run("race").returncode, 1)
            self.assertEqual((upstream / "file").read_text(), "old\n")
            upstream.rename(cache / "previous")
            self.assertEqual(run("success").returncode, 0)
            self.assertEqual((upstream / "file").read_text(), "new\n")
            self.assertEqual(run("again").returncode, 1)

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
