// Rounded score shifts from the frozen harmonic norm reference of the A family.
#[no_mangle]
pub unsafe extern "C" fn geometry_offsets(da:f64,b:f64,c:f64,half:u32,
                                            scale:f64,out:*mut i8) {
    let out=unsafe { std::slice::from_raw_parts_mut(out,32) };
    let length=2*u64::from(half);
    let mut norms=[0.0_f64;32];
    let mut inverse=0.0;
    for (j,v) in norms.iter_mut().enumerate() {
        let lo=(j as u64)*length/32;
        let hi=(j as u64+1)*length/32;
        let x=(lo+hi-1) as f64*0.5-f64::from(half);
        *v=((da*x+2.0*b)*x+c).abs().max(1.0);
        inverse+=(hi-lo) as f64 / *v;
    }
    inverse/=length as f64;
    for (j,v) in norms.iter().enumerate() {
        out[j]=(scale*(v*inverse).ln()).round().clamp(-6.0,6.0) as i8;
    }
}
