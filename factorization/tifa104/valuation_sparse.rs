//! Evaluate the valuation correction only at plausible threshold crossings.
struct Valuation {
    a: u32,
    b: u32,
    c: u32,
    three: [u8; 9],
    center: i32,
}

impl Valuation {
    fn new(a: u32, b: u32, c: u32) -> Self {
        let three = std::array::from_fn(|x| {
            let y = 2*x as u32;
            match ((a*y+2*b)*y+c) % 9 {
                0 => 3, 3 | 6 => 2, _ => 0
            }
        });
        // With a,b odd and 8|c, each extra binary digit after the third
        // selects one of the two lifts of each root of ax²+bx+c/4.
        let two_sum = if a & b & 1 == 1 && c % 8 == 0 {
            558
        } else {
            9*(0..64).map(|x| Self::two(a,b,c,x)).sum::<u32>()
        };
        let center = ((two_sum + 64*three.iter().map(|&x| u32::from(x)).sum::<u32>() + 288)/576) as i32;
        Self { a, b, c, three, center }
    }

    fn two(a: u32, b: u32, c: u32, x: u32) -> u32 {
        let y = 2*(x & 63);
        ((a*y+2*b)*y+c).trailing_zeros().min(8).saturating_sub(3)
    }

    fn correct(&self, x: i32, score: u8, threshold: u8) -> u8 {
        let raw = Self::two(self.a,self.b,self.c,x as u32) as i32
            + i32::from(self.three[x.rem_euclid(9) as usize]);
        let level = (i32::from(threshold) + self.center - raw).clamp(1,126) as u8;
        score.wrapping_add(level.wrapping_sub(threshold))
    }
}

#[inline(always)]
fn possible(word: u64) -> u64 {
    // Include bytes below 8, all negative bytes, and the positive bytes
    // above 63. Carry between bytes can admit extra hits, all checked below.
    const EIGHTS: u64 = 0x0808_0808_0808_0808;
    (word.wrapping_sub(EIGHTS) | word | (word << 1)) & 0x8080_8080_8080_8080
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn no_crossing_lost_in_packed_screen() {
        for v in 0..=255u8 {
            for neighbor in [0u8,1,7,8,9,63,64,127,128,254,255] {
                let w = u64::from_le_bytes([neighbor,v,neighbor,v,neighbor,v,neighbor,v]);
                if possible(w)&0x8000 != 0 { continue; }
                for delta in -8..=8 {
                    assert_eq!(v.wrapping_add(delta as u8) & 128, 0);
                }
            }
        }
    }

    #[test]
    fn resumed_scans_match_dense_thresholds() {
        for j in 0..36u32 {
            let (a,b,c) = (39+2*j, 31+4*j, 8*j);
            for threshold in [1u8, 35, 126] {
                for (origin,sign) in [(0,1),(1,-1)] {
                    let mut bytes: Vec<u8> = (0..1189).map(|i| ((i*59+j*17) % 256) as u8).collect();
                    let mut levels = vec![0; bytes.len()];
                    unsafe { super::dense::tifa_valuation_init(levels.as_mut_ptr(),
                        bytes.len() as u32, a,b,c, u32::from(threshold), u32::from(sign<0),0); }
                    let expected: Vec<_> = bytes.iter().zip(levels).enumerate()
                        .filter_map(|(i,(&s,t))| {
                            let value = s.wrapping_add(t.wrapping_sub(threshold));
                            (value & 128 != 0).then_some((sign*(origin+i as i32),value))
                        }).collect();
                    let mut actual = Vec::new();
                    let mut start = 0;
                    while (start as usize) < bytes.len() {
                        let mut positions = [0;13];
                        let mut scores = [0;13];
                        let mut written = 0;
                        unsafe { tifa_sparse_word_scan(bytes.as_mut_ptr(),bytes.len() as u32-1,
                            origin,sign,&mut start,positions.as_mut_ptr(),scores.as_mut_ptr(),
                            &mut written,13,threshold,a,b,c); }
                        actual.extend(positions.into_iter().zip(scores).take(written as usize));
                    }
                    assert_eq!(actual,expected);
                    assert!(bytes.iter().all(|&b| b==threshold));
                }
            }
        }
    }
}
