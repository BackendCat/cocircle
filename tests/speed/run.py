"""Compare every output byte before reporting the median time per predicate."""

import os
import random
import statistics
import subprocess

COUNT = 65_536
RATTLE = "bazel-bin/speed"
RUST = "./compare"
TURN = [(RATTLE, "turn"), (RATTLE, "ds-turn"), (RUST, "turn")]
CIRCLE = [(RATTLE, "circle"), (RUST, "circle")]
ON = [(RATTLE, "on"), (RATTLE, "ds-on")]
MEET = [(RATTLE, "meet"), (RATTLE, "ds-meet")]


def main():
    cpu = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpu})
    print(f"CPU {cpu}, {COUNT} calls per batch, ns/call")
    random.seed(42)
    scattered = sample(lambda: [number() for _ in range(8)])
    compare("random turn", scattered, TURN)
    compare("unit turn", sample(unit_turn), TURN)
    compare("random circle", scattered, CIRCLE)
    compare("square", sample(square), CIRCLE)
    compare("random segment", scattered, ON)
    compare("random meeting", scattered, MEET)
    compare("random triangle", scattered, [(RATTLE, "triangle")])

    wide = sample(lambda: [random.randrange(-(2**63), 2**63) for _ in range(8)])
    # Exactly half the calls leave the i32 grid. Shuffle to defeat simple branch prediction.
    half = COUNT // 2
    rows = scattered.splitlines(keepends=True)[:half] + wide.splitlines(keepends=True)[:half]
    random.shuffle(rows)
    assert sum(all(-(2**31) <= int(n) < 2**31 for n in row.split()[:6]) for row in rows) == half
    mixed = b"".join(rows)
    for label, batch in (("i64", wide), ("mixed", mixed)):
        for predicate in ("turn", "circle", "on", "meet", "triangle"):
            compare(f"{label} {predicate}", batch, [(RATTLE, predicate)])

    for label, bits in (("flat", 31), ("wide flat", 63)):
        batch = sample(lambda: flat(bits))
        for predicate in ("turn", "on", "meet", "triangle"):
            compare(f"{label} {predicate}", batch, [(RATTLE, predicate)])
    compare("large square", sample(large_square), [(RATTLE, "circle")])


def number():
    return random.randrange(-(2**31), 2**31)


def unit_turn():
    # Two products larger than 2^60 differ by one.
    k = random.randrange(2**30 + 2, 2**31 - 1)
    side = random.choice([-1, 1])
    return [0, 0, k, side * (k - 1), k + 1, side * k, 0, 0]


def square():
    x, y = number() // 2, number() // 2
    return [x, y, -y, x, -x, -y, y, -x]


def flat(bits):
    # Overlapping segments and a point in a flat triangle.
    limit = 2 ** (bits - 1)
    x, y = (random.randrange(-limit, limit) for _ in range(2))
    return [2 * x, 2 * y, -x, -y, 0, 0, x, y]


def large_square():
    x, y = (random.randrange(-(2**62), 2**62) for _ in range(2))
    return [x, y, -y, x, -x, -y, y, -x]


def sample(make):
    return "".join(" ".join(map(str, make())) + "\n" for _ in range(COUNT)).encode()


def compare(name, rows, commands):
    baseline = os.environ.get("COCIRCLE_BASELINE")
    if baseline:
        commands = [(baseline, commands[0][1]), *commands]
    times = {command: [] for command in commands}
    expected = None
    for run in range(16):
        start = run % len(commands)
        for command in commands[start:] + commands[:start]:
            output = subprocess.check_output(command, input=rows)
            elapsed, answers = output.split(b"\n", 1)
            if expected is None:
                expected = answers
            if len(answers) != COUNT or answers != expected:
                raise SystemExit(f"{name} disagrees at {command}")
            if run:
                times[command].append(int(elapsed) / COUNT)
    for command, samples in times.items():
        print(f"{name:16} {' '.join(command):24} {statistics.median(samples):7.2f}")


if __name__ == "__main__":
    main()
