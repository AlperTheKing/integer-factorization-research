//! Finite two-large-prime quadratic-sieve probe on generated 80-bit integers.
//! Returns a proper divisor, or 0 when the position budget is exhausted.
use std::cell::Cell;
use std::mem;

#[derive(Clone, Copy)]
struct Prime {
    p: u32,
    inverse: u64,
    odd: u32,
    s: u32,
    c: u32,
}
include!(concat!(env!("MONIC_BUILD"), "/prime_constants.rs"));
const BASE_ODD: usize = 96;
const BLOCK: usize = 1536;
const BLOCKS: usize = 48;

fn powmod(mut a: u32, mut e: u32, p: u32) -> u32 {
    let mut r = 1;
    while e > 0 {
        if e & 1 != 0 {
            r = r * a % p;
        }
        a = a * a % p;
        e >>= 1;
    }
    r
}

impl Prime {
    fn root(&self, z: u32) -> Option<u32> {
        let p = self.p;
        if z == 0 {
            return Some(0);
        }
        if p % 4 == 3 {
            let r = powmod(z, (p + 1) / 4, p);
            return (r * r % p == z).then_some(r);
        }
        let mut r = powmod(z, (self.odd + 1) / 2, p);
        let mut b = powmod(z, self.odd, p);
        let (mut c, mut m) = (self.c, self.s);
        while b != 1 {
            let mut t = b;
            let mut i = 0;
            while i < m && t != 1 {
                t = t * t % p;
                i += 1;
            }
            if i == m {
                return None;
            }
            let mut d = c;
            for _ in 0..m - i - 1 {
                d = d * d % p;
            }
            c = d * d % p;
            r = r * d % p;
            b = b * c % p;
            m = i;
        }
        Some(r)
    }
}

#[derive(Clone, Copy)]
struct Active {
    p: Prime,
    limit: u64,
    base: u128,
    index: u16,
    starts: [[u32; 2]; 2],
    roots: usize,
    root: u32,
}

#[derive(Clone, Copy, Default)]
struct Entry {
    left: u64,
    native: u128,
    outside: [u16; 2],
    n_outside: u8,
}

fn strip(cells: &mut [Entry], a: &mut Active, side: usize) {
    for j in 0..a.roots {
        let mut i = a.starts[side][j] as usize;
        while i < cells.len() {
            let cell = &mut cells[i];
            // Exact quotient at a known root. Subsequent divisions use the
            // criterion r*p^-1 mod 2^64 <= floor((2^64-1)/p).
            cell.left = cell.left.wrapping_mul(a.p.inverse);
            let mut odd = true;
            loop {
                let q = cell.left.wrapping_mul(a.p.inverse);
                if q > a.limit {
                    break;
                }
                cell.left = q;
                odd = !odd;
            }
            if odd {
                cell.native ^= a.base;
                if a.base == 0 {
                    if cell.n_outside < 2 {
                        cell.outside[usize::from(cell.n_outside)] = a.index;
                    }
                    cell.n_outside += 1;
                }
            }
            i += a.p.p as usize;
        }
        a.starts[side][j] = (i - cells.len()) as u32;
    }
}

#[derive(Clone, Copy, Default)]
struct Label {
    parity: u128,
    path: u32,
}
const LEAF: u32 = 1 << 31;

// Edges record XOR expressions as a DAG; expanding in reverse creation order
// cancels shared subexpressions before following their children.
#[derive(Default)]
struct Tape(Vec<(u32, u32)>);
impl Tape {
    fn add(&mut self, a: Label, b: Label) -> Label {
        let path = if a.path == b.path {
            0
        } else if a.path == 0 {
            b.path
        } else if b.path == 0 {
            a.path
        } else {
            self.0.push((a.path, b.path));
            self.0.len() as u32
        };
        Label {
            parity: a.parity ^ b.parity,
            path,
        }
    }

    fn leaves(&self, root: u32, length: usize) -> Vec<bool> {
        let mut nodes = vec![false; self.0.len() + 1];
        let mut rows = vec![false; length];
        fn toggle(id: u32, nodes: &mut [bool], rows: &mut [bool]) {
            if id & LEAF != 0 {
                rows[(id ^ LEAF) as usize] ^= true;
            } else if id != 0 {
                nodes[id as usize] ^= true;
            }
        }
        toggle(root, &mut nodes, &mut rows);
        for i in (1..nodes.len()).rev() {
            if nodes[i] {
                let (a, b) = self.0[i - 1];
                toggle(a, &mut nodes, &mut rows);
                toggle(b, &mut nodes, &mut rows);
            }
        }
        rows
    }
}

#[derive(Clone, Copy)]
struct Vertex {
    parent: usize,
    size: usize,
    edge: Label,
}
struct Graph {
    vertices: Vec<Vertex>,
    basis: [Label; 128],
    tape: Tape,
    rows: Vec<(u64, i64, u32)>,
    dependencies: u32,
}
unsafe extern "C" {
    fn monic_extract(
        n_lo: u64,
        n_hi: u64,
        u: *const u64,
        f: *const i64,
        scales: *const u32,
        len: usize,
    ) -> u64;
}

impl Graph {
    fn new(size: usize) -> Self {
        let vertices = (0..size)
            .map(|i| Vertex {
                parent: i,
                size: 1,
                edge: Label::default(),
            })
            .collect();
        Self {
            vertices,
            basis: [Label::default(); 128],
            tape: Tape::default(),
            rows: Vec::new(),
            dependencies: 0,
        }
    }
    fn walk(&mut self, mut i: usize, mut accum: Label) -> (usize, Label) {
        while self.vertices[i].parent != i {
            let v = self.vertices[i];
            accum = self.tape.add(accum, v.edge);
            i = v.parent;
        }
        (i, accum)
    }
    fn offer(&mut self, n: u128, cell: &Entry, u: u64, f: i64, scale: u32) -> u64 {
        #[cfg(relation_audit)]
        eprintln!(
            "R {u} {f} {scale} {:x} {} {}",
            cell.native, cell.outside[0], cell.outside[1]
        );
        let source = Label {
            parity: cell.native,
            path: LEAF | self.rows.len() as u32,
        };
        self.rows.push((u, f, scale));
        let (mut a, edge) = self.walk(usize::from(cell.outside[0]), source);
        let (mut b, mut edge) = self.walk(usize::from(cell.outside[1]), edge);
        if a != b {
            if self.vertices[a].size > self.vertices[b].size {
                mem::swap(&mut a, &mut b);
            }
            self.vertices[a].parent = b;
            self.vertices[a].edge = edge;
            self.vertices[b].size += self.vertices[a].size;
            return 0;
        }
        while edge.parity != 0 {
            let slot = edge.parity.ilog2() as usize;
            let prior = self.basis[slot];
            if prior.path == 0 {
                self.basis[slot] = edge;
                return 0;
            }
            edge = self.tape.add(edge, prior);
        }
        self.dependencies += 1;
        let membership = self.tape.leaves(edge.path, self.rows.len());
        let mut us = Vec::new();
        let mut fs = Vec::new();
        let mut scales = Vec::new();
        for (i, &keep) in membership.iter().enumerate() {
            if keep {
                us.push(self.rows[i].0);
                fs.push(self.rows[i].1);
                scales.push(self.rows[i].2);
            }
        }
        // C checks the signed product is a square, the modular identity and gcd.
        unsafe {
            monic_extract(
                n as u64,
                (n >> 64) as u64,
                us.as_ptr(),
                fs.as_ptr(),
                scales.as_ptr(),
                us.len(),
            )
        }
    }
}

thread_local! { static WORK: Cell<(u32,u32,u32)> = const { Cell::new((0,0,0)) }; }

#[no_mangle]
pub extern "C" fn monic_work(field: u32) -> u32 {
    let (b, r, d) = WORK.get();
    match field {
        0 => b,
        1 => r,
        _ => d,
    }
}

#[no_mangle]
pub extern "C" fn monic_factor(low: u64, high: u64, multipoly: bool) -> u64 {
    WORK.set((0, 0, 0));
    let n = u128::from(low) | (u128::from(high) << 64);
    if n >> 79 != 1 || low & 1 == 0 {
        return 0;
    }
    let k = low & 7; // Every odd class modulo 8 is its own inverse.
    let kn = n * u128::from(k);
    let s = kn.isqrt();
    if s * s == kn {
        let common = gcd(s, n);
        return if common > 1 && common < n {
            common as u64
        } else {
            0
        };
    }
    let mut center = ((s as i128 + 1) | 1) as i64;
    let mut active = Vec::new();
    for (idx, &p) in PRIMES.iter().enumerate() {
        let z = (kn % u128::from(p.p)) as u32;
        if z == 0 && n % u128::from(p.p) == 0 {
            return u64::from(p.p);
        }
        let Some(r) = p.root(z) else {
            continue;
        };
        let base = if active.len() < BASE_ODD {
            1u128 << (2 + active.len())
        } else {
            0
        };
        active.push(Active {
            p,
            limit: u64::MAX / u64::from(p.p),
            base,
            index: (idx + 1) as u16,
            starts: [[0; 2]; 2],
            root: r,
            roots: if r == 0 { 1 } else { 2 },
        });
    }
    let mut graph = Graph::new(PRIMES.len() + 1);
    let mut cells = vec![Entry::default(); BLOCK];
    let mut norms = Vec::with_capacity(BLOCK);
    let mut scale = 1u32;
    let mut square_a = 1i128;
    let mut next = (((kn / 2).isqrt() / (4 * BLOCK) as u128).isqrt() as u32) | 1;
    for block in 0..BLOCKS {
        let local = if multipoly { block % 8 } else { block };
        if local == 0 {
            if multipoly {
                // Hensel lift from a prime to its square, then pick the odd representative.
                let (p, r) = next_scale(kn, &mut next);
                scale = p;
                square_a = i128::from(p) * i128::from(p);
                let rp = i128::from(r);
                let pp = i128::from(p);
                let h = (((kn as i128 - rp * rp) / pp).rem_euclid(pp)
                    * i128::from(inverse_mod((2 * r) % p, p)))
                .rem_euclid(pp);
                let mut lifted = rp + h * pp;
                if lifted & 1 == 0 {
                    lifted -= square_a;
                }
                center = lifted as i64;
            }
            project(&mut active, kn, scale, center);
        }
        let side = local & 1;
        let offset = (BLOCK * (local / 2)) as i128;
        let j = if side == 0 { offset } else { -1 - offset };
        let mut u = i128::from(center) + 2 * square_a * j;
        let step = if side == 0 {
            2 * square_a
        } else {
            -2 * square_a
        };
        #[cfg(relation_audit)]
        eprintln!("B {u} {step} {scale}");
        let mut f = (u * u - kn as i128) / (4 * square_a);
        let mut delta = (if side == 0 { u } else { -u }) + square_a;
        norms.clear();
        for cell in &mut cells {
            let v = i64::try_from(f).unwrap();
            let mag = v.unsigned_abs();
            let twos = mag.trailing_zeros();
            *cell = Entry {
                left: mag >> twos,
                native: u128::from(v < 0) | (u128::from(twos & 1) << 1),
                ..Entry::default()
            };
            norms.push((u.unsigned_abs() as u64, v));
            f += delta;
            delta += 2 * square_a;
            u += step;
        }
        for a in &mut active {
            strip(&mut cells, a, side);
        }
        for (cell, &(u, v)) in cells.iter().zip(&norms) {
            if cell.left == 1 && cell.n_outside <= 2 {
                let factor = graph.offer(n, cell, u, v, scale);
                if factor > 0 {
                    WORK.set((
                        (block + 1) as u32,
                        graph.rows.len() as u32,
                        graph.dependencies,
                    ));
                    return factor;
                }
            }
        }
    }
    WORK.set((BLOCKS as u32, graph.rows.len() as u32, graph.dependencies));
    0
}

fn inverse_mod(a: u32, p: u32) -> u32 {
    let (mut old, mut cur) = (p as i64, a as i64);
    let (mut x, mut y) = (0i64, 1i64);
    while cur != 0 {
        let q = old / cur;
        (old, cur) = (cur, old - q * cur);
        (x, y) = (y, x - q * y);
    }
    assert_eq!(old, 1);
    x.rem_euclid(i64::from(p)) as u32
}

fn next_scale(kn: u128, next: &mut u32) -> (u32, u32) {
    loop {
        let p = *next;
        *next += 2;
        if p % 4 != 3
            || PRIMES
                .iter()
                .take_while(|v| v.p * v.p <= p)
                .any(|v| p % v.p == 0)
        {
            continue;
        }
        let z = (kn % u128::from(p)) as u32;
        if z == 0 {
            continue;
        }
        // The 80-bit panel, k<=7 and fixed block width keep scale primes below 65536.
        assert!(p < 65536);
        let r = powmod(z, (p + 1) / 4, p);
        if r * r % p == z {
            return (p, r);
        }
    }
}

fn project(primes: &mut [Active], kn: u128, a: u32, center: i64) {
    let square_a = i64::from(a) * i64::from(a);
    for item in primes {
        let p = item.p.p;
        let b = center.rem_euclid(i64::from(p)) as u32;
        let mut starts = [0; 2];
        if a == p {
            let c = (i128::from(center).pow(2) - kn as i128) / (4 * i128::from(square_a));
            starts[0] = ((-c).rem_euclid(i128::from(p)) as u32) * inverse_mod(b, p) % p;
            item.roots = 1;
        } else {
            let inv = if a == 1 {
                (p + 1) / 2
            } else {
                inverse_mod(((2 * square_a) % i64::from(p)) as u32, p)
            };
            let offset = |root| (root + p - b) * inv % p;
            starts = [offset(item.root), offset(p - item.root)];
            item.roots = if item.root == 0 { 1 } else { 2 };
        }
        item.starts = [starts, [p - 1 - starts[0], p - 1 - starts[1]]];
    }
}

fn gcd(mut a: u128, mut b: u128) -> u128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}
