#![no_std]

// T>=0 selects embedded for b>=T; T<0 selects it for b<|T|.
// Return a sentinel for malformed input, distinct from any valid threshold.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn router_parse(raw: *const u8, length: usize) -> i32 {
    const INVALID: i32 = 514;
    if raw.is_null() || length==0 || length>4 {
        return INVALID;
    }
    let bytes=unsafe { core::slice::from_raw_parts(raw,length) };
    let mut iter=bytes.iter().copied();
    let first=iter.next().unwrap_or(0);
    let negative=first==b'-';
    let mut value=if negative { 0 } else if first.is_ascii_digit() {
        i32::from(first-b'0')
    } else { return INVALID };
    if negative && length==1 { return INVALID }
    for digit in iter {
        if !digit.is_ascii_digit() { return INVALID }
        value=value*10+i32::from(digit-b'0');
    }
    if value>513 || (negative && value==0) { return INVALID }
    if negative { -value } else { value }
}

#[unsafe(no_mangle)]
pub extern "C" fn router_select(bits: usize, threshold: i32) -> bool {
    if bits==0 || bits>512 || !(-513..=513).contains(&threshold) { return false }
    if threshold<0 { bits < (-threshold) as usize } else { bits >= threshold as usize }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn boundary_partition() {
        for t in 1_i32..=513 {
            for b in 1..=512 {
                assert_eq!(router_select(b,t),b>=t as usize);
                assert_ne!(router_select(b,t),router_select(b,-t));
            }
        }
        for t in -513..=513 {
            assert!(!router_select(513,t));
            assert!(!router_select(0,t));
        }
        for b in 1..=512 {
            assert!(router_select(b,0));
            assert!(!router_select(b,513));
        }
    }
    #[test]
    fn grammar() {
        for (s,n) in [("0",0),("001",1),("513",513),("-513",-513),("-1",-1),
                       ("",514),("-0",514),("514",514),(" 3",514),("3 ",514),
                       ("+1",514),("-",514),("12x",514),("10240",514)] {
            assert_eq!(unsafe{router_parse(s.as_ptr(),s.len())},n);
        }
    }
}
