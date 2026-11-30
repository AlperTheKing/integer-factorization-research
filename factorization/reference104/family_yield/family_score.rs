//! Compare guarded SIQS A-family proposals before the winning family is installed.

fn x_log_abs(x: f64) -> f64 {
    if x == 0.0 { 0.0 } else { x * x.abs().ln() }
}

fn centered_log_norm(t: f64) -> f64 {
    (x_log_abs(1.0 + t) - x_log_abs(1.0 - t)) / t - 2.0 - t.ln()
}

fn score(primes: &[u32], a_over_target: f64, use_local: bool) -> f64 {
    if !use_local {
        return a_over_target.ln().abs();
    }
    let t = std::f64::consts::SQRT_2 * a_over_target;
    let penalty: f64 = primes.iter().map(|&p| (p as f64).ln() / f64::from(p - 1)).sum();
    centered_log_norm(t) + penalty
}

/// The C caller supplies q distinct, eligible odd primes and a positive
/// coefficient ratio within the existing native guard. Lower scores win.
#[no_mangle]
pub unsafe extern "C" fn choose_family_score(primes: *const u32, q: u32,
                                            ratio: f64, local: u32) -> f64 {
    let primes = unsafe { std::slice::from_raw_parts(primes, q as usize) };
    score(primes, ratio, local != 0)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn integral_agrees_with_midpoint_quadrature() {
        let steps = 50_000;
        for t in [0.83, 1.0, 1.3, 1.4142, 1.5434, 1.9] {
            let sum: f64 = (0..steps).map(|i| {
                let x = (f64::from(i) + 0.5) / f64::from(steps);
                (t*x*x - 1.0/t).abs().ln()
            }).sum();
            assert!((centered_log_norm(t) - sum / f64::from(steps)).abs() < 0.0002);
        }
    }

    #[test]
    fn loss_of_a_second_root_penalizes_smaller_primes() {
        assert!(score(&[3, 5], 1.0, true) > score(&[31, 53], 1.0, true));
        assert_eq!(score(&[3, 5], 1.0, false), score(&[31, 53], 1.0, false));
        assert!(score(&[], 1.09135, true) < score(&[], 1.0, true));
    }
}
