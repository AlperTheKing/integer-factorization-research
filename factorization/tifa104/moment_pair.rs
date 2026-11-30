//! Scalar finite-base comparator for the two best ordinary KS scores.
#![no_std]

include!(concat!(env!("PAIR_TABLE_DIR"), "/pair_tables.rs"));

#[derive(Clone, Copy)]
struct Moment {
    mask: u64,
    score: f64,
    slots: u32,
}

impl Moment {
    fn new(k: u32, residue: u32, size: u32) -> Self {
        let index = (k / 2) as usize;
        Self {
            mask: 1 << index,
            score: PENALTY.get(index).copied().unwrap_or(0.0) + TWO[((residue * k % 8) / 2) as usize],
            slots: size - 1,
        }
    }

    #[inline(always)]
    fn absorb(&mut self, split: u64, zero: u64, sw: f64, rw: f64) {
        if self.slots > 0 && (split | zero) & self.mask != 0 {
            self.slots -= 1;
            self.score += if zero & self.mask == 0 { sw } else { rw };
        }
    }
}

#[inline]
fn tail_character(idx: usize, p: u32, limbs: &[u64; 4]) -> i8 {
    let Some(&(reciprocal, r1, r2, r3, offset)) = TAIL.get(idx) else { return 0 };
    let wide = limbs[0] + limbs[1] * u64::from(r1) + limbs[2] * u64::from(r2)
        + limbs[3] * u64::from(r3);
    let q = ((u128::from(wide) * u128::from(reciprocal)) >> 64) as u64;
    let mut rem = wide - q * u64::from(p);
    if rem >= u64::from(p) {
        rem -= u64::from(p);
    }
    if rem == 0 {
        0
    } else {
        let bit = offset as usize + rem as usize;
        match QR.get(bit / 64) {
            Some(&word) if word & (1 << (bit % 64)) != 0 => 1,
            Some(_) => -1,
            None => 0,
        }
    }
}

/// Returns 0 on incomplete or ineligible input, 1 for the KS leader, 2 for the runner.
/// The native caller supplies at least `known` signed characters for this odd n.
/// The first character is unused. `scores` points to two writable doubles.
#[no_mangle]
pub unsafe extern "C" fn tifa_moment_pair(
    lo: u64, hi: u64, size: u32, known: u32, chars: *const i8,
    first: u32, second: u32, scores: *mut f64,
) -> u32 {
    if size < 2 || known != 300 || lo & 1 == 0 || [first, second].iter().any(
        |&k| k == 0 || k > 97 || k & 1 == 0) {
        return 0;
    }
    let residue = (lo & 7) as u32;
    let mut a = Moment::new(first, residue, size);
    let mut b = Moment::new(second, residue, size);
    let limbs = [u64::from(lo as u32), lo >> 32, u64::from(hi as u32), hi >> 32];
    for (idx, &(p, positive, zero, sw, rw)) in ODD.iter().enumerate() {
        let character = if idx + 1 < known as usize {
            *chars.add(idx + 1)
        } else {
            tail_character(idx + 1 - known as usize, p, &limbs)
        };
        if character == 0 {
            return 0;
        }
        let split = if character == 1 { positive } else { !(positive | zero) };
        a.absorb(split, zero, sw, rw);
        b.absorb(split, zero, sw, rw);
        if a.slots == 0 && b.slots == 0 {
            *scores = a.score;
            *scores.add(1) = b.score;
            return if b.score > a.score || (b.score == a.score && second < first) { 2 } else { 1 };
        }
    }
    0
}
