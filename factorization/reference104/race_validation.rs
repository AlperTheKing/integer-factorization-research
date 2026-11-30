use std::ffi::{c_char, CStr, CString};
use std::io::{self, BufRead, Write};
use std::time::Instant;

#[link(name = "racenative")]
extern "C" {
    fn race_verify(n: *const c_char, factor: *const c_char, other: *mut c_char) -> i32;
}

fn main() {
    let mut output = io::BufWriter::new(io::stdout().lock());
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let fields: Vec<_> = line.split_whitespace().collect();
        assert_eq!(fields.len(), 3);
        let n = CString::new(fields[0]).unwrap();
        let factor = CString::new(fields[1]).unwrap();
        let mut complement = [0 as c_char; 80];
        let begin = Instant::now();
        let ok = unsafe { race_verify(n.as_ptr(), factor.as_ptr(), complement.as_mut_ptr()) };
        let ns = begin.elapsed().as_nanos();
        assert_eq!(ok, 1);
        let other = unsafe { CStr::from_ptr(complement.as_ptr()) }.to_bytes();
        assert_eq!(other, fields[2].as_bytes());
        writeln!(output, "{}", ns).unwrap();
    }
}
