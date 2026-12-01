mod shape {
    use super::{ceil_root, discover, tables, OnceLock};
    struct Cell {
        rows: Vec<(u64, f64)>,
        thresholds: Vec<Vec<u64>>,
    }
    pub struct Menus {
        cells: Vec<Cell>,
    }
    impl Menus {
        pub fn global() -> &'static Self {
            static MENUS: OnceLock<Menus> = OnceLock::new();
            MENUS.get_or_init(|| {
                let jumps = &tables().jumps;
                let max_gap: Vec<_> = jumps
                    .iter()
                    .map(|row| 1 + *row.iter().max().unwrap() as u128)
                    .collect();
                let mut cells = Vec::new();
                for line in include_str!("../oracle/shape-menus.tsv").lines().skip(1) {
                    let f: Vec<_> = line.split('\t').collect();
                    let width = f[0].parse::<u32>().unwrap();
                    if width != 32 && width != 40 {
                        continue;
                    }
                    assert_eq!(f[1], "shape");
                    let cell = f[2].parse::<usize>().unwrap();
                    assert_eq!(cell + 4 * usize::from(width == 40), cells.len());
                    let u = 1u128 << (width / 2);
                    let mut thresholds = vec![Vec::with_capacity(512); 32];
                    let mut rows = Vec::new();
                    for k in f[4].split(',').map(|v| v.parse::<u64>().unwrap()) {
                        let a = (1..=k.isqrt())
                            .rev()
                            .find(|a| k % a == 0 && (k % 2 != 0 || (a + k / a) % 2 != 0))
                            .unwrap();
                        let b = k / a;
                        for (j, row) in thresholds.iter_mut().enumerate() {
                            let g = max_gap[(k as usize * (2 * j + 1)) & 63];
                            let x = (a as u128) * u * g;
                            let root = x.isqrt();
                            let ceil = root + u128::from(root * root < x);
                            let cutoff = (u * ((a as u128) * u + g + 2 * ceil)).div_ceil(b as u128);
                            row.push(u64::try_from(cutoff).unwrap());
                        }
                        rows.push((k, (k as f64).sqrt()));
                    }
                    assert_eq!(rows.len(), 512);
                    cells.push(Cell { rows, thresholds });
                }
                assert_eq!(cells.len(), 8);
                Self { cells }
            })
        }
        pub fn bytes(&self) -> usize {
            self.cells
                .iter()
                .map(|c| {
                    c.rows.len() * 16 + c.thresholds.iter().map(|x| x.len() * 8).sum::<usize>()
                })
                .sum()
        }
        pub fn split<const FILTER: bool>(&self, n: u64) -> Option<u64> {
            let width = n.ilog2() + 1;
            let index = (((n >> (width - 3)) & 3) as usize) + 4 * usize::from(width == 40);
            let cell = &self.cells[index];
            let t = tables();
            let cutoffs = &cell.thresholds[((n & 63) / 2) as usize];
            let scale = 2. * (n as f64).sqrt();
            for (i, &(k, root)) in cell.rows.iter().enumerate() {
                if FILTER && n >= cutoffs[i] {
                    continue;
                }
                let x = 4 * u128::from(k) * u128::from(n);
                let first = ceil_root(x, scale * root);
                let s = first
                    + u64::from(t.jumps[((k * (n & 63)) & 63) as usize][(first & 255) as usize]);
                if let Some(f) = discover(s, (s as u128 * s as u128 - x) as u64, n) {
                    return Some(f);
                }
            }
            None
        }
    }
}
fn shape_solve(n: u64, filtered: bool) -> ([u64; 2], &'static str) {
    let t = shape::Menus::global();
    let d = if filtered {
        t.split::<true>(n)
    } else {
        t.split::<false>(n)
    };
    if let Some(p) = d {
        assert_eq!(n % p, 0);
        let q = n / p;
        return ([p.min(q), p.max(q)], "probe");
    }
    solve_extra(n, 4)
}
