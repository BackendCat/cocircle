//! For each line of eight coordinates `ax ay bx by cx cy dx dy` on standard input, one line of answers: `orientation` of a, b
//! and c, `in_circle`, `on_segment` of c on a b, `segments_meet`, and `in_triangle` of d in a b c, then the circle side of d.

use cocircle::{
    circle_side, in_circle, in_triangle, on_segment, orientation, parse_fixed, segments_meet, CircleSide, Point, Sign,
};
use std::io::{self, Read, Write};

fn main() {
    // Exercise the public decimal reader from outside the library.
    assert_eq!(parse_fixed(b"-0.03", 2), Some(-3));
    assert_eq!(parse_fixed(b"1:", 0), None);
    assert_eq!(parse_fixed(b"+1", 0), None);
    assert_eq!(parse_fixed(b"1.2", 2), None);

    let mut text = String::new();
    io::stdin().read_to_string(&mut text).unwrap();

    let mut answers = String::new();
    for line in text.lines() {
        let numbers: Vec<i64> = line.split(' ').map(|number| {
            let n = number.parse().unwrap();
            assert_eq!(parse_fixed(number.as_bytes(), 0), Some(n));
            n
        }).collect();
        let point = |n: usize| Point { x: numbers[2 * n], y: numbers[2 * n + 1] };
        let (a, b, c, d) = (point(0), point(1), point(2), point(3));

        answers.push_str(symbol(orientation(a, b, c)));
        answers.push_str(symbol(in_circle(a, b, c, d)));
        answers.push_str(if on_segment(c, a, b) { "1" } else { "0" });
        answers.push_str(if segments_meet(a, b, c, d) { "1" } else { "0" });
        answers.push_str(if in_triangle(d, a, b, c) { "1" } else { "0" });
        answers.push_str(match circle_side(a, b, c, d) {
            CircleSide::NoCircle => "N\n",
            CircleSide::Inside => "I\n",
            CircleSide::On => "O\n",
            CircleSide::Outside => "X\n",
        });
    }
    io::stdout().write_all(answers.as_bytes()).unwrap();
}

fn symbol(sign: Sign) -> &'static str {
    match sign {
        Sign::Negative => "-",
        Sign::Zero => "0",
        Sign::Positive => "+",
    }
}
