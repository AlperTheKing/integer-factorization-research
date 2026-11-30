/// Twelve public, spread-out basis primes. Each group product fits in a u64.
/// These arithmetic constants are identical for every input.
const PROBES: [[u64;6];2] = [[19,71,137,211,283,367],[449,541,617,709,811,929]];

const fn probes() -> [(u64,[(u64,u64);6]);2] {
    let mut result = [(1,[(0,0);6]);2];
    let mut row = 0;
    while row < 2 {
        let mut j = 0;
        while j < 6 {
            let p = PROBES[row][j];
            let mut inverse = 1u64;
            let mut k = 0;
            while k < 6 {
                inverse = inverse.wrapping_mul(2u64.wrapping_sub(p.wrapping_mul(inverse)));
                k += 1;
            }
            result[row].0 *= p;
            result[row].1[j] = (inverse, u64::MAX/p);
            j += 1;
        }
        row += 1;
    }
    result
}

const ROUTE_PROBES: [(u64,[(u64,u64);6]);2] = probes();

fn route_certified(n: &Mpz) -> bool {
    let bits=nbits(n);
    if bits <= 512 { return true; }
    if bits > 2048 { return false; }
    let mut hits = 0;
    for (modulus, tests) in ROUTE_PROBES {
        let residue = unsafe { __gmpz_fdiv_ui(n, modulus) };
        for (inverse, limit) in tests {
            hits += u32::from(residue.wrapping_mul(inverse)<=limit);
        }
    }
    hits >= 3
}
