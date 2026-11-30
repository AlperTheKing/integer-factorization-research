//! Scalar survivor scan for the TIFA 0.5.1 SIQS byte sieve.
const TOP_BITS: u64 = 0x8080_8080_8080_8080;

/// The C caller supplies disjoint buffers. `data` has at least `end + 1`
/// bytes; `positions` and `bytes` each have at least `capacity` entries.
/// `begin` is in 0..=end+1 and `written` is in 0..=capacity. The signed
/// coordinate computations fit i32 by TIFA's sieve-width limits.
#[no_mangle]
pub unsafe extern "C" fn tifa_rust_word_scan(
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
) {
    let limit = end as usize + 1;
    let mut pos = *begin as usize;
    let mut count = *written as usize;
    if count == capacity as usize {
        return;
    }
    while pos + 32 <= limit {
        let words = data.add(pos).cast::<[u64; 4]>().read_unaligned();
        if (words[0] | words[1] | words[2] | words[3]) & TOP_BITS != 0 {
            for (index, word) in words.into_iter().enumerate() {
                // On either endian, the first memory byte occupies the low bits.
                let mut hits = u64::from_le(word) & TOP_BITS;
                while hits != 0 {
                    let byte = pos + 8 * index + (hits.trailing_zeros() / 8) as usize;
                    *positions.add(count) = sign * (origin + byte as i32);
                    *bytes.add(count) = *data.add(byte);
                    count += 1;
                    if count == capacity as usize {
                        data.add(pos).write_bytes(threshold, byte + 1 - pos);
                        *begin = (byte + 1) as u32;
                        *written = count as u32;
                        return;
                    }
                    hits &= hits - 1;
                }
            }
        }
        data.add(pos).write_bytes(threshold, 32);
        pos += 32;
    }
    while pos < limit {
        let value = *data.add(pos);
        *data.add(pos) = threshold;
        if value & 0x80 != 0 {
            *positions.add(count) = sign * (origin + pos as i32);
            *bytes.add(count) = value;
            count += 1;
            if count == capacity as usize {
                pos += 1;
                break;
            }
        }
        pos += 1;
    }
    *begin = pos as u32;
    *written = count as u32;
}
