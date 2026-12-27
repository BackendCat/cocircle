"""A compiler stand-in records which versions the refusal runner actually builds."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class Refused(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        repo = Path(__file__).resolve().parents[1]
        tests = self.root / "tests/refused"
        tests.mkdir(parents=True)
        self.runner = tests / "run.sh"
        for name in ("run.sh", "side_flat.patch"):
            shutil.copy(repo / "tests/refused" / name, tests)
        self.manifest = tests / "expected.txt"
        self.manifest.write_text("side_flat | expected diagnostic\n")
        (self.root / "src").mkdir()
        shutil.copy(repo / "src/lib.rt", self.root / "src")
        stub = self.root / "build"
        stub.write_text("""#!/bin/bash
if cmp -s src/lib.rt "$ROOT/src/lib.rt"; then
    echo baseline >> "$ROOT/calls"
    if [[ $MODE == move ]]; then mv "$ROOT/tests/refused/expected.txt" "$ROOT/saved"; fi
    exit 0
fi
echo patched >> "$ROOT/calls"
if [[ $MODE == repeat ]]; then
    MODE=normal "$ROOT/tests/refused/run.sh" side_flat > "$ROOT/second" 2>&1
    echo $? > "$ROOT/status"
fi
echo "expected diagnostic"
exit 1
""")
        stub.chmod(0o755)
        self.env = dict(PATH=os.environ["PATH"], HOME=folder.name, TMPDIR=folder.name, ROOT=folder.name,
                        MODE="", BAZEL=str(stub), GIT_CONFIG_NOSYSTEM="1")
        for args in (["init", "-q"], ["add", "src"]):
            subprocess.run(["git", *args], cwd=self.root, env=self.env, check=True, timeout=10)

    def invoke(self, *args, **overrides):
        return subprocess.run([self.runner, *args], cwd=self.root, env=dict(self.env, **overrides),
                              capture_output=True, timeout=15)

    def test_snapshot(self):
        run = self.invoke("side_flat", MODE="move")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual((self.root / "calls").read_text(), "baseline\npatched\n")

    def test_incomplete_row(self):
        for row in ("side_flat", "side_flat | ", "side_flat |   ", "side_flat | .*", "side_flat | ^", "side_flat | ["):
            with self.subTest(row=row):
                self.manifest.write_text(row + "\n")
                self.assertNotEqual(self.invoke().returncode, 0)
                self.assertFalse((self.root / "calls").exists())
        self.manifest.write_text("side_flat | expected diagnostic\n")
        self.assertNotEqual(self.invoke("side_flat\nunknown").returncode, 0)

    def test_allocation_diagnostic(self):
        source = Path(__file__).parent / "refused/expected.txt"
        place, = [row.split(" | ", 1)[1] for row in source.read_text().splitlines()
                  if row.startswith("a_new_function_allocates | ")]
        for status, line in [(1, "error: wrong goal in unrelated effects check"),
                             (1, "    goal push-effects, line 12 : DoesNoOther (other-allows this-call)"),
                             (0, "    goal push-effects, line 166 : DoesNoOther (...) (digits-collected-allows this-call args.n)")]:
            with self.subTest(line=line):
                result = subprocess.run(["grep", "-qE", "--", place], text=True, input=line, timeout=5)
                self.assertEqual(result.returncode, status)

    def test_old_log(self):
        log = self.root / ".scratch/refused-side_flat.log"
        log.parent.mkdir()
        log.write_text("expected diagnostic\n")
        run = self.invoke(SHELLOPTS="noclobber")
        self.assertNotEqual(run.returncode, 0)
        self.assertIn(b"refused-side_flat.log", run.stderr)
        self.assertEqual((self.root / "calls").read_text(), "baseline\n")
        self.assertEqual((self.root / "src/lib.rt").read_bytes(),
                         (self.root / ".scratch/refused/src/lib.rt").read_bytes())

    def test_concurrent(self):
        run = self.invoke(MODE="repeat")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertNotEqual((self.root / "status").read_text(), "0\n")
        self.assertIn("already running", (self.root / "second").read_text())


if __name__ == "__main__":
    unittest.main()
