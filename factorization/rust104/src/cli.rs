use super::{prime, reference};
#[cfg(not(a4pair_native))]
use std::{env, process::Command};

#[derive(Clone, Copy)]
enum A4Verdict {
    Composite,
    Prime,
    Probable,
}

impl A4Verdict {
    fn exact_for(self, n: u64) -> bool {
        match self {
            Self::Composite => false,
            Self::Prime => true,
            Self::Probable => prime(n),
        }
    }
}

#[cfg(any(test, not(a4pair_native)))]
fn exact_word_verdict(verdict: &str, factor: u64) -> Result<bool, String> {
    let decision = match verdict {
        "prime" => A4Verdict::Prime,
        "composite" => A4Verdict::Composite,
        _ => {
            let exponent = verdict
                .strip_prefix("probable-prime error<=2^-")
                .and_then(|s| s.parse::<u32>().ok());
            if exponent.is_some_and(|k| k >= 128) {
                A4Verdict::Probable
            } else {
                return Err(format!("unexpected A4 v2 verdict: {verdict:?}"));
            }
        }
    };
    Ok(decision.exact_for(factor))
}

#[cfg(not(a4pair_native))]
fn a4_pair(a: u64, b: u64) -> Result<bool, String> {
    let binary = env::var_os("A4V2_BIN").unwrap_or_else(|| "a4v2".into());
    let result = Command::new(binary)
        .args(["-P", "-k", "128"])
        .args([a.to_string(), b.to_string()])
        .output()
        .map_err(|e| {
            format!("could not start A4 v2 (set A4V2_BIN or install a4v2 on PATH): {e}")
        })?;
    if !result.status.success() {
        return Err(format!(
            "A4 v2 exited with {}: {}",
            result.status,
            String::from_utf8_lossy(&result.stderr).trim()
        ));
    }
    let text = std::str::from_utf8(&result.stdout).map_err(|_| "invalid A4 v2 output")?;
    let mut lines = text.lines();
    match (lines.next(), lines.next(), lines.next()) {
        (Some(left), Some(right), None) => {
            let left_ok = exact_word_verdict(left, a)?;
            let right_ok = exact_word_verdict(right, b)?;
            Ok(left_ok && right_ok)
        }
        _ => Err("expected one A4 v2 verdict for each of the two factors".into()),
    }
}

#[cfg(a4pair_native)]
mod native {
    use super::A4Verdict;

    #[allow(unsafe_code)]
    fn raw_verdict(n: u64) -> std::ffi::c_int {
        unsafe extern "C" {
            fn a4pair_verdict(hi: u64, lo: u64) -> std::ffi::c_int;
        }
        // The pinned C bridge accepts every pair of 64-bit unsigned words,
        // owns all its GMP temporaries and exposes no pointers to Rust.
        unsafe { a4pair_verdict(0, n) }
    }

    pub(super) fn verdict(n: u64) -> Result<A4Verdict, String> {
        match raw_verdict(n) {
            0 => Ok(A4Verdict::Composite),
            1 => Ok(A4Verdict::Prime),
            2 => Ok(A4Verdict::Probable),
            status => Err(format!("unexpected A4 v2 library status {status}")),
        }
    }
}

#[cfg(a4pair_native)]
fn a4_pair(a: u64, b: u64) -> Result<bool, String> {
    let left = native::verdict(a)?;
    let right = native::verdict(b)?;
    Ok(left.exact_for(a) && right.exact_for(b))
}

pub(super) fn split(args: impl Iterator<Item = String>) -> Result<(u64, u64), String> {
    split_with(args, a4_pair)
}

fn split_with(
    mut args: impl Iterator<Item = String>,
    verify: impl FnOnce(u64, u64) -> Result<bool, String>,
) -> Result<(u64, u64), String> {
    let help = "usage: factor104 split <decimal semiprime below 2^104> [workers 1..32]";
    let n = args.next().ok_or(help)?.parse::<u128>().map_err(|_| help)?;
    let workers = args
        .next()
        .map_or(Ok(1), |s| s.parse::<usize>())
        .map_err(|_| help)?;
    if args.next().is_some() || !(1..=32).contains(&workers) {
        return Err(help.into());
    }
    if !(4..1u128 << 104).contains(&n) {
        return Err("supported input range is 4 <= N < 2^104".into());
    }
    if let Ok(word) = u64::try_from(n) {
        if prime(word) {
            return Err(format!("{n} is prime"));
        }
    }
    let d = if workers == 1 {
        reference::split(n)
    } else {
        reference::split_parallel(n, workers)
    }
    .ok_or("no proper divisor within the bounded MPQS search")?;
    if d <= 1 || d >= n || n % d != 0 {
        return Err("invalid divisor returned by MPQS".into());
    }
    let (a, b) = (u64::try_from(d), u64::try_from(n / d));
    if let (Ok(a), Ok(b)) = (a, b) {
        if u128::from(a) * u128::from(b) == n && verify(a, b)? {
            return Ok((a.min(b), a.max(b)));
        }
    }
    Err("the split contains a composite or a factor above 64 bits".into())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn decimal_command() {
        let arguments = |s: &str| {
            s.split_whitespace()
                .map(str::to_owned)
                .collect::<Vec<_>>()
                .into_iter()
        };
        for t in ["3215464890731209977989", "3215464890731209977989 4"] {
            assert_eq!(
                split_with(arguments(t), |a, b| Ok(prime(a) && prime(b))).unwrap(),
                (55_686_534_509, 57_742_233_721)
            );
        }
        assert_eq!(
            split_with(arguments("49"), |a, b| Ok(a == 7 && b == 7)).unwrap(),
            (7, 7)
        );
        for t in [
            "",
            "hello",
            "0",
            "1",
            "3",
            "13",
            "45",
            "77 0",
            "77 33",
            "77 2 extra",
            "20282409603651670423947251286016",
        ] {
            assert!(split_with(arguments(t), |a, b| Ok(prime(a) && prime(b))).is_err());
        }
    }

    #[test]
    fn a4_word_verdicts() {
        assert_eq!(exact_word_verdict("prime", 7), Ok(true));
        assert_eq!(exact_word_verdict("composite", 91), Ok(false));
        assert_eq!(
            exact_word_verdict("probable-prime error<=2^-128", 101),
            Ok(true)
        );
        assert_eq!(
            exact_word_verdict("probable-prime error<=2^-130", 91),
            Ok(false)
        );
        for text in ["probable-prime error<=2^-127", "probable-prime", "error"] {
            assert!(exact_word_verdict(text, 101).is_err());
        }
    }
}
