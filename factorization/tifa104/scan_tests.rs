#[path = "scan.rs"]
mod candidate;

type Scanner =
    unsafe extern "C" fn(*mut u8, u32, i32, i32, *mut u32, *mut i32, *mut u8, *mut u32, u32, u8);
extern "C" {
    fn tifa_original_word_scan(
        data: *mut u8,
        end: u32,
        origin: i32,
        sign: i32,
        begin: *mut u32,
        positions: *mut i32,
        bytes: *mut u8,
        written: *mut u32,
        capacity: u32,
        threshold: u8,
    );
}

#[derive(Debug, PartialEq, Clone)]
struct State {
    data: Vec<u8>,
    positions: Vec<i32>,
    values: Vec<u8>,
    begin: u32,
    written: u32,
}
impl State {
    fn call(
        &mut self,
        scanner: Scanner,
        shift: usize,
        end: usize,
        origin: i32,
        sign: i32,
        capacity: u32,
        threshold: u8,
    ) {
        unsafe {
            scanner(
                self.data.as_mut_ptr().add(shift),
                end as u32,
                origin,
                sign,
                &mut self.begin,
                self.positions.as_mut_ptr(),
                self.values.as_mut_ptr(),
                &mut self.written,
                capacity,
                threshold,
            );
        }
    }
}

// All output buffers include guards on both sides of the range actually written.
fn check(
    input: &[u8],
    shift: usize,
    start: usize,
    origin: i32,
    sign: i32,
    stop: u32,
    threshold: u8,
) {
    let mut data = vec![0xac; shift];
    data.extend_from_slice(input);
    data.extend_from_slice(&[0xef; 11]);
    let limit = input.len() + 7;
    let mut stock = State {
        data,
        positions: vec![i32::MIN; limit],
        values: vec![0x31; limit],
        begin: start as u32,
        written: 2,
    };
    let mut new = stock.clone();
    // First capacity can stop in any lane; second call resumes to the end.
    for cap in [stop + 2, input.len() as u32 + 3] {
        stock.call(
            tifa_original_word_scan,
            shift,
            input.len() - 1,
            origin,
            sign,
            cap,
            threshold,
        );
        new.call(
            candidate::tifa_rust_word_scan,
            shift,
            input.len() - 1,
            origin,
            sign,
            cap,
            threshold,
        );
        assert_eq!(new, stock, "start={start} shift={shift} capacity={cap}");
    }
}

#[test]
fn every_two_byte_lane_mask_in_a_full_block() {
    for mask in 0..=u16::MAX {
        let mut block = [0u8; 40];
        for (j, v) in block.iter_mut().enumerate() {
            // Adjacent pairs of positions cover every 16-bit mask twice with
            // different bytes, including every word boundary in the block.
            let bit = (mask >> (j / 2 % 16)) & 1;
            *v = (j as u8 * 3 & 127) | ((bit as u8) << 7);
        }
        let shift = mask as usize % 8;
        check(
            &block,
            shift,
            0,
            351,
            if mask & 256 != 0 { 1 } else { -1 },
            1 + mask as u32 % 33,
            57,
        );
    }
}

#[test]
fn every_single_hit_and_stop_on_scattered_and_dense_blocks() {
    for n in [1usize, 7, 8, 9, 15, 31, 32, 33, 63, 64, 65, 94, 96, 97] {
        for pos in 0..n {
            for threshold in [0, 23, 127, 199, 255] {
                let mut input = vec![69; n];
                input[pos] = 0xf7;
                check(&input, pos % 8, 0, -137, 1, 1, threshold);
                check(&input, (pos + 3) % 8, pos, -201, -1, 1, threshold);
                input.fill(0xba);
                check(&input, pos % 8, 0, 0, -1, (pos + 1) as u32, threshold);
            }
        }
    }
}

#[test]
fn random_scores_on_subranges() {
    let mut x = 0xbe1bd095e7d95081u64;
    let mut next = || {
        x ^= x << 13;
        x ^= x >> 7;
        x ^= x << 17;
        x
    };
    for _ in 0..10_000 {
        let size = (next() % 253 + 1) as usize;
        let input: Vec<u8> = (0..size).map(|_| next() as u8).collect();
        let start = next() as usize % (size + 1);
        check(
            &input,
            (next() % 8) as usize,
            start,
            (next() % 54000) as i32 - 27000,
            if next() & 1 == 0 { -1 } else { 1 },
            1 + (next() % (size as u64 + 1)) as u32,
            next() as u8,
        );
    }
}

#[test]
fn endian_normalization_preserves_ascending_byte_positions() {
    for mask in 0..256u16 {
        let mut bytes = [0u8; 8];
        for (i, b) in bytes.iter_mut().enumerate() {
            *b = 23 + 128 * ((mask >> i) & 1) as u8;
        }
        let words = [
            u64::from_le_bytes(bytes),
            u64::from_be_bytes(bytes).swap_bytes(),
        ];
        for word in words {
            let mut hits = word & 0x8080_8080_8080_8080;
            let mut positions = Vec::new();
            while hits != 0 {
                positions.push(hits.trailing_zeros() as usize / 8);
                hits &= hits - 1;
            }
            assert_eq!(
                positions,
                (0..8).filter(|i| bytes[*i] >= 128).collect::<Vec<_>>()
            );
        }
    }
}
