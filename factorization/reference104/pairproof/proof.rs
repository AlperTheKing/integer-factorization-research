//! Exact order certificates on both neighbours of a positive integer.
use std::ffi::c_int;

#[repr(C)]
#[derive(Clone, Copy, Default)]
struct Words { hi: u64, lo: u64 }
impl From<u128> for Words {
    fn from(n:u128) -> Self { Self { hi:(n >> 64) as u64, lo:n as u64 } }
}
extern "C" {
    fn proof_screen(n: Words) -> c_int;
    fn proof_full(n: Words) -> c_int;
    fn proof_word_factors(n: u64, primes: *mut u64) -> usize;
    fn proof_witness(n: Words, plus: c_int, base: u64, exps:*const Words, count:usize) -> i64;
}

const fn primes() -> [u16; 309] {
    let mut out = [0; 309];
    let mut count = 0;
    let mut n = 2;
    while count < out.len() {
        let mut j = 0;
        while j < count && out[j]*out[j] <= n && n % out[j] != 0 { j+=1; }
        if j==count || out[j]*out[j]>n { out[count]=n; count+=1; }
        n+=1;
    }
    out
}
const SMALL:[u16;309]=primes();
#[derive(Clone, Copy)]
struct Component { prime:u128, power:u128 }

fn take(remainder:&mut u128, p:u128, parts:&mut Vec<Component>) {
    let mut power=1;
    while *remainder % p == 0 { *remainder/=p; power*=p; }
    if power>1 { parts.push(Component{prime:p,power}); }
}

fn components(order:u128, depth:u8) -> Vec<Component> {
    let mut rem=order;
    let mut parts=Vec::with_capacity(12);
    for &p in &SMALL {
        if rem == 1 {break}
        take(&mut rem,p as u128,&mut parts);
    }
    if rem>1 {
        if rem<=u64::MAX as u128 {
            let mut primes=[0u64;16];
            let count=unsafe{ proof_word_factors(rem as u64,primes.as_mut_ptr()) };
            for &q in &primes[..count] { take(&mut rem,q as u128,&mut parts); }
        } else if matches!(attempt(rem,depth+1),Some(true)) {
            parts.push(Component{prime:rem,power:rem});
        }
    }
    parts.sort_unstable_by(|a,b|b.power.cmp(&a.power));
    parts
}

// Every prime divisor is +1 modulo f on the minus side, or +/-1 on the
// plus side. A composite therefore has a representation (a*f+1)(b*f+s),
// s = +1 or -1 respectively, with positive a,b when f>2.
fn excludes_split(n:u128, f:u128, plus:bool) -> bool {
    if f<=2 {return false;}
    if f-1>n/(f-1) {return true;}
    // a,b <= (n+1)/(f*(f-1))+1, including the factor with residue -1.
    let bound=((n+1)/f)/(f-1)+1;
    if bound>f*4 {return false;}
    let cap=bound as i128;
    let m=if plus {(n+1)/f} else {(n-1)/f};
    let step=f as i128;
    let lo=if plus {-cap} else {0};
    let hi=if plus {cap} else {2*cap};
    let mut d=lo+((m%f) as i128-lo).rem_euclid(step);
    while d<=hi {
        let diff=m as i128-d;
        if diff>0 {
            let product=diff/step;
            let disc=if plus {d*d+4*product} else {d*d-4*product};
            if disc>=0 {
                let root=(disc as u128).isqrt();
                if root*root==disc as u128 {return false;}
            }
        }
        d+=step;
    }
    true
}

fn prove_side(n:u128,plus:bool,depth:u8)->Option<bool> {
    let order=if plus {n+1} else {n-1};
    let parts=components(order,depth);
    let mut product=1;
    let mut count=0;
    for part in &parts {
        product*=part.power;
        count+=1;
        if excludes_split(n,product,plus) {break}
    }
    if !excludes_split(n,product,plus) {return None;}
    let exps:Vec<Words>=parts.iter().take(count).map(|p|(order/p.prime).into()).collect();
    let full=(1u64<<count)-1;
    let mut flags=0;
    for base in 2..=12 {
        let bits=unsafe {proof_witness(n.into(),plus as c_int,base,exps.as_ptr(),count)};
        if bits<0 {return Some(false);}
        // On the torus use one trace for all selected prime powers, so the
        // split/inert sign at any prime divisor is common to all witnesses.
        if plus {flags=bits as u64;} else {flags|=bits as u64;}
        if flags==full {return Some(true);}
    }
    None
}

fn attempt(n:u128,depth:u8)->Option<bool> {
    let screen=unsafe{proof_screen(n.into())};
    if screen>=0 {return Some(screen==1);}
    if depth>1 || n>=1u128<<112 {return None;}
    prove_side(n,false,depth).or_else(||prove_side(n,true,depth))
}

#[no_mangle]
pub extern "C" fn pairproof_prime(hi:u64,lo:u64)->c_int {
    let n=(u128::from(hi)<<64)|u128::from(lo);
    match attempt(n,0) {
        Some(v)=>v as c_int,
        None=>unsafe{proof_full(n.into())},
    }
}
