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

    wide = sample(lambda: [random.randrange(-(2**63), 2**63) for _ in range(8)])
    for predicate in ("turn", "circle", "on", "meet", "triangle"):
        compare("i64 " + predicate, wide, [(RATTLE, predicate)])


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


def sample(make):
    return "".join(" ".join(map(str, make())) + "\n" for _ in range(COUNT)).encode()


def compare(name, rows, commands):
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
