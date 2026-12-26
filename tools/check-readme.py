"""Keep the first program and its output identical to the files we build and run."""

from pathlib import Path
import re

readme = Path("README.md").read_text()
blocks = re.finditer(r"^```([^\n]*)\n(.*?)^```$", readme, re.MULTILINE | re.DOTALL)
for language, path in (("rust", "examples/circle/src/main.rt"), ("text", "examples/circle/expected.txt")):
    block = next(blocks, None)
    if not block or block.groups() != (language, Path(path).read_text()):
        raise SystemExit(f"README.md differs from {path}")
print("README example and output match")
