#!/bin/bash
# Runs every check of the repository, in order. The exit status is 0 if all of them passed.
# Usage: tools/check-all.sh [STEP..]     steps: rules proved differential refused (default: all)
#
# Environment, all optional:
#   BAZEL             the command that runs Bazel (default: bazel)
#   RATTLE_WORKSPACE  another Bazel workspace that depends on this repository as `cocircle`; builds then run there, to
#                     share its proofs of the library. Without it they run here.
# Each step's output is kept in .scratch/check-all/STEP.log.
set -uo pipefail

cd "$(dirname "$0")/.."
repo=$PWD
logs=$repo/.scratch/check-all
mkdir -p "$logs"
export BAZEL=${BAZEL:-bazel}

if [ "${RATTLE_WORKSPACE:-}" ]; then
  home=$RATTLE_WORKSPACE; label=@cocircle; out=external/cocircle+
else
  home=$repo; label=; out=.
fi

# `tests/differential` is unproved by design: it only reads and prints.
step_rules() {
  ! grep -rnE 'unproved|axioms|proved *= *False' --include=BUILD.bazel --exclude-dir=.cache --exclude-dir=.scratch \
    --exclude-dir=differential .
}

step_proved() {
  cd "$home" || return 1
  $BAZEL build $label//:cocircle $label//tests/app $label//examples/... || return 1
  local bin
  bin=$($BAZEL info bazel-bin)/$out
  "$bin/tests/app/app" || { echo "the test program exited with $?"; return 1; }
  "$bin/examples/hello/hello" | cmp - "$repo/examples/hello/expected.txt"
}

step_differential() {
  cd "$home" || return 1
  $BAZEL build $label//tests/differential:answers || return 1
  python3 "$repo/tests/differential/run.py" "$($BAZEL info bazel-bin)/$out/tests/differential/answers"
}

step_refused() { tests/refused/run.sh; }

failed=0
[ $# -gt 0 ] || set -- rules proved differential refused
for name in "$@"; do
  if ( "step_$name" ) >"$logs/$name.log" 2>&1; then
    echo "ok      $name"
  else
    echo "FAILED  $name, last lines of $logs/$name.log:"
    tail -n 8 "$logs/$name.log" | sed 's/^/    /'
    failed=1
  fi
done
exit $failed
