// Independent enumeration of signed four-square tuples and local unit pairs.
const LIMIT: usize = 2048;

#[derive(Default, Clone, Copy)]
struct Counts {
    all: usize,
    gaussian: usize,
    gaussian_union: usize,
    eisenstein: usize,
    eisenstein_union: usize,
    rotated_gaussian: usize,
    rotated_eisenstein: usize,
}

fn tuples() -> Vec<Counts> {
    let mut result = vec![Counts::default(); LIMIT + 1];
    let bound = (LIMIT as i32).isqrt();
    for a in -bound..=bound {
        let b_max = (LIMIT as i32 - a * a).isqrt();
        for b in -b_max..=b_max {
            let remainder = LIMIT as i32 - a * a - b * b;
            let c_max = remainder.isqrt();
            for c in -c_max..=c_max {
                let d_max = (remainder - c * c).isqrt();
                for d in -d_max..=d_max {
                    let n = (a * a + b * b + c * c + d * d) as usize;
                    let z = &mut result[n];
                    z.all += 1;
                    z.gaussian += usize::from(c == 0 && d == 0);
                    let zeros = [a, b, c, d].iter().filter(|&&v| v == 0).count();
                    z.gaussian_union += usize::from(zeros == 2);
                    z.eisenstein += usize::from(b == c && c == d);
                    let [i, j, k, l] = [a.abs(), b.abs(), c.abs(), d.abs()];
                    let triple = (i == j && (j == k || j == l)) || (k == l && (k == i || k == j));
                    z.eisenstein_union += usize::from(triple);
                    // Five times a rational orthogonal transformation. Each block
                    // is a 3-4-5 rotation between a target axis and a different axis.
                    let y = 3 * b + 4 * d;
                    let zc = 3 * c - 4 * a;
                    let w = 3 * d - 4 * b;
                    z.rotated_gaussian += usize::from(zc == 0 && w == 0);
                    z.rotated_eisenstein += usize::from(y == zc && zc == w);
                }
            }
        }
    }
    result
}

fn prime(x: usize) -> bool {
    x >= 2 && (2..=x.isqrt()).all(|d| x % d != 0)
}

fn binary_count(n: usize, weight: usize) -> usize {
    let mut count = 0;
    for y in 0..=(n / weight).isqrt() {
        let x2 = n - weight * y * y;
        if x2.isqrt().pow(2) == x2 {
            count += if x2 == 0 { 1 } else { 2 } * if y == 0 { 1 } else { 2 };
        }
    }
    count
}

fn gcd(mut a: usize, mut b: usize) -> usize {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn congruence_scan(maximum: usize) -> (usize, usize) {
    let mut classes = 0;
    let mut factorizations = 0;
    for m in 1..=maximum {
        let units: Vec<_> = (0..m).filter(|&x| gcd(x, m) == 1).collect();
        let mut first = vec![None; m];
        let mut constant = vec![true; m];
        for &x in &units {
            for &y in &units {
                let r = (x * y) % m;
                let value = ((x + 1) * (y + 1)) % m;
                let initial = *first[r].get_or_insert(value);
                constant[r] &= initial == value;
                factorizations += 1;
            }
        }
        for r in units {
            let mut odd = r;
            while gcd(odd, 6) != 1 {
                odd += m;
            }
            let free = 4 * if odd % 4 == 3 { 2 } else { 1 } * if odd % 3 == 2 { 3 } else { 1 };
            assert_eq!(constant[r], free % m == 0, "m={m} r={r}");
            if constant[r] {
                assert_eq!(first[r], Some(0));
            }
            classes += 1;
        }
    }
    (classes, factorizations)
}

fn main() {
    let data = tuples();
    let mut semiprimes = 0;
    let mut split3 = 0;
    let mut split4 = 0;
    for p in (5..=LIMIT.isqrt()).filter(|&x| prime(x)) {
        for q in (p + 1..=LIMIT / p).filter(|&x| prime(x)) {
            let n = p * q;
            let z = data[n];
            let sigma = (p + 1) * (q + 1);
            let e = p % 3 == 1 && q % 3 == 1;
            let g = p % 4 == 1 && q % 4 == 1;
            assert_eq!(z.all, 8 * sigma);
            assert_eq!(z.gaussian, if g { 16 } else { 0 });
            assert_eq!(z.gaussian_union, 6 * z.gaussian);
            assert_eq!(z.eisenstein, if e { 8 } else { 0 });
            assert_eq!(z.eisenstein_union, 16 * z.eisenstein);
            assert_eq!(sigma % 3, usize::from(e));
            assert_eq!(sigma % 8, 4 * usize::from(g));
            for m in [3, 4, 12] {
                if p % m == q % m {
                    let r = p % m;
                    assert_eq!((r * (p + q)) % (m * m), (r * r + n) % (m * m));
                }
            }
            assert!(z.rotated_gaussian <= binary_count(25 * n, 1));
            assert!(z.rotated_eisenstein <= binary_count(25 * n, 3));
            split3 += usize::from(e);
            split4 += usize::from(g);
            semiprimes += 1;
        }
    }
    let (classes, pairs) = congruence_scan(384);
    println!("{semiprimes} distinct-prime semiprimes 5 <= p < q, p*q <= {LIMIT}");
    println!("split in Eisenstein ring: {split3}; split in Gaussian ring: {split4}");
    println!(
        "{classes} unit product classes and {pairs} ordered unit-pair observations, moduli 1..=384"
    );
}
