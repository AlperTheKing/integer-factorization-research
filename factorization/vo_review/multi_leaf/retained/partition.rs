// Partition a fixed fixture's proper divisors. Native VO supplies all sieve
// cuts and primality decisions. No factor labels enter these functions.
#[repr(C)]
#[derive(Clone, Copy, Default)]
pub struct Piece { lo: u64, hi: u64, prime: u64 }

extern "C" { fn fixture_native_prime(lo: u64, hi: u64) -> i32; }

impl Piece {
    fn new(n: u128) -> Self {
        let lo = n as u64;
        let hi = (n >> 64) as u64;
        Self { lo, hi, prime: (unsafe { fixture_native_prime(lo,hi) } != 0) as u64 }
    }
    fn value(self) -> u128 { ((self.hi as u128) << 64) | self.lo as u128 }
}

#[repr(C)]
pub struct Partition { pieces: [Piece; 64], count: usize }

fn gcd(mut a: u128, mut b: u128) -> u128 {
    while b != 0 { (a,b) = (b,a % b); }
    a
}

#[no_mangle]
pub unsafe extern "C" fn fixture_seed(state: &mut Partition, a: Piece, b: Piece) -> i32 {
    state.count = 2;
    state.pieces[0] = Piece::new(a.value());
    state.pieces[1] = Piece::new(b.value());
    (state.pieces[..2].iter().all(|p| p.prime != 0)) as i32
}

#[no_mangle]
pub unsafe extern "C" fn fixture_refine(state: &mut Partition, divisor: Piece) -> i32 {
    let initial = state.count;
    for i in 0..initial {
        if state.pieces[i].prime != 0 { continue; }
        let n = state.pieces[i].value();
        let g = gcd(n, divisor.value());
        if g != 1 && g != n {
            if state.count == state.pieces.len() { return -1; }
            state.pieces[i] = Piece::new(g);
            state.pieces[state.count] = Piece::new(n/g);
            state.count += 1;
        }
    }
    (state.pieces[..state.count].iter().all(|p| p.prime != 0)) as i32
}
