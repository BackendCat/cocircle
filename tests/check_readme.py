"""A later copy of the right example must not hide a wrong first example."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class Readme(unittest.TestCase):
    def test_first_example(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            shutil.copytree(root / "examples/circle", folder / "examples/circle")
            readme = (root / "README.md").read_text()
            for language in ("rust", "text"):
                with self.subTest(language=language):
                    (folder / "README.md").write_text(f"```{language}\nwrong\n```\n" + readme)
                    result = subprocess.run([sys.executable, root / "tools/check-readme.py"],
                                            cwd=folder, capture_output=True, timeout=10)
                    self.assertEqual(result.returncode, 1)


if __name__ == "__main__":
    unittest.main()
