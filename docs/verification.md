# Verification

## What the build checks

[The determinant and circle contracts](../src/lib.rt) and [the region tests](../src/regions.rt)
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
`tools/setup.sh`, link the root containing `rattle/`, `antt/` and `x86-model/`.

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
| rules | Scan tracked BUILD.bazel lines for unproved, axioms or literal `proved = False`. Review variables and macros separately. |
| proved | Build the library, both examples and the [caller](../tests/app). Run `bazel test //:cocircle_test`, run the caller and compare both examples with their expected output. |
| differential | [Python](../tests/differential/run.py) checks all five compiled answers using unbounded integers, determinant minors and rational fractions. |
| refused | Build a clean copy, then require each of the 36 patches to fail at the [expected diagnostic](../tests/refused/expected.txt). |

The differential test checks one flat extension, every ordered quadruple
from three nine-point grids, 16 changes near the fast path limits
and 100,000 seeded cases. That gives 119,700 quadruples. The first
grid uses 0, 1, 2. The other two use the minimum, zero and maximum
of `i64` and `i32` respectively. Each change moves one coordinate
of an `i32` square one step inside or outside the grid.
Generated cases include perturbed lines and squares. The proof checker
does not establish that the Python model or printed text is right.

To see one rejection, run `tests/refused/run.sh in_circle_swaps_two_corners`.
Read `.scratch/refused-in_circle_swaps_two_corners.log`. The middle
term of the determinant now has the wrong sign. Some other mutations
break a proof by removing a field it names. A rejection alone does
not show that the contract rules out every implementation of that bug.

[CI](../.github/workflows/proved.yml) runs docs, rules, proved and differential together.
[Refusal tests](../.github/workflows/faults.yml) use a separate caller workspace.
Give `RATTLE_WORKSPACE` the absolute [caller](api.md#start-a-project) path.
Mutation copies normally rebuild the standard library.

## Speed

Run `tools/compare.sh` after setup with Python 3.10 or newer and `rustc`.
It downloads and checks the two archives, then builds in `.scratch/speed`.
The benchmark is separate from CI.

Times are nanoseconds per call on one logical CPU of a shared AMD EPYC
9575F on Linux. We took the median of three complete runs on CPU 34.
Each run reports the median of 15 batches of 65,536 queries per entry
after one warm-up batch. The programs take turns. The common
[loop](../tests/speed/timing.rs) reads points in memory and writes one
answer byte per call. Generation, coordinate conversion, parsing,
allocation and printing are outside the timer. The [driver](../tests/speed/run.py)
compares every answer byte across programs and repetitions.
Shared load affects wall time. Random turn medians ranged from 3.73
to 3.90 ns and random circle medians from 9.22 to 9.55 ns.

For the before column we included the original speed binary from
`5032d93` in each run. To repeat that comparison, run
`tools/compare.sh` in a checkout of that revision first. Set
`COCIRCLE_BASELINE` to the absolute path of its
`.scratch/speed/bazel-bin/speed` when running the current script.

| Same i32 inputs | Before | cocircle | rattle-ds | robust |
|---|---:|---:|---:|---:|
| Random orientation | 25.50 | 3.90 | 2.27 | 8.26 |
| Orientation with determinant +1 or -1 | 15.51 | 3.82 | 2.22 | 8.20 |
| Random in-circle | 78.59 | 9.49 | - | 12.02 |
| In-circle on a square | 69.99 | 9.70 | - | 580.73 |
| Random point on segment query | 24.84 | 3.61 | 2.27 | - |
| Random segment meeting | 107.26 | 19.30 | 14.96 | - |
| Random point in triangle query | 71.94 | 15.38 | - | - |

Both Rattle libraries use O3 and whole-program optimization.
[rattle-ds at f5f0422](https://github.com/omnet-systems/rattle-ds/blob/f5f0422cb915a46e91675037a998d97e7ae4d863/src/orientation.rt)
uses pairs of `i32` and products in `i128`. Its own module selection
script extracts the orientation module and its proof dependencies.
[Rust robust 1.2.0](https://docs.rs/robust/1.2.0/robust/) uses adaptive
floating-point predicates, compiled with rustc 1.93.0, `-O` and link-time
optimization. The shared `i32` inputs convert exactly to `f64`. A dash means
there was no matching call in the comparison.

The random coordinates are uniform over the input type. The mixed
batch shuffles 32,768 random `i32` rows with 32,768 random `i64` rows
outside that range. Only cocircle ran on these inputs. A row holds
four points and takes 64 bytes in cocircle and 32 in rattle-ds.

| Random query | i64 before | i64 now | Mixed before | Mixed now |
|---|---:|---:|---:|---:|
| Orientation | 27.33 | 14.05 | 28.87 | 12.18 |
| In-circle | 108.57 | 50.70 | 98.29 | 32.42 |
| Point on segment | 28.64 | 15.16 | 29.38 | 12.85 |
| Segment meeting | 126.94 | 69.99 | 118.01 | 46.55 |
| Point in triangle | 77.37 | 40.43 | 78.12 | 31.86 |

Unit turns subtract products above `2^60`. Square cases rotate a point
by quarter turns around the origin. Flat cases use the four collinear
points `2p, -p, 0, p`. The two segments overlap and the last point
lies inside the flat triangle. These are exact boundary cases.

| Boundary query | i32 before | i32 now | i64 before | i64 now |
|---|---:|---:|---:|---:|
| Flat orientation | 19.39 | 3.91 | 22.56 | 10.55 |
| In-circle on a square | 69.99 | 9.70 | 94.84 | 42.90 |
| Point on segment | 20.94 | 6.57 | 24.78 | 15.46 |
| Segment meeting | 68.87 | 16.31 | 94.09 | 57.80 |
| Point in triangle | 58.75 | 16.09 | 77.79 | 46.59 |

The range test uses coordinates. A small shape translated far from
the origin can take the wide path. These batches do not predict the
cost of a mesh update.
