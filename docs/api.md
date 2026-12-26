# Using cocircle

## Start a project

Run this beside the `cocircle` folder of [the setup](../README.md#install).
In Bash this creates a project of six files and runs it. It stops if
`probe` already exists.

```sh
(
set -e
mkdir probe
cp cocircle/.bazelrc cocircle/.bazelversion probe/
cp -r cocircle/examples/circle/{src,proofs} probe/
cd probe
cat > MODULE.bazel <<'MODULE'
bazel_dep(name = "cocircle")
git_override(
    module_name = "cocircle",
    remote = "https://github.com/BackendCat/cocircle.git",
    tag = "v0.2.0",
)

bazel_dep(name = "rattle")
local_path_override(
    module_name = "rattle",
    path = "../cocircle/.cache/upstream/rattle",
)
MODULE
cat > BUILD.bazel <<'BUILD'
load("@rattle//bazel:rules.bzl", "rattle_binary")

rattle_binary(
    name = "probe",
    deps = [
        "@cocircle//:cocircle",
        "@rattle//library/std",
    ],
)
BUILD
bazel run //:probe
)
```

Keep `proofs/Lib.antt`. It has the default tactic try what your own code
has to prove, for instance that `x + 1` does not overflow. Without that
file the build refuses the first such line.

The program prints `inside`, `on`, then `no unique circle`. Bazel keeps
results for each project, so the first build here proves the standard
library once more. The line `build --disk_cache=~/.cache/bazel-disk` in
`~/.bazelrc`, set before the first build of all, lets projects share it. This block
then took one minute instead of twelve.

Bazel reads overrides only from the project that you build, so yours
has to name both, and Rattle has to be the revision above. To build
against a checkout of cocircle, use `local_path_override` for it too.

## Points and calls

`use cocircle::{Point, Sign, CircleSide, circle_side, orientation, in_circle, on_segment, segments_meet, in_triangle, parse_fixed};`

The six geometry predicates take `Point { x: i64, y: i64 }` by value.
For the separate text reader, see [decimal coordinates](#bring-decimals-onto-the-grid). All three public types
implement `Copy` and equality. `Point` and `Sign` also implement `Ord` and `Hash`.
Points sort by x, then y. Signs sort from negative to positive.
None implements `Debug`. The six geometry tests have no preconditions or error values.
The separate decimal reader returns `None` on bad input.

The query point comes first in `on_segment` and `in_triangle` and last in
`in_circle` and `circle_side`. All arguments have one type, so the compiler accepts a mix-up.

| Call | Contract in [the specification](../specs/Lib.antt) |
|---|---|
| `orientation(a,b,c) -> Sign` | Sign of twice the oriented area of ABC. A left turn is `Sign::Positive` with y up. |
| `circle_side(a,b,c,p) -> CircleSide` | A zero turn gives `NoCircle`. Otherwise a zero determinant gives `On`, equal signs give `Inside`, different signs give `Outside`. |
| `in_circle(a,b,c,p) -> Sign` | Sign of the determinant with rows `(x,y,x*x+y*y,1)` for A, B, C, P, in that order. The specification has it expanded around P. |
| `on_segment(p,a,b) -> bool` | `OnSegment` means P is A plus a rational fraction of B minus A, from 0 through 1. |
| `segments_meet(a,b,c,d) -> bool` | `SegmentsMeet` requires a common point of the two closed segments. Its coordinates may be fractions. |
| `in_triangle(p,a,b,c) -> bool` | `InTriangle` means P is a weighted mean of the corners with nonnegative integer weights of positive sum. |

A point segment contains only its endpoint. A flat triangle covers the
segment between its extremes. Three zero edge turns alone would also admit
points beyond the ends. Use `in_triangle` for either winding.

## Check one mesh edge

Suppose ABC and ACD share the diagonal AC of a strictly convex
quadrilateral ABCD. First check that the faces are adjacent and the edge
is free to flip. For a local Delaunay decision, use
`circle_side(a,b,c,d)` as in
[the example](../examples/circle/src/main.rt).

- A zero turn means a collapsed face. Handle that before testing a circle.
- Equal nonzero signs put D inside. For A=(0,0), B=(4,0), C=(4,4),
  D=(0,3), both signs are Positive. Replace AC with BD.
- D=(0,4) gives a tie. Keep AC if either diagonal will do.
- D=(0,5) is outside. Keep AC.

Reversing the first three corners reverses both nonzero signs.
Repeated points give a zero determinant. Treat duplicate vertices
separately. No predicate checks mesh connectivity or constraints.

## Bring decimals onto the grid

Use `cocircle::parse_fixed(text: &[u8], places: usize) -> Option<i64>`.
Choose one value of `places` for all points and both axes. Use ASCII
digits with an optional leading minus. Write at least one digit before
the point. For zero places omit the point. Otherwise include the point
and exactly that many digits after it. Leading zeros and negative zero
are allowed. Spaces, a plus sign and exponents are refused.

`parse_fixed(b"-1.25", 2)` gives `Some(-125)`. With 1 or 3 places it
gives `None`. So does a value outside the signed 64-bit grid. No
rounding takes place. For instance 1.25 and 1.26 become
125 and 126 in hundredths. The grid is large: in nanometres it reaches
9.2 million kilometres each way. One scale per axis can turn circles into
ellipses. Avoid passing through floating point when reading large integers.

## Prove a caller

[The test program](../tests/app/src/main.rt) proves for every P, A and B
that the following answers agree.

```text
on_segment(p,a,b) == segments_meet(p,p,a,b) == in_triangle(p,a,b,a)
```

Its [proof](../tests/app/proofs/Lib.antt) imports `point-meets` and
`triangle-repeat` from `Rattle.cocircle.specs.Lemmas.Boundary`.
`same-answer` in `Symmetry` converts the logical equivalences to Boolean
equality. In your own crate, use `Rattle.cocircle.specs` for library
definitions. Bare `specs` refers to your crate. The
[guarantees](guarantees.md) name the other lemmas.
