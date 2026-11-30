use std::collections::BTreeSet;

fn translate(code: u32, offset: usize, words: usize) -> u32 {
    (0..words)
        .filter(|&word| code & (1 << word) != 0)
        .fold(0, |set, word| set | (1 << (word ^ offset)))
}

fn affine_codes(words: usize) -> Vec<u32> {
    let mut spaces = BTreeSet::from([1u32]);
    for vector in 1..words {
        let larger: Vec<_> = spaces
            .iter()
            .map(|&s| s | translate(s, vector, words))
            .collect();
        spaces.extend(larger);
    }
    let mut codes = BTreeSet::new();
    for space in spaces {
        for offset in 0..words {
            codes.insert(translate(space, offset, words));
        }
    }
    codes.into_iter().collect()
}

// A two-bit mask records which of the two translated images contain a cell.
fn local_images(prime: usize, shift: usize) -> Vec<u8> {
    let mut squares = vec![false; prime];
    for x in 1..prime {
        squares[x * x % prime] = true;
    }
    (0..prime)
        .map(|x| {
            let original = (x + prime - shift) % prime;
            u8::from(x == 0 || squares[x]) | (u8::from(!squares[original]) << 1)
        })
        .collect()
}

fn direct_histogram(images: &[Vec<u8>]) -> Vec<(u32, usize)> {
    let words = 1usize << images.len();
    let period: usize = images.iter().map(Vec::len).product();
    let mut counts = std::collections::BTreeMap::new();
    for x in 0..period {
        let mut compatible = 0u32;
        for word in 0..words {
            let matches = images.iter().enumerate().all(|(i, local)| {
                let sign = (word >> i) & 1;
                local[x % local.len()] & (1 << sign) != 0
            });
            if matches {
                compatible |= 1 << word;
            }
        }
        *counts.entry(compatible).or_insert(0) += 1;
    }
    counts.into_iter().collect()
}

fn predicted(code: u32, images: &[Vec<u8>]) -> usize {
    let words = 1usize << images.len();
    let origin = code.trailing_zeros() as usize;
    let dual: Vec<_> = (0..words)
        .filter(|&w| {
            (0..words)
                .filter(|&s| code & (1 << s) != 0)
                .all(|s| ((s ^ origin) & w).count_ones() % 2 == 0)
        })
        .collect();
    let mut total = 0;
    for exclusive in 0..words {
        let mut cells = 1usize;
        for (i, local) in images.iter().enumerate() {
            let half = local.iter().filter(|&&m| m & 1 != 0).count();
            let union = local.iter().filter(|&&m| m != 0).count();
            cells *= if exclusive & (1 << i) == 0 {
                2 * half - union
            } else {
                2 * (union - half)
            };
        }
        let supported = dual.iter().filter(|&&w| w & !exclusive == 0).count();
        assert_eq!(cells % supported, 0);
        total += cells / supported;
    }
    total
}

fn check(primes: &[usize], shifts: &[usize], codes: &[u32]) {
    let images: Vec<_> = primes
        .iter()
        .zip(shifts)
        .map(|(&p, &s)| local_images(p, s))
        .collect();
    let census = direct_histogram(&images);
    for &code in codes {
        let observed: usize = census
            .iter()
            .filter(|(signs, _)| signs & code != 0)
            .map(|(_, count)| count)
            .sum();
        assert_eq!(
            observed,
            predicted(code, &images),
            "shifts={shifts:?}, code={code}"
        );
    }
}

fn main() {
    for (primes, expected) in [(vec![5, 7], (18, 20)), (vec![5, 7, 11], (120, 160))] {
        let images: Vec<_> = primes
            .iter()
            .map(|&p| {
                (0..p)
                    .map(|shift| local_images(p, shift))
                    .min_by_key(|image| image.iter().filter(|&&v| v != 0).count())
                    .unwrap()
            })
            .collect();
        let equal_signs = 1 | (1 << ((1 << primes.len()) - 1));
        let census = direct_histogram(&images);
        let kept: usize = census
            .iter()
            .filter(|(signs, _)| signs & equal_signs != 0)
            .map(|(_, count)| count)
            .sum();
        let full: usize = census
            .iter()
            .filter(|(signs, _)| *signs != 0)
            .map(|(_, count)| count)
            .sum();
        assert_eq!((kept, full), expected);
    }
    let primes = [3, 5, 7];
    let codes = affine_codes(1 << primes.len());
    assert_eq!(codes.len(), 51);
    for a in 0..3 {
        for b in 0..5 {
            for c in 0..7 {
                check(&primes, &[a, b, c], &codes);
            }
        }
    }
    let primes = [3, 5, 7, 11];
    let codes = affine_codes(1 << primes.len());
    assert_eq!(codes.len(), 307);
    for shifts in [[0, 0, 0, 0], [1, 2, 3, 4], [2, 1, 6, 8]] {
        check(&primes, &shifts, &codes);
    }
    println!("Passed 5355 three-coordinate and 921 four-coordinate comparisons.");
}
