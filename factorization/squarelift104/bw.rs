//! Match the two extractions on one supplied positive-square dependency.
//! Input is an ID, a decimal odd squarefree N, then decimal X:y pairs.
mod bw_int;
use bw_int::Int;
use std::io::{self, BufRead};

const LIMIT: usize = 65536;

fn canonical(residue: &Int, modulus: &Int, root: &Int) -> Int {
    let high = if modulus > root { modulus } else { root };
    high.sub(&high.sub(residue).rem(&modulus.scale(2)))
}
fn reduced(b: &Int, c: &Int, root: &Int) -> bool {
    let twice = c.abs().scale(2);
    *b > Int::zero() && b <= root && *root < b.add(&twice) && twice <= b.add(root)
}

fn ambiguity(n: &Int, delta: &Int, r: &Int, residue: &Int) -> (i128, usize, usize, bool, i128) {
    let floor = delta.sqrt();
    let mut b = canonical(residue, r, &floor);
    let mut c = b.mul(&b).sub(delta).div(&r.scale(4));
    let mut reductions = 0;
    while !reduced(&b, &c, &floor) {
        if reductions == LIMIT {
            return (0, reductions, 0, false, 0);
        }
        b = canonical(&Int::zero().sub(&b), &c.abs(), &floor);
        c = b.mul(&b).sub(delta).div(&c.scale(4));
        reductions += 1;
    }
    let (mut mid, mut end) = (b.small(), c.small());
    let (d, t, n) = (delta.small(), floor.small(), n.small());
    for step in 1..=LIMIT {
        let next = t - (t + mid).rem_euclid(2 * end.abs());
        if next == mid {
            let proper = |g: i128| if g > 1 && g < n { g.min(n / g) } else { 0 };
            let endpoint = proper(gcd(n, end.abs()));
            let trace_factor = proper(gcd(n, if mid % 2 == 0 { mid / 2 } else { mid }));
            return (endpoint.max(trace_factor), reductions, step, true, endpoint);
        }
        (mid, end) = (next, (next * next - d) / (4 * end));
    }
    (0, reductions, LIMIT, false, 0)
}
fn gcd(mut a: i128, mut b: i128) -> i128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a.abs()
}

fn process(line: &str) {
    let mut fields = line.split_whitespace();
    let name = fields.next().expect("missing case ID");
    let nn = fields.next().unwrap().parse::<i128>().unwrap();
    assert!(nn > 1 && nn < (1i128 << 104) && nn % 2 == 1 && nn.isqrt().pow(2) != nn);
    let n = Int::read(&nn.to_string());
    let trace = nn % 4 == 1;
    let (tr, c0, delta) = if trace {
        (
            Int::read("1"),
            Int::read(&((1 - nn) / 4).to_string()),
            Int::read(&nn.to_string()),
        )
    } else {
        (Int::zero(), Int::read(&(-nn).to_string()), n.scale(4))
    };
    let one = Int::read("1");
    let (mut a, mut b) = (Int::read("1"), Int::zero());
    let (mut xs, mut norms, mut content) = (Int::read("1"), Int::read("1"), Int::read("1"));
    let mut rows = 0;
    for term in fields {
        let (xx, yy) = term.split_once(':').unwrap();
        let (x, y) = (Int::read(xx), Int::read(yy));
        xs = xs.mul(&x).rem(&n);
        norms = norms.mul(&x.mul(&x).sub(&n.mul(&y.mul(&y))));
        let (u, v) = if trace {
            (x.sub(&y), y.scale(2))
        } else {
            (x, y)
        };
        let bv = b.mul(&v);
        let next_a = a.mul(&u).sub(&c0.mul(&bv));
        let next_b = a.mul(&v).add(&b.mul(&u)).add(&tr.mul(&bv));
        let common = next_a.gcd(&next_b);
        a = next_a.div(&common);
        b = next_b.div(&common);
        content = content.mul(&common);
        rows += 1;
    }
    assert!(rows > 0 && norms > Int::zero());
    let y = norms.sqrt();
    assert!(y.mul(&y) == norms);
    let minus = xs.sub(&y).gcd(&n).small();
    let plus = xs.add(&y).gcd(&n).small();
    let qs = [minus, plus]
        .into_iter()
        .filter(|d| *d > 1 && *d < nn)
        .min()
        .unwrap_or(0);
    // All tested relations are units at the ramified primes above N.
    assert!(xs.gcd(&n) == one && content.gcd(&n) == one);
    let r = y.div(&content);
    let check = a.mul(&a).add(&tr.mul(&a.mul(&b))).add(&c0.mul(&b.mul(&b)));
    assert!(check == r.mul(&r));
    // gcd(a,b)=1 and Norm(a+bw)=r^2 imply gcd(b,r)=1. For r=1
    // the root ideal is the unit ideal, so its middle residue is tr modulo 2.
    let t = if r == one {
        Int::zero()
    } else {
        a.mul(&b.inverse(&r)).rem(&r)
    };
    let middle = t.scale(2).add(&tr);
    let (bw, reduce, walk, done, endpoint) = ambiguity(&n, &delta, &r, &middle);
    println!(
        "{name}\t{nn}\t{rows}\t{qs}\t{bw}\t{reduce}\t{walk}\t{}\t{endpoint}",
        u8::from(done)
    );
}
fn main() {
    println!("id\tn\trows\tqs\tbw\treductions\twalk\tcompleted\tendpoint");
    for line in io::stdin().lock().lines() {
        let line = line.expect("unable to read dependency");
        if !line.trim().is_empty() {
            process(&line)
        }
    }
}
