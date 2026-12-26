# Verification

## What the build checks

[The five contracts](../src/lib.rt) and [the region tests](../src/regions.rt)
link the executable code to [integer and rational definitions](../specs/Lib.antt).
The library is total and [allows no effects](../specs/Allows.antt).
No target switches off proofs. No extra axioms are listed.
[Guarantees](guarantees.md) maps each claim to a contract or theorem.

- [Map](../src/map.rt) adds a bias of `2^31` modulo `2^64` to each
  coordinate. If their bitwise OR is below `2^32`, all inputs fit in
  signed `i32`. Turns compare two exact products. For circles, replace
  the column of squared lengths by `(x*(x+1) + y*(y+1)) / 2`. Adding
  the x and y columns leaves the determinant unchanged. Each product
  is even, so the division is exact and preserves the sign. Each
  height is below `2^62` and each two-point minor fits in `i64`.
  Compare two sums of three terms of magnitude at most `2^125`
  without subtracting them. [Map proofs](../proofs/Map.antt) relate
  the expansion to the original determinant. All three region tests
  use the same turn.
- [Digits](../src/digits.rt) splits products into signed digits in base
  `2^43`. Five places hold the sum of three products of three-digit
  numbers. `settle` may decide a sign early only if the remaining
  places cannot change it. [Bounds](../lemmas/Bounds.antt) covers both
  coordinate limits in one call.
- [Plane](../lemmas/Plane.antt) relates the circle determinant to squared
  distances from a rational centre when the turn is nonzero.
  [Collinear](../lemmas/Collinear.antt) covers distinct flat corners.
- [Agreement](../lemmas/Agreement.antt) relates the turn tests to the
  rational witnesses for membership and crossing. [Boundary](../lemmas/Boundary.antt)
  covers repeated points and shared ends.

Read the definitions as well as the proofs. A wrong definition can
have a proof. The [Rattle trust model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md)
explains which parts of the toolchain the verdict depends on. Build
the final caller with proofs to check the linked program.

## Tools

Use [the README commands](../README.md#install) on x86-64-v3 Linux with
Bash and GNU utilities. Bazelisk selects Bazel 9.3.1. The first build
needs network access for dependencies. The archive hash in
[setup.sh](../tools/setup.sh) identifies the unofficial compiler.
If you build [Rattle from source](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md#building-from-source),
use revision `3237c1496bb7566637d2bacf51c67d8c984d4e56`. In place of
`tools/setup.sh`, link the checkout containing both `rattle/` and `antt/`.

```sh
mkdir -p .cache
ln -s /absolute/path/to/checkout .cache/upstream
```

## Checks

For a first run without mutations, use `tools/check-all.sh docs rules proved differential`.
Run `tools/check-all.sh` for all five steps. A failed step gives a nonzero
exit status. See `.scratch/check-all/STEP.log` for details.

| Step | Check |
|---|---|
| docs | The first program and its output match the README. |
| rules | Tracked BUILD.bazel files contain no proof exemptions or axiom lists. |
| proved | Build the library, both examples and the [caller](../tests/app). Run `bazel test //:cocircle_test`, run the caller and compare both examples with their expected output. |
| differential | [Python](../tests/differential/run.py) checks all five compiled answers using unbounded integers, determinant minors and rational fractions. |
| refused | Build a clean copy, then require each of the 33 patches to fail at the [expected diagnostic](../tests/refused/expected.txt). |

The differential test checks one flat extension, every ordered quadruple
from three nine-point grids, 16 changes near the fast path limits
and 100,000 seeded cases. That gives 119,700 quadruples. The first
grid uses 0, 1, 2. The other two use the minimum, zero and maximum
of `i32` and `i64` respectively. Each change moves one coordinate
of an `i32` square one step inside or outside the grid.
Generated cases include perturbed lines and squares. The proof checker
does not establish that the Python model or printed text is right.

To see one rejection, run `tests/refused/run.sh in_circle_swaps_two_corners`.
Read `.scratch/refused-in_circle_swaps_two_corners.log`. The middle
term of the determinant now has the wrong sign. Some other mutations
break a proof by removing a field it names. A rejection alone does
not show that the contract rules out every implementation of that bug.

The [workflow](../.github/workflows/proved.yml) uses one caller workspace
for all five steps. To use your own, set `RATTLE_WORKSPACE` to its absolute
path. It needs both dependencies as in [the caller](api.md#start-a-caller).
By default the mutation copy has its own Bazel workspace and builds the
standard library again.

## Speed

Run `tools/compare.sh` after setup with Python 3.10 or newer and `rustc`.
It downloads and checks the two archives, then builds in `.scratch/speed`.
The benchmark is separate from CI.

Median nanoseconds per call on one logical CPU of a shared AMD EPYC
9575F on Linux. Each of 15 timed batches per entry processes 65,536
queries after one warm-up batch. The programs take turns. The common
[loop](../tests/speed/timing.rs) reads points in memory and writes one
answer byte per call. Generation, coordinate conversion, parsing,
allocation and printing are outside the timer. The [driver](../tests/speed/run.py)
compares every answer byte before reporting times.

| Same i32 inputs | cocircle | rattle-ds | robust |
|---|---:|---:|---:|
| Random orientation | 19.16 | 1.59 | 7.65 |
| Orientation with determinant +1 or -1 | 13.72 | 1.74 | 7.15 |
| Random in-circle | 52.17 | - | 10.74 |
| In-circle on a square | 45.21 | - | 364.71 |
| Random point on segment query | 17.32 | 1.53 | - |
| Random segment meeting | 68.60 | 11.43 | - |

Both Rattle libraries use O3 and whole-program optimization.
[rattle-ds at f5f0422](https://github.com/omnet-systems/rattle-ds/blob/f5f0422cb915a46e91675037a998d97e7ae4d863/src/orientation.rt)
uses pairs of `i32` and products in `i128`. Its own module selection
script extracts the orientation module and its proof dependencies.
[Rust robust 1.2.0](https://docs.rs/robust/1.2.0/robust/) uses adaptive
floating-point predicates, compiled with rustc 1.98.0, `-O` and link-time
optimization. All shared inputs convert exactly to `f64`. A dash means
there was no matching call in the comparison.

The random coordinates are uniform over the input type. Unit turns
subtract products above `2^60`. The square cases rotate a point by
quarter turns around the origin, so every query is a tie. These mixes
exercise different paths and do not predict the cost of a mesh update.

For uniform full-width `i64` inputs, only cocircle ran. Orientation
took 20.22 ns, in-circle 68.25, point on segment 20.76, segment
meeting 81.84 and point in triangle 53.66. Arbitrary `i64` inputs
cannot be narrowed to either other representation without loss.
