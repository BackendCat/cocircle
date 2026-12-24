#!/bin/bash
# Each patch beside this file breaks the code in one way. The proved build must refuse it, and at the place that
# `expected.txt` names: a build that fails elsewhere shows that the promise is not what stopped it.
#
# Usage: tests/refused/run.sh [NAME..]
#
# RATTLE_WORKSPACE names another Bazel workspace that depends on this one as `cocircle`, to share its proofs of the
# library. Without it the patched copy, `.scratch/refused`, is a workspace of its own and proves the library again, which
# takes about 7 GB more. BAZEL is the command to call.
set -uo pipefail

repo=$(realpath "$(dirname "$0")/../..")
copy=$repo/.scratch/refused

fresh_copy() { # fresh_copy PATCH -- the tracked files with the patch applied
  rm -rf "${copy:?}"
  mkdir -p "$copy/.cache"
  (cd "$repo" && git ls-files -z | grep -zv '^tests/refused/' | xargs -0 cp --parents -t "$copy")
  [ -e "$repo/.cache/upstream" ] && ln -s "$(realpath "$repo/.cache/upstream")" "$copy/.cache/upstream"
  patch --quiet --fuzz=0 -p1 -d "$copy" <"$repo/tests/refused/$1.patch"
}

proved_build() {
  if [ "${RATTLE_WORKSPACE:-}" ]; then
    cd "$RATTLE_WORKSPACE" && ${BAZEL:-bazel} build --override_module=cocircle="$copy" @cocircle//:cocircle
  else
    cd "$copy" && ${BAZEL:-bazel} build //:cocircle
  fi
}

check() { # check NAME PLACE
  local log=$repo/.scratch/refused-$1.log
  fresh_copy "$1" || { echo "FAIL $1: the patch does not apply"; return 1; }
  if (proved_build) >"$log" 2>&1; then
    echo "FAIL $1: the build passed"
    return 1
  fi
  grep -qE "$2" "$log" || { echo "FAIL $1: refused, but not at $2"; return 1; }
  echo "ok   $1: refused at $2"
}

failed=0
while IFS="|" read -r name place; do
  name=$(echo $name)
  [ $# -gt 0 ] && ! printf '%s\n' "$@" | grep -qx "$name" && continue
  check "$name" "$(echo $place)" || failed=1
done < <(grep -vE '^(#|$)' "$repo/tests/refused/expected.txt")
exit $failed
