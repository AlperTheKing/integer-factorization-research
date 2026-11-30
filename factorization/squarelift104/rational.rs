// Complete subset checks for two fixed, labeled toy MPQS examples with k = 1.
#[derive(Debug, PartialEq)]
struct Dependency {
    mask: usize,
    x: i64,
    y: i64,
    gcds: (u64, u64),
}

fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn pair(n: i64, x: i64, y: i64) -> (u64, u64) {
    (
        gcd(n as u64, (x - y).unsigned_abs()),
        gcd(n as u64, (x + y).unsigned_abs()),
    )
}

fn dependencies(n: i64, rows: &[i64]) -> Vec<Dependency> {
    let mut result = Vec::new();
    for mask in 1..(1 << rows.len()) {
        let mut x = 1_i64;
        let mut norm = 1_i64;
        for (i, &row) in rows.iter().enumerate() {
            if mask & (1 << i) != 0 {
                x *= row;
                norm *= row * row - n;
            }
        }
        if norm <= 0 {
            continue;
        }
        let y = norm.isqrt();
        if y * y == norm {
            assert_eq!((x * x - norm).rem_euclid(n), 0);
            result.push(Dependency {
                mask,
                x,
                y,
                gcds: pair(n, x, y),
            });
        }
    }
    result
}

#[derive(Debug, PartialEq)]
struct Lift {
    sign: i64,
    numerator: i64,
    denominator: i64,
    gcds: (u64, u64),
}

fn rational_lift(n: i64, dep: &Dependency) -> Option<Lift> {
    let (x, y) = (dep.x, dep.y);
    if gcd(x.unsigned_abs(), n as u64) != 1 {
        return None;
    }
    // Choose the sign s with X = sY mod N. A second rational square
    // requires X/(sY) to be positive and its reduced terms to be squares.
    let sign = if dep.gcds.0 == n as u64 {
        1
    } else if dep.gcds.1 == n as u64 {
        -1
    } else {
        return None;
    };
    if x.signum() != sign {
        return None;
    }
    let common = gcd(x.unsigned_abs(), y as u64) as i64;
    let (top, bottom) = (x.abs() / common, y / common);
    let (numerator, denominator) = (top.isqrt(), bottom.isqrt());
    if numerator * numerator != top || denominator * denominator != bottom {
        return None;
    }
    assert_eq!((top - bottom).rem_euclid(n), 0);
    Some(Lift {
        sign,
        numerator,
        denominator,
        gcds: pair(n, numerator, denominator),
    })
}

fn main() {
    for (n, rows) in [(57, &[1, 5, 20][..]), (481, &[9, 11, 22, 49][..])] {
        let found = dependencies(n, rows);
        println!(
            "N={n}  nonempty subsets={}  signed-square dependencies={}",
            (1_usize << rows.len()) - 1,
            found.len()
        );
        for dep in &found {
            println!(
                "  mask={:#b}  X={}  Y={}  first gcds={:?}",
                dep.mask, dep.x, dep.y, dep.gcds
            );
        }
        for dep in &found {
            if let Some(lift) = rational_lift(n, dep) {
                println!(
                    "  mask={:#b}  s={:+}  X/(sY)=({}/{})^2  second gcds={:?}",
                    dep.mask, lift.sign, lift.numerator, lift.denominator, lift.gcds
                );
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn complete_toy_subsets_and_reduced_roots() {
        for (n, rows, x, y, top, bottom, gcds) in [
            (57, &[1, 5, 20][..], 100, 784, 5, 14, (3, 19)),
            (481, &[9, 11, 22, 49][..], 106_722, 28_800, 77, 40, (37, 13)),
        ] {
            let found = dependencies(n, rows);
            let dep = Dependency {
                mask: (1 << rows.len()) - 1,
                x,
                y,
                gcds: (n as u64, 1),
            };
            assert_eq!(found, [dep]);
            assert_eq!(
                rational_lift(n, &found[0]),
                Some(Lift {
                    sign: 1,
                    numerator: top,
                    denominator: bottom,
                    gcds,
                })
            );
        }
    }

    #[test]
    fn negating_a_row_reverses_orientation() {
        let found = dependencies(57, &[-1, 5, 20]);
        assert_eq!(found.len(), 1);
        assert_eq!(found[0].gcds, (1, 57));
        assert_eq!(
            rational_lift(57, &found[0]),
            Some(Lift {
                sign: -1,
                numerator: 5,
                denominator: 14,
                gcds: (3, 19),
            })
        );
    }
}
