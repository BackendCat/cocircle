# What cocircle promises

These promises cover six geometric predicates and a [decimal reader](../src/decimal.rt) on x86-64 Linux. They use a plane
with x increasing to the right and y upwards.

**Proof** means AnTT checked the named contract or theorem. An ordinary
postcondition describes a result only if the call returns. The six predicates are total, take every input of their types and have no error result.
The Boolean contracts say both when the answer is true and when it is false.

The [definitions](../specs/Lib.antt) use unbounded integers.
[Public theorems](../lemmas/) are under `Rattle.cocircle.specs.Lemmas`.
In those theorems `turn` and `incircle` stand for the two returned signs.
See [a caller that uses the proofs](../tests/app/proofs/Lib.antt).

## From decimal text to a sign

In addition to the geometric predicates above, the library offers
`parse_fixed`. It is total and returns `None` for invalid input.

| Step | Check |
|---|---|
| Pick one scale for all axes and points | Trust the caller. Mixing units changes circles. |
| Bytes to grid units | Proved by `parse_fixed` and [fixed](../specs/Decimal.antt). The result equals the specified digit scan, including rejection. This accepts leading zeros and negative zero. The integer magnitude can reach 2^63 only with a minus sign. Boundary cases are tested. |
| Units to points | Trust the caller to check `Some` and keep the coordinates in order. |
| Points to signs or Boolean answers | Proved against unbounded integer arithmetic as below. |

## Promises

### Use the full grid

| Promise | Held by | Where |
|---|---|---|
| Every coordinate from `-2^63` through `2^63 - 1` is accepted, including both limits in one call. | proof | `Point`, all six contracts, `corners_are_on_a_circle` and `middle_is_covered` in [the caller](../tests/app/src/main.rt) |
| No call panics, loops forever, allocates on the heap or performs I/O. | proof | `#![total]`, [`allowances`](../specs/Allows.antt) |
| Neither overflow nor rounding changes a sign, even when two products above `i128::MAX` differ by one. | proof | `orientation`, `in_circle`, `sign_of`, `almost_flat` |
| For `S = 2^64 - 1`, differences have magnitude at most `S`, cross products and squared distances at most `2*S^2`, and circle determinants at most `12*S^4`. | proof | `difference-bound`, `cross-bound`, `distance-bound`, `circle-bound` in [Bounds](../lemmas/Bounds.antt) |

### Decide which side

| Promise | Held by | Where |
|---|---|---|
| For distinct a and b, `orientation(a,b,c)` is Positive to the left of the directed line from a to b, Negative to the right and Zero on the line. | proof | `orientation`, `cross`, `positive-sign`, `negative-sign`, `zero-sign` |
| `in_circle` always returns the sign of the exact in-circle determinant, even for collinear corners. | proof | `in_circle`, `circle`, `sign` |
| `circle_side` uses both exact signs. A zero turn takes precedence over the determinant, even for repeated corners. | proof | `circle_side`, `side` |
| Repeating any point gives Zero in either sign test. | proof | `turn-repeat`, `incircle-repeat` |
| Cycling the first three points preserves either sign, and exchanging two points reverses it, leaving Zero alone. | proof | `turn-cycle`, `turn-swaps`, `incircle-cycle`, `incircle-swaps`, `reversed` |
| Cycling all four arguments of `in_circle` once reverses the sign and twice preserves it. | proof | `incircle-next`, `incircle-across` |

### Include the boundary

| Promise | Held by | Where |
|---|---|---|
| `on_segment(p,a,b)` includes both ends, excludes extensions and accepts only a when a equals b. | proof | `OnSegment`, `both-ends`, `point-segment` |
| `segments_meet` accepts exactly the pairs with a common point, including a touch, an overlap or a crossing between grid points. | proof | `SegmentsMeet`, `shared-end`, `middle_is_covered` |
| `in_triangle` includes exactly the weighted means of the three corners with nonnegative integer weights of positive sum. | proof | `InTriangle`, `edge-inside` |
| A flat triangle covers exactly its three closed segments, even if two corners coincide or all three are one point. | proof | `triangle-flat`, `triangle-repeat`, `point-triangle` |
| Reversing either segment, exchanging the segments or reordering triangle corners preserves the Boolean answers. | proof | `segment-reverse`, `meet-reverse`, `meet-swap`, `triangle-cycle`, `triangle-swap`, `same-answer` |

## Together

| Promise | Held by | Where |
|---|---|---|
| Moving every point by the same integer vector preserves the two signs and three Boolean answers if the new coordinates fit. | proof | `turn-moved`, `incircle-moved`, `segment-moved`, `meet-moved`, `triangle-moved` |
| Rotating every point from `(x,y)` to `(-y,x)` preserves the two signs and three Boolean answers if the new coordinates fit. | proof | `turn-rotated`, `incircle-rotated`, `segment-rotated`, `meet-rotated`, `triangle-rotated` |
| With Positive orientation of a,b,c, `in_circle(a,b,c,d)` is Positive inside their circle, Zero on it and Negative outside, with signs reversed for Negative orientation. | proof | `centre-b`, `centre-c`, `circumcircle`, `circle-sign` |
| For three distinct collinear corners the circle determinant is zero exactly when the fourth point is on their line. | proof | `circle-flat` |
| Every point of a nonflat triangle except its corners lies strictly inside the circle, including points along a side. | proof | `triangle-disc`, `circumcircle` |
| A point is on a segment exactly when its orientation is Zero and both coordinates are within the closed endpoint ranges. | proof | `segment-by-turn` |
| Two segments meet exactly when each has endpoints of opposite nonzero orientations against the other, or an endpoint lies on the other segment. | proof | `meet-by-turns`, `Straddle`, `Ends` |
| For a nonflat triangle, a point is covered exactly when its turns against AB, BC and CA each match the triangle's turn or are Zero. | proof | `triangle-by-turns`, `Matches` |
| For a covered point of a nonflat triangle, a Zero turn against AB means it is on segment AB and conversely. | proof | `triangle-edge` |
| `segments_meet(p,p,a,b)` and `in_triangle(p,a,b,a)` both equal `on_segment(p,a,b)`. | proof | `point-meets`, `triangle-repeat`, `three_ways` |

## The compiled programs

| Promise | Held by | Where |
|---|---|---|
| The first example prints inside for the clockwise query, on for the square and no unique circle for the flat triple. | tests | [position and main](../examples/circle/src/main.rt), [step_proved](../tools/check-all.sh) |
| The two signs and three Boolean answers agree with a separate model for three grids, 16 changes near the i32 limits, a flat extension and 100,000 seeded cases. | tests | [expected, quadruples and main](../tests/differential/run.py) |

## What we rely on

- The mathematical definitions above must express the intended geometry. A mistake there can give a proved answer to the wrong question.
- AnTT and the Rattle compiler at [the pinned revision](../MODULE.bazel) must check and translate the program faithfully. A fault can invalidate a verdict or change a result. Recheck the final program when changing the toolchain or library.
- The target needs working hardware, enough stack and time to run. Stack exhaustion can stop the process before an answer.

## What we do not promise

- **A circle for Zero orientation.** Check orientation first. With (0,0), (1,0), (2,0) and query (0,1), the answer is Positive despite the flat corners. See `flat_nonzero` in [Examples](../lemmas/Examples.antt).
- **A tie breaker or a triangulation.** Choose a consistent rule for cocircular points in the calling algorithm.
- **Floating point input or a tolerance.** Use a common exact integer grid that fits, or a predicate for your input format. Rounding can move a point onto an edge.
- **Intersection coordinates or a circle centre as output.** Use rational constructions if you need the points themselves.
- **Checked translation or rotation of coordinates.** Widen before moving or rotating points. For example, negating `i64::MIN` takes the result out of range. Check the result before narrowing.
- **A time or stack bound.** Measure both on the target before setting a budget.

## Using another release

The [caller](first-use.md) pins v0.2.0. Within 0.x, public types, error cases
and proof imports may change between minor releases. Rebuild the caller
and its proofs before upgrading. Check any file compatibility promises
separately.
