// All labels are distinct and sorted. A saturated chunk therefore has a
// factor in an individual nonzero difference. Coordinates bound the replay.
fn chunk_gcd(
    m: Montgomery,
    acc: &[u64; 4],
    xs: &[u64],
    start: (usize, usize),
    end: (usize, usize),
) -> Option<u64> {
    let g = gcd(m.n, m.mul(m.mul(acc[0], acc[1]), m.mul(acc[2], acc[3])));
    if g < m.n {
        return (g > 1).then_some(g);
    }
    for i in start.0..=end.0 {
        let first = if i == start.0 { start.1 } else { 0 };
        let last = if i == end.0 { end.1 } else { i };
        for &y in &xs[first..last] {
            let d = gcd(m.n, xs[i] - y);
            if d > 1 {
                return Some(d);
            }
        }
    }
    unreachable!("saturated chunk of distinct labels")
}
fn blocked_direct(m: Montgomery, xs: &[u64]) -> Option<u64> {
    if xs.len() < 2 {
        return None;
    }
    let mut start = (1, 0);
    let mut acc = [m.one; 4];
    let mut used = 0;
    for (i, &x) in xs.iter().enumerate().skip(1) {
        let mut j = 0;
        while j < i {
            let end = i.min(j + 256 - used);
            let mut group = xs[j..end].chunks_exact(4);
            for a in &mut group {
                acc[0] = m.mul(acc[0], x - a[0]);
                acc[1] = m.mul(acc[1], x - a[1]);
                acc[2] = m.mul(acc[2], x - a[2]);
                acc[3] = m.mul(acc[3], x - a[3]);
            }
            for (a, &v) in acc.iter_mut().zip(group.remainder()) {
                *a = m.mul(*a, x - v);
            }
            used += end - j;
            j = end;
            if used == 256 {
                if let Some(d) = chunk_gcd(m, &acc, xs, start, (i, j)) {
                    return Some(d);
                }
                start = (i, j);
                used = 0;
                acc = [m.one; 4];
            }
        }
    }
    if used == 0 {
        return None;
    }
    chunk_gcd(m, &acc, xs, start, (xs.len() - 1, xs.len() - 1))
}
