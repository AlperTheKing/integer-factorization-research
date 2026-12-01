// rustc -O rm_coverage.rs -o /tmp/rm_coverage && /tmp/rm_coverage
// Column counts concern prime-order local collisions with B1 = 47.
const B1: usize = 47;

fn gcd(mut a: usize, mut b: usize) -> usize {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn primes_through(limit: usize) -> Vec<usize> {
    let mut prime = vec![true; limit + 1];
    for p in 2..=limit.isqrt() {
        if prime[p] {
            for multiple in (p * p..=limit).step_by(p) {
                prime[multiple] = false;
            }
        }
    }
    (2..=limit).filter(|&p| prime[p]).collect()
}

fn wheel(k: usize) -> (usize, usize, Vec<usize>) {
    // phi(D) <= 4K and phi(D)^2 >= D/2 bound all eligible even strides.
    let limit = 32 * k * k;
    let mut phi: Vec<usize> = (0..=limit).collect();
    for p in 2..=limit {
        if phi[p] == p {
            for multiple in (p..=limit).step_by(p) {
                phi[multiple] -= phi[multiple] / p;
            }
        }
    }
    let mut best = (0, 0, 0);
    for d in (4..=limit).step_by(2) {
        let baby_count = phi[d] / 2;
        if baby_count >= 2 * k {
            continue;
        }
        let giants = 2 * k - baby_count;
        best = best.max((giants * d + d / 2, d, giants));
    }
    let (_, d, giants) = best;
    let babies = (1..d / 2).filter(|&j| gcd(j, d) == 1).collect();
    (d, giants, babies)
}

fn divides_endpoint_or_difference(r: usize, babies: &[usize], d: usize, g: usize) -> bool {
    if babies.iter().any(|&j| j % r == 0) {
        return true;
    }
    (1..=g).any(|m| {
        let giant = m * d;
        giant % r == 0
            || babies
                .iter()
                .any(|&j| (giant + j) % r == 0 || giant.abs_diff(j) % r == 0)
    })
}

fn main() {
    let roots: Vec<_> = (0usize..119).filter(|&a| a * a % 119 == 2).collect();
    assert_eq!(roots, [11, 45, 74, 108]);
    assert!(11 != 45 && (11 + 45) % 119 != 0);
    println!("K RM_guaranteed_split RM_all_split RM_extra_endpoint dense_limit dense_primes wheel_D babies giants pairs wheel_limit wheel_primes");
    for k in [16usize, 32, 64] {
        let (d, giants, wheel_babies) = wheel(k);
        assert_eq!(wheel_babies.len() + giants, 2 * k);
        let wheel_limit = giants * d + d / 2;
        let dense_limit = 2 * k * k + 2 * k;
        let dense_babies: Vec<_> = (1..=k).collect();
        for order in 1..=dense_limit {
            assert!(divides_endpoint_or_difference(
                order,
                &dense_babies,
                2 * k + 1,
                k
            ));
        }
        let primes = primes_through(wheel_limit);
        let mut guaranteed = 0;
        let mut all_split = 0;
        let mut extra_endpoints = 0;
        let mut dense_count = 0;
        let mut wheel_count = 0;
        for &r in primes.iter().filter(|&&r| r > B1) {
            let split = r % 8 == 1 || r % 8 == 7;
            let norm_hit = r <= 2 * k * k
                && (1..=k)
                    .any(|i| (1..=k).any(|j| j % r != 0 && (i * i).abs_diff(2 * j * j) % r == 0));
            if split && r < (k + 1).pow(2) {
                assert!(norm_hit);
                guaranteed += 1;
            }
            if norm_hit {
                assert!(split);
                all_split += 1;
            } else if r <= k {
                extra_endpoints += 1;
            }
            if r <= dense_limit {
                assert!(divides_endpoint_or_difference(
                    r,
                    &dense_babies,
                    2 * k + 1,
                    k
                ));
                dense_count += 1;
            }
            assert!(divides_endpoint_or_difference(r, &wheel_babies, d, giants));
            wheel_count += 1;
        }
        println!("{k} {guaranteed} {all_split} {extra_endpoints} {dense_limit} {dense_count} {d} {} {giants} {} {wheel_limit} {wheel_count}",
            wheel_babies.len(), giants * wheel_babies.len());
    }
}
