//! Exact divisor proposals from word-sized Carmichael moduli.
use std::ffi::{c_int, c_ulong};
use std::sync::OnceLock;

#[cfg(residue_image)]
mod residue_image;

#[repr(C)]
pub struct Mpz {
    alloc: c_int,
    size: c_int,
    limbs: *mut c_ulong,
}
#[link(name = "gmp")]
unsafe extern "C" {
    fn __gmpz_set_ui(out: *mut Mpz, n: c_ulong);
    fn __gmpz_fdiv_ui(n: *const Mpz, modulus: c_ulong) -> c_ulong;
    fn __gmpz_divisible_ui_p(n: *const Mpz, divisor: c_ulong) -> c_int;
    #[cfg(residue_image)]
    fn __gmpz_sizeinbase(n: *const Mpz, base: c_int) -> usize;
}

const DEGREE: u32 = 128;
pub(crate) const SMALL_MAX: u64 = (1 << 20) - 1;
const SOURCE_LIMIT: usize = 256;

#[derive(Clone, Copy)]
struct Rule {
    modulus: u64,
    power: u32,
    source: usize,
}

struct Plan {
    rules: Vec<Rule>,
    sources: Vec<u64>,
}

static DIRECT: OnceLock<Plan> = OnceLock::new();
static BOTH: OnceLock<Plan> = OnceLock::new();

fn prime(n: u32) -> bool {
    let mut q = 2;
    while q <= n / q {
        if n % q == 0 {
            return false;
        }
        q += 1;
    }
    n >= 2
}

/// Each chosen prime power has Carmichael exponent dividing d. Their
/// product has this property as well. The word limit changes only coverage.
fn universal_word(d: u32) -> u64 {
    let mut powers = Vec::new();
    for p in 2..=d + 1 {
        if d % (p - 1) != 0 || !prime(p) {
            continue;
        }
        let mut m = p as u64;
        if p == 2 && d % 2 == 0 {
            m *= 2;
        }
        let mut e = d;
        while e % p == 0 {
            m *= p as u64;
            e /= p;
        }
        powers.push(m);
    }
    powers.sort_unstable_by(|a, b| b.cmp(a));
    let mut product = 1u64;
    for m in powers {
        if let Some(n) = product.checked_mul(m) {
            product = n;
        }
    }
    product
}

impl Plan {
    fn build(max_power: u32) -> Self {
        let mut raw = Vec::new();
        for t in 1..=max_power {
            for k in 2..=DEGREE {
                let m = universal_word(t * k);
                // s >= 2 and recovery needs s^t strictly below the modulus.
                if m > 1u64 << t {
                    raw.push((m, t));
                }
            }
        }
        raw.sort_unstable();
        raw.dedup();
        let mut maximum: Vec<u64> = raw.iter().map(|&(m, _)| m).collect();
        maximum.dedup();
        maximum.sort_unstable_by(|a, b| b.cmp(a));
        let mut sources = Vec::new();
        for m in maximum {
            if !sources.iter().any(|&s| s % m == 0) {
                sources.push(m);
            }
        }
        assert!(sources.len() <= SOURCE_LIMIT);
        // Rank by maximum covered multiplier, then modulus. With the same
        // multiplier ceiling, large moduli impose a sparser exact check.
        raw.sort_unstable_by_key(|&(m, t)| {
            let reach = if t == 1 { m - 1 } else { (m - 1).isqrt() };
            (
                std::cmp::Reverse(reach.min(SMALL_MAX)),
                std::cmp::Reverse(m),
                t,
            )
        });
        let rules = raw
            .into_iter()
            .map(|(modulus, power)| {
                let source = sources.iter().position(|s| s % modulus == 0).unwrap();
                Rule {
                    modulus,
                    power,
                    source,
                }
            })
            .collect();
        Self { rules, sources }
    }

    fn bytes(&self) -> usize {
        std::mem::size_of::<Self>()
            + self.rules.capacity() * std::mem::size_of::<Rule>()
            + self.sources.capacity() * std::mem::size_of::<u64>()
    }

    unsafe fn find(&self, n: *const Mpz) -> Option<u64> {
        let mut remainders = [u64::MAX; SOURCE_LIMIT];
        let mut tried = [0u64; 64];
        for rule in &self.rules {
            let source = self.sources[rule.source];
            let rem = &mut remainders[rule.source];
            if *rem == u64::MAX {
                *rem = remainder(n, source);
            }
            let r = if source == rule.modulus {
                *rem
            } else {
                *rem % rule.modulus
            };
            let candidate = if rule.power == 1 {
                r
            } else {
                let square = if let Some(sq) = r.checked_mul(r) {
                    sq % rule.modulus
                } else {
                    (r as u128 * r as u128 % rule.modulus as u128) as u64
                };
                if square > SMALL_MAX * SMALL_MAX {
                    continue;
                }
                if !matches!(square & 15, 0 | 1 | 4 | 9) {
                    continue;
                }
                let root = square.isqrt();
                if root * root != square {
                    continue;
                }
                root
            };
            if !(2..=SMALL_MAX).contains(&candidate) {
                continue;
            }
            let i = (candidate as usize) & (tried.len() - 1);
            if tried[i] == candidate {
                continue;
            }
            tried[i] = candidate;
            if exact_candidate(n, candidate) {
                return Some(candidate);
            }
        }
        None
    }
}

unsafe fn remainder(n: *const Mpz, m: u64) -> u64 {
    if (*n).size == 1 {
        *(*n).limbs % m
    } else {
        __gmpz_fdiv_ui(n, m)
    }
}

unsafe fn exact_candidate(n: *const Mpz, r: u64) -> bool {
    if !(2..=SMALL_MAX).contains(&r) {
        return false;
    }
    if (*n).size == 1 {
        let value = *(*n).limbs;
        r < value && value % r == 0
    } else {
        __gmpz_divisible_ui_p(n, r) != 0
    }
}

fn plan(mode: u32) -> Option<&'static Plan> {
    match mode {
        0 => Some(DIRECT.get_or_init(|| Plan::build(1))),
        1 => Some(BOTH.get_or_init(|| Plan::build(2))),
        #[cfg(residue_image)]
        2 => Some(BOTH.get_or_init(|| Plan::build(2))),
        _ => None,
    }
}

#[no_mangle]
pub extern "C" fn pp_hidden_init_mode(mode: u32) -> c_int {
    if plan(mode).is_none() {
        return -1;
    }
    #[cfg(residue_image)]
    if mode == 2 {
        residue_image::prepare();
    }
    1
}
#[no_mangle]
pub extern "C" fn pp_hidden_init() -> c_int {
    pp_hidden_init_mode(0);
    pp_hidden_init_mode(1);
    #[cfg(residue_image)]
    pp_hidden_init_mode(2);
    1
}
#[no_mangle]
pub extern "C" fn pp_hidden_bytes_mode(mode: u32) -> usize {
    let Some(p) = plan(mode) else {
        return 0;
    };
    #[cfg(residue_image)]
    if mode == 2 {
        return p.bytes() + residue_image::prepare();
    }
    p.bytes()
}
#[no_mangle]
pub extern "C" fn pp_hidden_bytes() -> usize {
    let total = pp_hidden_bytes_mode(0) + pp_hidden_bytes_mode(1);
    #[cfg(residue_image)]
    return total + residue_image::prepare();
    #[cfg(not(residue_image))]
    total
}

/// Returns 1 after writing a proper divisor, 0 for a miss and -1 on invalid arguments.
#[no_mangle]
pub unsafe extern "C" fn pp_hidden(divisor: *mut Mpz, n: *const Mpz, mode: u32) -> c_int {
    if divisor.is_null() || n.is_null() || (*n).size <= 0 {
        return -1;
    }
    let Some(p) = plan(mode) else {
        return -1;
    };
    let mut found = p.find(n);
    #[cfg(residue_image)]
    if found.is_none() && mode == 2 {
        found = residue_image::search(
            __gmpz_sizeinbase(n, 2),
            |m| remainder(n, m),
            |s, _k| exact_candidate(n, s),
        )
        .map(|(s, _k)| s);
    }
    if let Some(r) = found {
        __gmpz_set_ui(divisor, r);
        1
    } else {
        0
    }
}

/// Introspection of the degree-derived rules and their shared full-word reductions.
#[no_mangle]
pub extern "C" fn pp_hidden_count(mode: u32, sources: bool) -> usize {
    let Some(p) = plan(mode) else {
        return 0;
    };
    if sources {
        p.sources.len()
    } else {
        p.rules.len()
    }
}
#[no_mangle]
pub unsafe extern "C" fn pp_hidden_rule(
    mode: u32,
    i: usize,
    m: *mut u64,
    t: *mut u32,
    source: *mut u64,
) -> c_int {
    if m.is_null() || t.is_null() || source.is_null() {
        return -1;
    }
    let Some(p) = plan(mode) else {
        return -1;
    };
    let Some(rule) = p.rules.get(i) else {
        return -1;
    };
    *m = rule.modulus;
    *t = rule.power;
    *source = p.sources[rule.source];
    1
}
