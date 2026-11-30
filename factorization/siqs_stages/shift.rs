#![no_std]

const LIMIT: i64 = 64;
const SIZE: usize = 129;

#[repr(C)]
pub struct ShiftCounts {
    total: u64,
    forward: [u64; SIZE],
    reverse: [u64; SIZE],
}

fn hits(end: i64, root: i64, p: i64) -> u64 {
    if end <= root { 0 } else { (1 + (end - 1 - root) / p) as u64 }
}

fn count_class(table: &mut [u64; SIZE], phase: i64, reverse: bool,
               w: i64, consumed: i64, a: i64, b: i64, p: i64) {
    let mut shift = -LIMIT + (phase + LIMIT).rem_euclid(p);
    while shift <= LIMIT {
        let delta = if reverse { -shift } else { shift };
        let low = 0.max(-delta);
        let high = consumed.min(w-delta);
        if low < high {
            if let Some(total) = table.get_mut((shift+LIMIT) as usize) {
                *total += hits(high,a,p)-hits(low,a,p) + hits(high,b,p)-hits(low,b,p);
            }
        }
        shift += p;
    }
}

// a and b are the roots on the positive side of one actual polynomial.
// The caller covers precisely the active odd primes, once each.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn shift_add(counts: &mut ShiftCounts, width: u32, consumed: u32,
                                    prime: u32, first: u32, second: u32) -> bool {
    if prime < 3 || prime % 2 == 0 || first>=prime || second>=prime || consumed>width {
        return false;
    }
    let (p, w, reached) = (i64::from(prime),i64::from(width),i64::from(consumed));
    let (a,b)=(i64::from(first),i64::from(second));
    let (na,nb)=(p-1-a,p-1-b);
    counts.total+=hits(reached,na,p)+hits(reached,nb,p);
    count_class(&mut counts.forward,1+a+b,false,w,reached,na,nb,p);
    count_class(&mut counts.reverse,-w,true,w,reached,na,nb,p);
    true
}
