//! For each line of eight coordinates `ax ay bx by cx cy dx dy` on standard input, one line of answers: `orientation` of a, b
//! and c, `in_circle`, `on_segment` of c on a b, `segments_meet`, and `in_triangle` of d in a b c.

use cocircle::{in_circle, in_triangle, on_segment, orientation, segments_meet, Point, Sign};
use std::io::{self, Read, Write};

fn main() {
    let mut text = String::new();
    io::stdin().read_to_string(&mut text).unwrap();

    let mut answers = String::new();
    for line in text.lines() {
        let numbers: Vec<i64> = line.split(' ').map(|number| number.parse().unwrap()).collect();
        let point = |n: usize| Point { x: numbers[2 * n], y: numbers[2 * n + 1] };
        let (a, b, c, d) = (point(0), point(1), point(2), point(3));

        answers.push_str(symbol(orientation(a, b, c)));
        answers.push_str(symbol(in_circle(a, b, c, d)));
        answers.push_str(if on_segment(c, a, b) { "1" } else { "0" });
        answers.push_str(if segments_meet(a, b, c, d) { "1" } else { "0" });
        answers.push_str(if in_triangle(d, a, b, c) { "1\n" } else { "0\n" });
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
