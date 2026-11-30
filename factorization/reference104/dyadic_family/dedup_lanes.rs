#[derive(Clone, Copy)]
struct Lane {
    start: i64,
    stride: i64,
    len: usize,
}

// Jobs are ordered by a unimodal function of the exponent. At each step
// their exponent set is contiguous, so exactly one neighboring level matters.
fn lane_plan(
    mut jobs: Jobs,
    n: u128,
    k: u64,
    half: usize,
    cap: usize,
    refill: bool,
) -> Vec<(Job, Lane, bool)> {
    let mut out = Vec::new();
    let w = half as i64;
    assert_eq!(w % 2, 0);
    let mut lowest: Option<Job> = None;
    let mut highest = 0;
    let mut saved = 0;
    for _ in 0..cap {
        let Some(job) = jobs.next() else {
            break;
        };
        if let Some(ref low) = lowest {
            saved += half;
            if job.a < low.a {
                assert_eq!(job.a * 2, low.a);
                let parity = (1 - job.c.rem_euclid(2)) as i64;
                lowest = Some(job.clone());
                out.push((
                    job,
                    Lane {
                        start: -w + parity,
                        stride: 2,
                        len: half,
                    },
                    true,
                ));
            } else {
                assert_eq!(job.a, 2 * highest);
                highest = job.a;
                out.push((
                    job.clone(),
                    Lane {
                        start: -w,
                        stride: 1,
                        len: half / 2,
                    },
                    true,
                ));
                out.push((
                    job,
                    Lane {
                        start: w / 2,
                        stride: 1,
                        len: half / 2,
                    },
                    false,
                ));
            }
        } else {
            highest = job.a;
            lowest = Some(job.clone());
            out.push((
                job,
                Lane {
                    start: -w,
                    stride: 1,
                    len: 2 * half,
                },
                true,
            ));
        }
    }
    if refill && saved > 0 {
        let j = lowest.unwrap();
        let radius = ((n as f64) * (k as f64)).sqrt();
        let left = ((-radius - j.b as f64) / (2. * j.a as f64)).round() as i64;
        let right = ((radius - j.b as f64) / (2. * j.a as f64)).round() as i64;
        let parity = (1 - j.c.rem_euclid(2)) as i64;
        let count = saved / 2;
        let span = count as i64 - 1;
        let last = (left + span).min(-w - 1);
        let last = last - (last - parity).rem_euclid(2);
        let first = (right - span).max(w);
        let first = first + (parity - first).rem_euclid(2);
        out.push((
            j.clone(),
            Lane {
                start: last - 2 * span,
                stride: 2,
                len: count,
            },
            false,
        ));
        out.push((
            j,
            Lane {
                start: first,
                stride: 2,
                len: count,
            },
            false,
        ));
    }
    out
}
fn mark(scores: &mut [u16], lane: Lane, r: u64, p: u64, weight: u16) {
    // p is an odd prime power. Reduction maps the full root line to this
    // packed sublane, before any marking or polynomial evaluation takes place.
    let mut offset = (r as i64 - lane.start).rem_euclid(p as i64) as u64;
    if lane.stride == 2 {
        offset = (offset + (offset & 1) * p) / 2;
    }
    for i in (offset as usize..scores.len()).step_by(p as usize) {
        scores[i] += weight;
    }
}
