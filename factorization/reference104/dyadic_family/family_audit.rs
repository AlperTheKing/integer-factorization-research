// Compiled inside the factoring module exclusively by family_check.py.
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let kind = family(&args[1]).unwrap();
    for line in io::stdin().lock().lines() {
        let n = input(&line.unwrap()).unwrap();
        let k = (n % 8) as u64;
        let half = 257;
        let fb: Vec<Base> = primes()
            .iter()
            .filter_map(|&p| {
                let z = (n % u128::from(p)) as u64 * (k % p) % p;
                root(z, p).map(|r| Base::new(p, r))
            })
            .take(80)
            .collect();
        let mut jobs = Jobs::new(n, k, half, &fb, kind);
        let mut scores = vec![0; 2 * half];
        let mut inverses = Vec::new();
        let mut old = 0;
        print!("N {n:x} {k}");
        for p in &fb {
            print!(" {} {} {}", p.p, p.r, p.weight);
        }
        println!();
        for t in 0..12 {
            let Some(job) = jobs.next() else {
                break;
            };
            paint(&mut scores, half, &job, &fb, &mut inverses, &mut old);
            print!("P {} {} {} {}", job.a, job.b, job.c, job.scale);
            for &i in &job.odd {
                print!(" {}", if i == 1 { 2 } else { fb[i - 2].p });
            }
            println!();
            for index in (t % 11..scores.len()).step_by(31) {
                let x = index as i128 - half as i128;
                println!("X {x} {}", scores[index]);
            }
        }
        // Full-width operands and products are checked externally with Python integers.
        let mut a = n / 2 + 1;
        for _ in 0..8 {
            let b = n - 1 - a / 2;
            println!("M {a} {b} {}", product(a, b, n));
            a = add_mod(a, b, n);
        }
    }
}
