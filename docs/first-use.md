# Check whether a stopped vehicle is on a crossing

The example treats a stationary vehicle as a point and the crossing as a
line segment. It checks whether the point lies on the segment, including
either end. It cannot tell whether the vehicle has stopped or how wide it is.

With cocircle `v0.2.0`, `point-meets` relates a segment of zero length to
a point. The proof uses `same-answer` to show that `segments_meet(p,p,a,b)`
and `on_segment(p,a,b)` always agree. If you rename the binary target
`check`, change `check` in `Rattle.check.crate.needs` to the new name too.

Start in an empty directory on x86-64 Linux with AVX2. Use Bash, Git, GCC, Python 3, curl,
GNU tar, zstd, sha256sum and Bazelisk installed as `bazel`. The compiler
archive is the unofficial Rattle build used in CI. The root module supplies
all overrides, including those needed by dependencies.

```bash
set -euo pipefail
mkdir -p .cache/upstream src proofs
curl -fsSL https://github.com/BackendCat/rattle-prebuilt/releases/download/rattle-3237c1496/rattle-3237c1496-linux-x86_64.tar.zst -o .cache/compiler.tar.zst
echo 'b731d6d0c3fdf9127c165cf757b36b632e22212b0be28afb4628922cb0bb698f  .cache/compiler.tar.zst' | sha256sum -c -
tar --zstd -xf .cache/compiler.tar.zst -C .cache/upstream
echo .cache > .bazelignore
cat > .bazelversion <<'END'
9.3.1
END
cat > .bazelrc <<'END'
build --incompatible_strict_action_env
build --sandbox_default_allow_network=false
build --keep_going
# This takes your options for Rattle's folder.
try-import %workspace%/.cache/upstream/rattle/user.bazelrc
END
cat > MODULE.bazel <<'END'
module(name = "usecocircle")
bazel_dep(name = "cocircle")
git_override(
    module_name = "cocircle",
    remote = "https://github.com/BackendCat/cocircle.git",
    tag = "v0.2.0",
)

bazel_dep(name = "rattle")
local_path_override(
    module_name = "rattle",
    path = ".cache/upstream/rattle",
)
END
cat > BUILD.bazel <<'END'
load("@rattle//bazel:rules.bzl", "rattle_binary")

rattle_binary(
    name = "check",
    deps = ["@cocircle//:cocircle", "@rattle//library/std"],
)
END
cat > src/main.rt <<'END'
#![targets("x86_64-linux")]

use cocircle::{Point, on_segment, segments_meet};

// A paused vehicle takes up a single point on the crossing.
fn stop(p: Point, a: Point, b: Point) -> (bool, bool)
    ensures { result.0 ≡ result.1 }
{
    (segments_meet(p, p, a, b), on_segment(p, a, b))
}

#[unconfined]
fn main() -> u8 {
    let p = Point { x: 3, y: 5 };
    let a = Point { x: 2, y: 4 };
    let b = Point { x: 4, y: 6 };
    if !stop(p, a, b).0 || stop(a, p, b).0 { return 1; }
    println!("occupied crossing");
    0
}
END
cat > proofs/Lib.antt <<'END'
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

from Rattle.check.crate.needs use stop-returns-goal
from Rattle.cocircle.specs.Lemmas.Boundary use point-meets
from Rattle.cocircle.specs.Lemmas.Symmetry use same-answer

pub stop-returns {𝓁} : stop-returns-goal {𝓁}
stop-returns known =
    same-answer _ _ known.segments_meet.ensures.value known.on_segment.ensures.value
      (point-meets known.args.p known.args.a known.args.b)
END
bazel build //:check
"$PWD/bazel-bin/check"
```

Expect `occupied crossing` and exit status 0. A nonzero exit means a check or
setup step failed.
