use super::{prime, reference};

pub(super) fn split(mut args: impl Iterator<Item = String>) -> Result<(u64, u64), String> {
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
        if prime(a) && prime(b) && u128::from(a) * u128::from(b) == n {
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
                split(arguments(t)).unwrap(),
                (55_686_534_509, 57_742_233_721)
            );
        }
        assert_eq!(split(arguments("49")).unwrap(), (7, 7));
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
            assert!(split(arguments(t)).is_err());
        }
    }
}
