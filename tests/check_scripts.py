"""Exercise the local check entry points without a compiler or downloads."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class Scripts(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "tools").mkdir()
        (self.root / "tests").mkdir()
        for name in ("compare.sh", "check-all.sh"):
            shutil.copy(Path(__file__).resolve().parents[1] / "tools" / name, self.root / "tools")
        self.env = dict(os.environ, PATH=f"{self.root}:/usr/bin:/bin", RATTLE_WORKSPACE="")

    def invoke(self, *args):
        return subprocess.run(["bash", *args], cwd=self.root, env=self.env, capture_output=True, timeout=10)

    def test_shared_builds_use_this_checkout(self):
        shared = self.root / "other checkout"
        shared.mkdir()
        bazel = self.root / "bazel"
        bazel.write_text(
            '#!/usr/bin/env python3\n'
            'import json, sys\n'
            'if sys.argv[1] == "info": sys.exit(1)\n'
            'with open("calls", "a") as out: print(json.dumps(sys.argv[1:]), file=out)\n'
        )
        bazel.chmod(0o755)
        self.env.update(BAZEL=str(bazel), RATTLE_WORKSPACE=str(shared))
        self.invoke("tools/check-all.sh", "proved", "differential")
        calls = [json.loads(line) for line in (shared / "calls").read_text().splitlines()]
        for args in calls:
            if args[0] in ("build", "test"):
                self.assertIn(f"--override_module=cocircle={self.root}", args)
        for action, target in (("build", ":cocircle"), ("test", ":cocircle_test"),
                               ("build", "tests/differential:answers")):
            self.assertTrue(any(args[0] == action and f"@cocircle//{target}" in args
                                for args in calls), (action, target))

    def test_failed_output_lookup(self):
        driver = self.root / "tests/differential/run.py"
        driver.parent.mkdir()
        driver.write_text('from pathlib import Path\nPath("ran").touch()\n')
        bazel = self.root / "bazel"
        bazel.write_text('#!/bin/sh\nif [ "$1" = info ]; then pwd; exit 2; fi\n')
        bazel.chmod(0o755)
        self.env.update(BAZEL=str(bazel))
        self.assertEqual(self.invoke("tools/check-all.sh", "differential").returncode, 1)
        self.assertFalse((self.root / "ran").exists())

    def test_answer_failure_keeps_message(self):
        driver = Path(__file__).resolve().parents[1] / "tests/differential/run.py"
        answers = self.root / "answers"
        answers.write_text('#!/bin/sh\necho "failed to read points" >&2\nexit 7\n')
        answers.chmod(0o755)
        run = subprocess.run([sys.executable, driver, answers, "0"], capture_output=True, timeout=15)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn(b"failed to read points", run.stderr)

    def test_proof_switch_on_two_lines(self):
        rule = self.root / "BUILD.bazel"
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        rule.write_text("lib(proved =\n    True)\n")
        subprocess.run(["git", "add", "BUILD.bazel"], cwd=self.root, check=True)
        self.assertEqual(self.invoke("tools/check-all.sh", "rules").returncode, 0)
        rule.write_text("lib(proved =\n    False)\n")
        self.assertEqual(self.invoke("tools/check-all.sh", "rules").returncode, 1)

    def test_cdpath(self):
        shadow = self.root / "other"
        (shadow / "tools").mkdir(parents=True)
        (shadow / ".scratch/speed").mkdir(parents=True)
        self.env.update(CDPATH=str(shadow))
        for command, args, directory in [
            ("git", ["tools/check-all.sh", "rules"], self.root),
            ("curl", ["tools/compare.sh"], self.root / ".scratch/speed"),
        ]:
            with self.subTest(command=command):
                log = self.root / f"{command}.log"
                self.env.update(LOG=str(log))
                stub = self.root / command
                stub.write_text('#!/bin/sh\npwd > "$LOG"\nexit 9\n')
                stub.chmod(0o755)
                self.assertNotEqual(self.invoke(*args).returncode, 0)
                self.assertEqual(Path(log.read_text().strip()), directory)

    def test_docs_runs_python_tests(self):
        (self.root / "tools/check-readme.py").touch()
        (self.root / "tests/setup.py").write_text(
            'import unittest\nclass Probe(unittest.TestCase):\n'
            '    def test_probe(self):\n        self.fail("setup regression")\n')
        run = self.invoke("tools/check-all.sh", "docs")
        self.assertEqual(run.returncode, 1)
        self.assertIn(b"setup regression", run.stdout)


if __name__ == "__main__":
    unittest.main()
