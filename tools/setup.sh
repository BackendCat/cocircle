#!/bin/bash
# Unpack the same unofficial compiler as CI. Leave an existing checkout alone.
set -euo pipefail
unset CDPATH
cd "$(dirname "$0")/.."

release=rattle-3237c1496
archive=$release-linux-x86_64.tar.zst
sha256=b731d6d0c3fdf9127c165cf757b36b632e22212b0be28afb4628922cb0bb698f

if [[ -e .cache/upstream || -L .cache/upstream ]]; then
  echo "Already present: .cache/upstream. Check its revision against MODULE.bazel." >&2
  exit 1
fi

mkdir -p .cache
cd .cache
curl -fLsS --retry 2 "https://github.com/BackendCat/rattle-prebuilt/releases/download/$release/$archive" -o "$archive"
echo "$sha256  $archive" | sha256sum -c
mkdir upstream
tar --zstd -xf "$archive" -C upstream
