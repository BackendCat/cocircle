# Using cocircle

## Start a caller

After [setup](../README.md#install), run this from the cocircle checkout.
It creates a sibling directory with its own Bazel module. The two
`local_path_override` entries belong in the caller, even if a dependency
has its own override.

```sh
mkdir ../probe
cp .bazelrc .bazelversion ../probe/
cp -r examples/circle/{src,proofs} ../probe/
cd ../probe
cat > MODULE.bazel <<'MODULE'
bazel_dep(name = "rattle")
local_path_override(module_name = "rattle", path = "../cocircle/.cache/upstream/rattle")
bazel_dep(name = "cocircle")
local_path_override(module_name = "cocircle", path = "../cocircle")
MODULE
cat > BUILD.bazel <<'BUILD'
load("@rattle//bazel:rules.bzl", "rattle_binary")

rattle_binary(
    name = "probe",
    deps = ["@cocircle//:cocircle", "@rattle//library/std"],
)
BUILD
bazel run //:probe
```

This assumes the checkout is named `cocircle`. The program prints
`inside`, `on`, then `no unique circle`. When adding the library to an
existing binary, keep the same Rattle revision and add
`@cocircle//:cocircle` to its dependencies.

## Points and calls

`use cocircle::{Point, Sign, orientation, in_circle, on_segment, segments_meet, in_triangle};`

All arguments are `Point { x: i64, y: i64 }`, passed by value. Both types
implement `Copy` and equality. There are no preconditions or error values.

| Call | Contract in [the specification](../specs/Lib.antt) |
|---|---|
| `orientation(a,b,c) -> Sign` | Sign of twice the oriented area of ABC. A left turn is `Sign::Positive` with y up. |
| `in_circle(a,b,c,p) -> Sign` | Sign of the determinant with rows `(x,y,x*x+y*y,1)` for A, B, C, P, in that order. |
| `on_segment(p,a,b) -> bool` | `OnSegment` means P is A plus a rational fraction of B minus A, from 0 through 1. |
| `segments_meet(a,b,c,d) -> bool` | `SegmentsMeet` requires a common point of the two closed segments. Its coordinates may be fractions. |
| `in_triangle(p,a,b,c) -> bool` | `InTriangle` means P is a weighted mean of the corners with nonnegative integer weights of positive sum. |

A point segment contains only its endpoint. A flat triangle covers the
segment between its extremes. Three zero edge turns alone would also admit
points beyond the ends. Use `in_triangle` for either winding.

## Check one mesh edge

Suppose ABC and ACD share the diagonal AC of a strictly convex
quadrilateral ABCD. First check that the faces are adjacent and the edge
is free to flip. For a local Delaunay decision, compare
`in_circle(a,b,c,d)` with `orientation(a,b,c)` as in
[the example](../examples/circle/src/main.rt).

- A zero turn means a collapsed face. Handle that before testing a circle.
- Equal nonzero signs put D inside. For A=(0,0), B=(4,0), C=(4,4),
  D=(0,3), both signs are Positive. Replace AC with BD.
- D=(0,4) gives a tie. Keep AC if either diagonal will do.
- D=(0,5) is outside. Keep AC.

Reversing the first three corners reverses both nonzero signs.
Repeated points give a zero determinant. Treat duplicate vertices
separately. No predicate checks mesh connectivity or constraints.

For decimals, parse in a common unit that preserves each value exactly
and check the scaled integers fit. For instance 1.25 and 1.26 become
125 and 126 in hundredths. One scale per axis can turn circles into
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
