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
            for language, path in (("rust", "src/main.rt"), ("text", "expected.txt")):
                with self.subTest(language=language):
                    block = f"```{language}\n"
                    wrong = block + "wrong\n```\n"
                    (folder / "README.md").write_text(readme.replace(block, wrong + block, 1))
                    result = subprocess.run([sys.executable, root / "tools/check-readme.py"],
                                            cwd=folder, capture_output=True, timeout=10)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn(b"README.md", result.stderr)
                    self.assertIn(f"examples/circle/{path}".encode(), result.stderr)


if __name__ == "__main__":
    unittest.main()
