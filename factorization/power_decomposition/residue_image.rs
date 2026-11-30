//! Enumerate bounded cofactor residues in a coset of the small power image.
use std::sync::OnceLock;

struct Spec {
    degree: u32,
    bound: u32,
    powers: &'static [(u32, u32)], // (prime, prime power)
    filters: &'static [u32],
}

struct Filter {
    prime: u32,
    color: Vec<u16>,
    source: usize,
}

struct Wheel {
    spec: &'static Spec,
    modulus: u32,
    image: Vec<u32>,
    filters: Vec<Filter>,
    source: usize,
}

struct Plan {
    wheels: Vec<Wheel>,
    sources: Vec<u32>,
}

const MAX_SOURCES: usize = 256;
static IMAGE: OnceLock<Plan> = OnceLock::new();

fn gcd(mut a: u32, mut b: u32) -> u32 {
    while b != 0 {
        let r = a % b;
        a = b;
        b = r;
    }
    a
}

fn power_mod(base: u32, mut exponent: u32, modulus: u32) -> u32 {
    let m = u64::from(modulus);
    let mut b = u64::from(base) % m;
    let mut value = 1;
    while exponent > 0 {
        if exponent & 1 == 1 {
            value = value * b % m;
        }
        b = b * b % m;
        exponent >>= 1;
    }
    value as u32
}

fn source_index(sources: &mut Vec<u32>, m: u32) -> usize {
    if let Some(i) = sources.iter().position(|&p| p == m) {
        return i;
    }
    sources.push(m);
    sources.len() - 1
}

impl Plan {
    fn build() -> Self {
        let mut sources = Vec::new();
        let mut wheels = Vec::with_capacity(PLANS.len());
        for spec in PLANS {
            let mut m: u32 = 1;
            let mut image = vec![0];
            for &(p, pp) in spec.powers {
                let mut local: Vec<u32> = (1..pp)
                    .filter(|i| i % p != 0)
                    .map(|i| power_mod(i, spec.degree, pp))
                    .collect();
                local.sort_unstable();
                local.dedup();
                let inverse = power_mod(m, (pp - pp/p) - 1, pp);
                let mut next = Vec::with_capacity(local.len() * image.len());
                for &r in &image {
                    for &c in &local {
                        let gap = (c + pp - r % pp) % pp;
                        let k = gap * inverse % pp;
                        next.push(r + m*k);
                    }
                }
                m = m.checked_mul(pp).expect("image modulus exceeds its word cap");
                image = next;
            }
            assert!(m <= i32::MAX as u32 && image.len() <= 192);
            assert!((spec.bound as u64).div_ceil(m as u64) * image.len() as u64 <= 400);
            let filters = spec.filters.iter().map(|&prime| {
                let d = gcd(prime - 1, spec.degree);
                let color = (0..prime)
                    .map(|x| power_mod(x, (prime-1)/d, prime) as u16)
                    .collect();
                Filter { prime, color, source: source_index(&mut sources, prime) }
            }).collect();
            wheels.push(Wheel { spec, modulus: m, image, filters, source: source_index(&mut sources, m) });
        }
        assert!(sources.len() <= MAX_SOURCES);
        Plan { wheels, sources }
    }
}

/// Resident table contents and metadata; allocator bookkeeping is measured by process RSS.
pub(crate) fn prepare() -> usize {
    let plan = IMAGE.get_or_init(Plan::build);
    size_of::<Plan>() + size_of_val(PLANS) + plan.wheels.capacity() * size_of::<Wheel>()
        + plan.sources.capacity() * size_of::<u32>() + plan.wheels.iter().map(|w| {
            size_of_val(w.spec.powers) + size_of_val(w.spec.filters) + w.image.capacity()*size_of::<u32>()
                + w.filters.capacity()*size_of::<Filter>()
                + w.filters.iter().map(|f| f.color.capacity()*size_of::<u16>()).sum::<usize>()
        }).sum::<usize>()
}

pub(crate) fn search<F,G>(bits: usize, mut reduce: F, mut verify: G) -> Option<(u64, u32)>
where F: FnMut(u64) -> u64, G: FnMut(u64, u32) -> bool {
    if bits < 192 { return None; }
    let plan = IMAGE.get_or_init(Plan::build);
    let mut cache = [u32::MAX; MAX_SOURCES];
    let mut residue = |index: usize| {
        if cache[index] == u32::MAX {
            cache[index] = reduce(u64::from(plan.sources[index])) as u32;
        }
        cache[index]
    };
    for w in &plan.wheels {
        let r = residue(w.source);
        let e = w.spec.degree;
        if gcd(r, w.modulus) != 1 {
            for &(p, _) in w.spec.powers {
                if r % p == 0 && verify(p.into(), e) { return Some((p.into(),e)); }
            }
            continue;
        }
        let mut colors = [0u16; 3];
        for (i, f) in w.filters.iter().enumerate() {
            let r = residue(f.source);
            if r == 0 && verify(f.prime.into(), e) { return Some((f.prime.into(),e)); }
            colors[i] = f.color[r as usize];
        }
        let m = u64::from(w.modulus);
        for &h in &w.image {
            let mut s = u64::from(r) * u64::from(h) % m;
            while s <= u64::from(w.spec.bound) {
                if s > 1 && w.filters.iter().enumerate().all(|(i,f)|
                    f.color[(s % u64::from(f.prime)) as usize] == colors[i]
                ) && verify(s,e) {
                    return Some((s,e));
                }
                s += m;
            }
        }
    }
    None
}

// Generated by 'python3 -B residue_oracle.py --rust' using group sizes only.
const PLANS: &[Spec] = &[
    Spec { degree: 10, bound: 1048575, powers: &[(2, 8), (3, 3), (5, 25), (7, 7), (11, 11), (31, 31)], filters: &[41, 61, 71] },
    Spec { degree: 14, bound: 1048575, powers: &[(2, 8), (3, 3), (7, 49), (29, 29), (43, 43)], filters: &[71, 113, 127] },
    Spec { degree: 6, bound: 1048575, powers: &[(2, 8), (3, 9), (5, 5), (7, 7), (13, 13), (19, 19)], filters: &[31, 37, 43] },
    Spec { degree: 26, bound: 1048575, powers: &[(2, 8), (3, 3), (5, 5), (13, 169), (53, 53)], filters: &[79, 131, 157] },
    Spec { degree: 34, bound: 1048575, powers: &[(2, 8), (3, 3), (5, 5), (103, 103), (137, 137)], filters: &[239, 307, 409] },
    Spec { degree: 95, bound: 1048575, powers: &[(2, 2), (11, 11), (191, 191), (571, 571)], filters: &[761, 1901, 2281] },
    Spec { degree: 38, bound: 1048575, powers: &[(2, 8), (3, 3), (191, 191), (229, 229)], filters: &[419, 457, 571] },
    Spec { degree: 62, bound: 1048575, powers: &[(2, 8), (3, 3), (311, 311), (373, 373)], filters: &[683, 1117, 1303] },
    Spec { degree: 21, bound: 1048575, powers: &[(2, 2), (3, 9), (7, 49), (29, 29), (43, 43)], filters: &[127, 211, 337] },
    Spec { degree: 39, bound: 1048575, powers: &[(2, 2), (13, 169), (79, 79), (157, 157)], filters: &[313, 547, 859] },
    Spec { degree: 65, bound: 1048575, powers: &[(2, 2), (11, 11), (131, 131), (521, 521)], filters: &[911, 1171, 1301] },
    Spec { degree: 51, bound: 1048575, powers: &[(2, 2), (3, 9), (103, 103), (307, 307)], filters: &[409, 613, 919] },
    Spec { degree: 57, bound: 1048575, powers: &[(2, 2), (3, 9), (19, 361), (229, 229)], filters: &[457, 571, 1483] },
    Spec { degree: 15, bound: 1048575, powers: &[(2, 2), (3, 9), (7, 7), (11, 11), (31, 31), (61, 61)], filters: &[151, 181, 211] },
    Spec { degree: 35, bound: 1048575, powers: &[(2, 2), (29, 29), (71, 71), (281, 281)], filters: &[211, 421, 491] },
    Spec { degree: 93, bound: 1048575, powers: &[(2, 2), (31, 961), (373, 373)], filters: &[1117, 1303, 1489] },
    Spec { degree: 83, bound: 1048575, powers: &[(2, 2), (167, 167), (499, 499)], filters: &[997, 1163, 1993] },
    Spec { degree: 4, bound: 1048575, powers: &[(2, 16), (3, 3), (5, 5), (13, 13), (17, 17), (29, 29)], filters: &[37, 41, 53] },
    Spec { degree: 25, bound: 1048575, powers: &[(2, 2), (5, 125), (101, 101), (151, 151)], filters: &[251, 401, 601] },
    Spec { degree: 49, bound: 1048575, powers: &[(2, 2), (7, 343), (29, 29), (197, 197)], filters: &[491, 883, 1373] },
    Spec { degree: 91, bound: 1048575, powers: &[(2, 2), (29, 29), (53, 53), (547, 547)], filters: &[911, 1093, 2003] },
    Spec { degree: 73, bound: 1048575, powers: &[(2, 2), (293, 293), (439, 439)], filters: &[877, 1607, 1753] },
    Spec { degree: 31, bound: 131071, powers: &[(2, 2), (311, 311), (373, 373)], filters: &[683, 1117, 1303] },
    Spec { degree: 9, bound: 1048575, powers: &[(2, 2), (3, 27), (7, 7), (19, 19), (37, 37)], filters: &[73, 109, 127] },
    Spec { degree: 61, bound: 1048575, powers: &[(2, 2), (367, 367), (733, 733)], filters: &[977, 1709, 1831] },
    Spec { degree: 23, bound: 1048575, powers: &[(2, 2), (47, 47), (139, 139), (277, 277)], filters: &[461, 599, 691] },
    Spec { degree: 85, bound: 1048575, powers: &[(2, 2), (11, 11), (103, 103), (1021, 1021)], filters: &[1361, 1531, 1871] },
    Spec { degree: 59, bound: 1048575, powers: &[(2, 2), (709, 709), (827, 827)], filters: &[1063, 1181, 1889] },
    Spec { degree: 19, bound: 131071, powers: &[(2, 2), (19, 361), (191, 191)], filters: &[229, 419, 457] },
    Spec { degree: 71, bound: 1048575, powers: &[(2, 2), (569, 569), (853, 853)], filters: &[1279, 1847, 2131] },
    Spec { degree: 29, bound: 1048575, powers: &[(2, 2), (59, 59), (233, 233), (349, 349)], filters: &[523, 929, 1103] },
    Spec { degree: 53, bound: 1048575, powers: &[(2, 2), (107, 107), (743, 743)], filters: &[1061, 1697, 2333] },
    Spec { degree: 17, bound: 131071, powers: &[(2, 2), (103, 103), (137, 137)], filters: &[239, 307, 409] },
    Spec { degree: 47, bound: 1048575, powers: &[(2, 2), (283, 283), (941, 941)], filters: &[659, 1129, 1223] },
    Spec { degree: 7, bound: 131071, powers: &[(2, 2), (7, 49), (29, 29), (43, 43)], filters: &[71, 113, 127] },
    Spec { degree: 41, bound: 1048575, powers: &[(2, 2), (83, 83), (821, 821)], filters: &[739, 1231, 1559] },
    Spec { degree: 43, bound: 1048575, powers: &[(2, 2), (173, 173), (431, 431)], filters: &[947, 1033, 1291] },
    Spec { degree: 13, bound: 131071, powers: &[(2, 2), (13, 169), (79, 79)], filters: &[53, 131, 157] },
    Spec { degree: 11, bound: 1048575, powers: &[(2, 2), (11, 121), (23, 23), (67, 67)], filters: &[89, 199, 331] },
    Spec { degree: 2, bound: 131071, powers: &[(2, 8), (3, 3), (5, 5), (7, 7), (11, 11), (13, 13)], filters: &[] },
    Spec { degree: 37, bound: 1048575, powers: &[(2, 2), (149, 149), (223, 223)], filters: &[593, 1259, 1481] },
    Spec { degree: 5, bound: 131071, powers: &[(2, 2), (5, 25), (11, 11), (31, 31)], filters: &[41, 61, 71] },
];
