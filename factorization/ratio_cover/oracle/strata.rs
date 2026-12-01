#[allow(dead_code)]
mod study {
    include!("check.rs");

    fn shape(n: u64, width: u32) -> usize {
        ((n >> (width - 3)) & 3) as usize
    }
    fn cell(n: u64, width: u32) -> usize {
        8 * shape(n, width) + (n % 16 / 2) as usize
    }
    fn train(cat: &Catalog, points: &[(u64, u64)]) -> Vec<usize> {
        Incidence::new(cat, points).greedy(1, 512)
    }
    fn write_menu(width: u32, name: &str, id: usize, count: usize, m: &[usize]) {
        let words: Vec<_> = m.iter().map(|c| (1 + c / DEPTH).to_string()).collect();
        println!("{width}\t{name}\t{id}\t{count}\t{}", words.join(","));
    }
    pub(super) fn run() {
        let cat = Catalog::new();
        let export = std::env::args().nth(1).as_deref() == Some("menus");
        if export {
            println!("bits\tpolicy\tcell\tmodel_rows\tmultipliers_in_test_order");
        } else {
            println!("bits\tpanel\tn\told_first\tpooled_first\tshape_first\tcombined_first");
        }
        for width in [32, 40, 48, 56, 60] {
            let old = train(&cat, &samples(width, 0xb58d421ed32675a1, MODEL, false));
            let points = samples(width, 0xb39adc20541bd4f8, 32768, false);
            let pooled = train(&cat, &points);
            let mut by_shape = Vec::new();
            for bucket in 0..4 {
                let sub: Vec<_> = points
                    .iter()
                    .copied()
                    .filter(|&(p, q)| shape(p * q, width) == bucket)
                    .collect();
                let menu = train(&cat, &sub);
                if export {
                    write_menu(width, "shape", bucket, sub.len(), &menu);
                }
                by_shape.push(menu);
            }
            let mut by_cell = Vec::new();
            for bucket in 0..32 {
                let sub: Vec<_> = points
                    .iter()
                    .copied()
                    .filter(|&(p, q)| cell(p * q, width) == bucket)
                    .collect();
                assert!(!sub.is_empty());
                let menu = train(&cat, &sub);
                if export {
                    write_menu(width, "combined", bucket, sub.len(), &menu);
                }
                by_cell.push(menu);
            }
            if export {
                write_menu(width, "pooled", 0, points.len(), &pooled);
                continue;
            }
            let mut tested = HashSet::new();
            for (panel, seed) in [("five", 0x49bf74013c168a95), ("six", 0x9a75612b80de3574)] {
                let points = samples(width, seed, PANEL, true);
                let rows = Incidence::new(&cat, &points).rows;
                for (&(p, q), row) in points.iter().zip(rows) {
                    let n = p * q;
                    assert!(tested.insert(n));
                    let first = |menu: &[usize]| {
                        menu.iter()
                            .position(|c| row.binary_search(c).is_ok())
                            .map_or(0, |i| i + 1)
                    };
                    println!(
                        "{width}\t{panel}\t{n}\t{}\t{}\t{}\t{}",
                        first(&old),
                        first(&pooled),
                        first(&by_shape[shape(n, width)]),
                        first(&by_cell[cell(n, width)])
                    );
                }
            }
        }
    }
}
fn main() {
    study::run();
}
