# Changelog

## 0.2.0 - 2026-12-26

Use `circle_side` to test a point in either winding. It reports `NoCircle` when the first three points are collinear or repeated. The signed predicate stays available.
Use `Point` and `Sign` as ordered or hashed keys.

## 0.1.0

- First release. Exact orientation, in-circle, point on segment, segment
  meeting and point in triangle for every pair of signed 64-bit coordinates.
- [Guarantees](docs/guarantees.md) include flat and repeated points,
  closed boundaries, changes of order, translation and quarter turns.
- [Examples](examples) show how to check winding and keep a one-unit
  difference above the precision of binary64.
