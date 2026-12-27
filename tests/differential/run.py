#!/usr/bin/env python3
"""Compares the library's answers with the same definitions computed here in Python's unbounded integers and fractions.

Usage: tests/differential/run.py ANSWERS [COUNT]
ANSWERS is the built `//tests/differential:answers`. COUNT is the number of random quadruples (default 100000).
"""

import itertools
import random
import subprocess
import sys
from fractions import Fraction

LEAST, MOST = -(2**63), 2**63 - 1


def cross(a, b, c):
    return a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1])


def circle(a, b, c, d):
    # The 4 by 4 determinant with rows (x, y, x^2 + y^2, 1), by its minors: not the formula that the library is proved for.
    def minor(p, q, r):
        lift = [p[0] ** 2 + p[1] ** 2, q[0] ** 2 + q[1] ** 2, r[0] ** 2 + r[1] ** 2]
        return lift[0] * (q[0] * r[1] - r[0] * q[1]) - lift[1] * (p[0] * r[1] - r[0] * p[1]) + lift[2] * (
            p[0] * q[1] - q[0] * p[1]
        )

    return minor(a, b, c) - minor(a, b, d) + minor(a, c, d) - minor(b, c, d)


def along(p, a, b):
    """The fraction of the way from a to b at which p is, or None if p is off the line."""
    if a == b:
        return Fraction(0) if p == a else None
    axis = 0 if a[0] != b[0] else 1
    part = Fraction(p[axis] - a[axis], b[axis] - a[axis])
    other = 1 - axis
    return part if a[other] + part * (b[other] - a[other]) == p[other] else None


def on_segment(p, a, b):
    part = along(p, a, b)
    return part is not None and 0 <= part <= 1


def segments_meet(a, b, c, d):
    u, v, w = [(q[0] - p[0], q[1] - p[1]) for p, q in ((a, b), (c, d), (a, c))]
    det = u[0] * v[1] - u[1] * v[0]
    if det == 0:
        # On parallel lines a common point can only begin or end at an end of one of them.
        return on_segment(a, c, d) or on_segment(b, c, d) or on_segment(c, a, b) or on_segment(d, a, b)
    s, t = Fraction(w[0] * v[1] - w[1] * v[0], det), Fraction(w[0] * u[1] - w[1] * u[0], det)
    return 0 <= s <= 1 and 0 <= t <= 1


def in_triangle(p, a, b, c):
    area = cross(a, b, c)
    if area == 0:
        return on_segment(p, a, b) or on_segment(p, b, c) or on_segment(p, c, a)
    return all(Fraction(part, area) >= 0 for part in (cross(p, b, c), cross(a, p, c), cross(a, b, p)))


def expected(a, b, c, d):
    symbol = lambda n: "0" if n == 0 else "+" if n > 0 else "-"
    flags = (on_segment(c, a, b), segments_meet(a, b, c, d), in_triangle(d, a, b, c))
    turn, det = cross(a, b, c), circle(a, b, c, d)
    if turn == 0:
        side = "N"
    elif det == 0:
        side = "O"
    else:
        side = "I" if turn * det > 0 else "X"
    return symbol(turn) + symbol(det) + "".join("1" if flag else "0" for flag in flags) + side


def clamp(n):
    return max(LEAST, min(MOST, n))


def nudged(point):
    return tuple(clamp(n + random.choice([-1, 0, 0, 1])) for n in point)


def any_point():
    def coordinate():
        near = random.choice([LEAST, MOST, 0]) + random.randint(-3, 3)
        return clamp(random.choice([near, random.randint(LEAST, MOST), random.randint(-20, 20)]))

    return coordinate(), coordinate()


def near_a_line():
    """Four points on or one step off a line through as much of the plane as fits."""
    step = (random.randint(-(2**40), 2**40), random.randint(-(2**40), 2**40))
    offsets = [random.randint(-(2**22), 2**22) for _ in range(4)]
    return [nudged(tuple(n * offset for n in step)) for offset in offsets]


def near_a_circle():
    """The corners of a square around the origin, the last one on or one step off its circle."""
    s = random.randint(0, MOST)
    t = random.randint(0, MOST)
    corners = [(s, t), (-t, s), (-s, -t), (t, -s)]
    return corners[:3] + [nudged(corners[3])]


def quadruples(count):
    # All three edge turns vanish, even beyond the end of a collapsed triangle.
    yield ((0, 0), (1, 0), (2, 0), (3, 0))
    small = list(itertools.product(range(3), repeat=2))
    yield from itertools.product(small, repeat=4)
    extreme = list(itertools.product([LEAST, 0, MOST], repeat=2))
    yield from itertools.product(extreme, repeat=4)
    lo, hi = -(2**31), 2**31 - 1
    boundary = list(itertools.product([lo, 0, hi], repeat=2))
    yield from itertools.product(boundary, repeat=4)

    # Change a single coordinate at a time, including the last one tested.
    square = [lo, lo, hi, lo, hi, hi, lo, hi]
    for index, n in enumerate(square):
        direction = -1 if n == lo else 1
        for offset in (-1, 1):
            row = square.copy()
            row[index] = n + direction * offset
            yield tuple(zip(row[::2], row[1::2]))

    kinds = [lambda: [any_point() for _ in range(4)], near_a_line, near_a_circle]
    for index in range(count):
        yield kinds[index % 3]()


def main():
    sample = "0 0 2 0 0 2 1 1\n"
    for command in ([sys.argv[1]], [sys.argv[1], b"\xff"]):
        plain = subprocess.run(command, input=sample + "+" + sample, stdout=subprocess.PIPE, text=True, check=True)
        if plain.stdout != "++001\n++001\n":
            sys.exit(f"expected five answers per line, got {plain.stdout!r}")

    random.seed(1)
    cases = list(quadruples(int(sys.argv[2]) if len(sys.argv) > 2 else 100_000))
    text = "".join(" ".join(str(n) for point in case for n in point) + "\n" for case in cases)
    run = subprocess.run([sys.argv[1], "--circle-side"], input=text, stdout=subprocess.PIPE, text=True, check=True)
    answers = run.stdout.split()
    if len(answers) != len(cases):
        sys.exit(f"{len(cases)} questions, but {len(answers)} answers")

    wrong = [(case, answer) for case, answer in zip(cases, answers) if answer != expected(*case)]
    for case, answer in wrong[:5]:
        print(f"{case}: {answer}, but expected {expected(*case)}")
    if wrong:
        sys.exit(f"{len(wrong)} of {len(cases)} answers differ")

    seen = [len({answer[place] for answer in answers}) for place in range(6)]
    if seen != [3, 3, 2, 2, 2, 4]:
        sys.exit(f"the points do not reach every answer: {seen}")
    print(f"{len(cases)} answers agree")


main()
