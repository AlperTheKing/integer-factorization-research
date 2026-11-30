//! Exhaustive small-ring check of the cyclic cubic collision probabilities.
//! The modulus bound keeps products inside ordinary scalar i64 arithmetic.
#![forbid(unsafe_code)]

type Element = [i64; 3];

fn mul(x: Element, y: Element, modulus: i64) -> Element {
    let mut c = [0; 5];
    for (i, xi) in x.into_iter().enumerate() {
        for (j, yj) in y.into_iter().enumerate() {
            c[i + j] += xi * yj;
        }
    }
    // theta^3 = 1 + 2 theta - theta^2.
    for i in (3..=4).rev() {
        let v = c[i];
        c[i - 3] += v;
        c[i - 2] += 2 * v;
        c[i - 1] -= v;
    }
    [c[0], c[1], c[2]].map(|v| v.rem_euclid(modulus))
}

fn power(mut x: Element, mut exponent: u64, modulus: i64) -> Element {
    let mut y = [1, 0, 0];
    while exponent != 0 {
        if exponent & 1 != 0 {
            y = mul(y, x, modulus);
        }
        x = mul(x, x, modulus);
        exponent >>= 1;
    }
    y
}

fn norm(x: Element, modulus: i64) -> i64 {
    // Determinant of multiplication by x, with columns x, x*theta, x*theta^2.
    let y = mul(x, [0, 1, 0], modulus);
    let z = mul(x, [0, 0, 1], modulus);
    (x[0] * (y[1] * z[2] - y[2] * z[1])
        - x[1] * (y[0] * z[2] - y[2] * z[0])
        + x[2] * (y[0] * z[1] - y[1] * z[0])).rem_euclid(modulus)
}

fn gcd(mut a: i64, mut b: i64) -> i64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a.abs()
}

fn tests([a, b, c]: Element, modulus: i64) -> (i64, i64) {
    let index = b*b*b - 2*b*b*c - b*c*c + c*c*c;
    let x = [a, b, c];
    let sigma_theta = [-2, 0, 1];
    let square = mul(sigma_theta, sigma_theta, modulus);
    let diff = std::array::from_fn(|i| {
        (x[i] - (if i == 0 { a } else { 0 }) - b*sigma_theta[i] - c*square[i]).rem_euclid(modulus)
    });
    let value = norm(diff, modulus);
    assert!([7*index, -7*index].iter().any(|s| s.rem_euclid(modulus) == value));
    (gcd(modulus, index), gcd(gcd(modulus, b), c))
}

fn main() {
    println!("prime\texponent\tnone\tpartial\tall");
    for p in [2, 3, 5, 11, 13, 19, 29, 43] {
        let split = p % 7 == 1 || p % 7 == 6;
        for exponent in [1, 2, 3, 6, 12, 24, 42] {
            let mut states = [0; 3];
            for a in 0..p {
                for b in 0..p {
                    for c in 0..p {
                        let x = [a, b, c];
                        if norm(x, p) != 0 {
                            let (index, scalar) = tests(power(x, exponent as u64, p), p);
                            states[usize::from(index == p) + usize::from(scalar == p)] += 1;
                        }
                    }
                }
            }
            let expected = if split {
                let g = gcd(p-1, exponent);
                let h = (p-1)/g;
                [h*(h-1)*(h-2), 3*h*(h-1), h].map(|v| v*g.pow(3))
            } else {
                let all = (p-1)*gcd(p*p+p+1, exponent);
                [p*p*p-1-all, 0, all]
            };
            assert_eq!(states, expected);
            println!("{p}\t{exponent}\t{}\t{}\t{}", states[0], states[1], states[2]);
        }
    }
    // These computations receive only the modulus, element and exponent.
    let n = 247;
    let x = [0, 1, 0];
    assert_eq!(gcd(n, norm(x, n)), 1);
    let (p, scalar) = tests(power(x, 6, n), n);
    assert!(1 < p && p < n && n % p == 0 && scalar == 1);
    eprintln!("N={n}, alpha=theta, M=6: index gcd={p}, coefficient gcd={scalar}, quotient={}", n/p);
}
