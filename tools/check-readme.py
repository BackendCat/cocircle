"""Keep the first program and its output identical to the files we build and run."""

from pathlib import Path

readme = Path("README.md").read_text()
for path in ("examples/circle/src/main.rt", "examples/circle/expected.txt"):
    if f"\n{Path(path).read_text()}```\n" not in readme:
        raise SystemExit(f"README.md differs from {path}")
print("README example and output match")
