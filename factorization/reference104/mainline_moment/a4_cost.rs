// Measure two real GMP-backed A4 calls with both input integers already resident.
use std::ffi::{c_char, c_int, c_ulong, c_void, CString};
use std::time::Instant;

#[repr(C)]
struct Mpz {
    allocated: c_int,
    size: c_int,
    limbs: *mut c_ulong,
}

#[link(name="gmp")]
extern "C" {
    fn __gmpz_init(value: *mut Mpz);
    fn __gmpz_set_str(value: *mut Mpz, text: *const c_char, base: c_int) -> c_int;
    fn __gmpz_clear(value: *mut Mpz);
}

extern "C" {
    fn dlopen(file: *const c_char, flags: c_int) -> *mut c_void;
    fn dlsym(handle: *mut c_void, name: *const c_char) -> *mut c_void;
}

impl Mpz {
    fn from_hex(hex: &str) -> Self {
        let text=CString::new(hex).unwrap();
        let mut n=Self { allocated:0, size:0, limbs:std::ptr::null_mut() };
        unsafe {
            __gmpz_init(&mut n);
            assert_eq!(__gmpz_set_str(&mut n,text.as_ptr(),16),0);
        }
        n
    }
}
impl Drop for Mpz {
    fn drop(&mut self) { unsafe { __gmpz_clear(self) } }
}

type A4=unsafe extern "C" fn(*const Mpz) -> c_int;
struct Case {
    n:String, p:Mpz, q:Mpz,
}
fn main() {
    let args:Vec<_>=std::env::args().collect();
    assert_eq!(args.len(),3);
    let dll=CString::new(args[1].as_str()).unwrap();
    let entry=CString::new("a4pair_mpz").unwrap();
    let verdict:A4=unsafe {
        let handle=dlopen(dll.as_ptr(),2);
        assert!(!handle.is_null(),"could not load A4");
        let ptr=dlsym(handle,entry.as_ptr());
        assert!(!ptr.is_null(),"missing GMP entry");
        std::mem::transmute(ptr)
    };
    let text=std::fs::read_to_string(&args[2]).unwrap();
    let mut lines=text.lines();
    assert_eq!(lines.next(),Some("seed\tbits\tgroup\tindex\tsigned_k\tn_hex\tp_hex\tq_hex"));
    let mut cases=Vec::new();
    let mut warm=Vec::new();
    for line in lines {
        let c:Vec<_> = line.split('\t').collect();
        assert_eq!(c.len(),8);
        let row=Case { n:c[5].to_owned(),p:Mpz::from_hex(c[6]),q:Mpz::from_hex(c[7]) };
        if c[2]=="warm" { warm.push(row) } else { cases.push(row) }
    }
    assert_eq!((cases.len(),warm.len()),(120,6));
    for row in &warm {
        let (pv,qv)=unsafe { (verdict(&row.p),verdict(&row.q)) };
        assert!(matches!(pv,1|2) && matches!(qv,1|2));
    }
    let count=cases.len();
    let mut records=Vec::with_capacity(count*9);
    for rep in 0..9 {
        for pos in 0..count {
            let step=if rep%2==0 { 37 } else { count-37 };
            let i=(13*rep+step*pos)%count;
            let row=&cases[i];
            let start=Instant::now();
            let (pv,qv)=unsafe { (verdict(&row.p),verdict(&row.q)) };
            let ns=start.elapsed().as_nanos();
            assert!(ns>0 && matches!(pv,1|2) && matches!(qv,1|2));
            records.push((rep,pos,i,ns,pv,qv));
        }
    }
    println!("repeat\tposition\tn_hex\twall_ns\tp_status\tq_status");
    for (rep,pos,i,ns,pv,qv) in records {
        println!("{}\t{}\t{}\t{}\t{}\t{}",rep,pos,cases[i].n,ns,pv,qv);
    }
}
