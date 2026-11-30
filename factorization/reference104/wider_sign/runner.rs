//! Resident, generic-target driver for full-width generated semiprimes.
use std::env;
use std::ffi::{c_char, CStr, CString};
use std::io::{self, BufRead, Write};
use std::path::Path;
use std::time::Instant;

extern "C" {
    fn wide_prepare(kind: u32, cap: u32, provider: *const c_char, verifier: *const c_char) -> i32;
    fn wide_solve(hex: *const c_char, p: *mut c_char, q: *mut c_char, pv: *mut i32, qv: *mut i32) -> i32;
    fn wide_cpu_ns() -> u64;
}

fn run() -> Result<(), String> {
    let args: Vec<_> = env::args().collect();
    let help = "runner MODE; stdin n_hex (132..192-bit odd distinct semiprime); output MODE n p q wall_ns cpu_ns p_status q_status\nModes: retained1/2 stock1/2 msiqs1/2 flint1/2 qsieve1/2 parifactor1";
    if args.len() == 2 && args[1] == "--help" {
        println!("{help}");
        return Ok(());
    }
    if args.len() != 2 {
        return Err(help.into());
    }
    let mode = &args[1];
    let (kind, cap, library) = match mode.as_str() {
        "retained1" | "retained2" => (0, mode.ends_with('2'), "retained.dylib"),
        "stock1" | "stock2" => (0, mode.ends_with('2'), "stock.dylib"),
        "msiqs1" | "msiqs2" => (1, mode.ends_with('2'), "msiqs.dylib"),
        "flint1" | "flint2" => (2, mode.ends_with('2'), ""),
        "qsieve1" | "qsieve2" => (3, mode.ends_with('2'), ""),
        "parifactor1" => (4, false, ""),
        _ => return Err(help.into()),
    };
    let refs = env::var("PAIRPROOF_REFERENCES").unwrap_or_else(|_| "/private/tmp/parallel-ref-01".into());
    let provider = CString::new(Path::new(&refs).join(library).as_os_str().as_encoded_bytes()).unwrap();
    let a4 = CString::new(env::var("A4PAIR_LIB").unwrap_or_else(|_| {
        "/private/tmp/pairproof-a4-01/liba4pair.dylib".into()
    })).unwrap();
    if unsafe { wide_prepare(kind, if cap {2} else {1}, provider.as_ptr(), a4.as_ptr()) } != 1 {
        return Err("unable to initialize selected backend or A4".into());
    }
    let mut stdout = io::stdout().lock();
    for line in io::stdin().lock().lines() {
        let input = line.map_err(|e| e.to_string())?;
        let n = input.trim();
        if n.is_empty() {
            continue;
        }
        let cpu = unsafe { wide_cpu_ns() };
        let start = Instant::now();
        if !(33..=48).contains(&n.len()) || n.starts_with('0') || !n.bytes().all(|b| b.is_ascii_hexdigit()) {
            return Err("expected a 132..192-bit odd modulus in hexadecimal".into());
        }
        let hex = CString::new(n).unwrap();
        let (mut p, mut q) = ([0; 49], [0; 49]);
        let (mut pv, mut qv) = (-1, -1);
        let result = unsafe { wide_solve(hex.as_ptr(), p.as_mut_ptr(), q.as_mut_ptr(), &mut pv, &mut qv) };
        let elapsed = start.elapsed().as_nanos();
        let used = unsafe { wide_cpu_ns() } - cpu;
        if result != 1 {
            return Err(format!("{mode} {n}: request failed (code {result}, A4 {pv}/{qv})"));
        }
        let p = unsafe { CStr::from_ptr(p.as_ptr()) }.to_str().unwrap();
        let q = unsafe { CStr::from_ptr(q.as_ptr()) }.to_str().unwrap();
        writeln!(stdout, "{mode}\t{n}\t{p}\t{q}\t{elapsed}\t{used}\t{pv}\t{qv}").map_err(|e| e.to_string())?;
        stdout.flush().map_err(|e| e.to_string())?;
    }
    Ok(())
}

fn main() {
    if let Err(message) = run() {
        eprintln!("{message}");
        std::process::exit(2);
    }
}
