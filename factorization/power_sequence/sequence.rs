//! Compose the two frozen factor probes without altering either search budget.
use std::env;
use std::ffi::{c_char, c_int, c_void, CString, OsStr};
use std::os::unix::ffi::OsStrExt;
use std::sync::OnceLock;

#[repr(C)]
pub struct Mpz {
    alloc: c_int,
    size: c_int,
    limbs: *mut c_void,
}

type Init = unsafe extern "C" fn(u32) -> c_int;
type Probe = unsafe extern "C" fn(*mut Mpz, *const Mpz, u32) -> c_int;

#[cfg_attr(not(target_vendor = "apple"), link(name = "dl"))]
unsafe extern "C" {
    fn dlopen(path: *const c_char, flags: c_int) -> *mut c_void;
    fn dlsym(handle: *mut c_void, name: *const c_char) -> *mut c_void;
    fn dlclose(handle: *mut c_void) -> c_int;
}

struct Library(*mut c_void);

impl Library {
    fn open(path: &OsStr) -> Option<Self> {
        #[cfg(target_vendor = "apple")]
        const FLAGS: c_int = 2 | 4; // RTLD_NOW | RTLD_LOCAL on Darwin.
        #[cfg(not(target_vendor = "apple"))]
        const FLAGS: c_int = 2; // RTLD_NOW | RTLD_LOCAL on Linux.
        let path = CString::new(path.as_bytes()).ok()?;
        let handle = unsafe { dlopen(path.as_ptr(), FLAGS) };
        if handle.is_null() { None } else { Some(Self(handle)) }
    }

    fn entries(&self) -> Option<(Init, Probe)> {
        let init = unsafe { dlsym(self.0, c"pp_hidden_init_mode".as_ptr()) };
        let probe = unsafe { dlsym(self.0, c"pp_hidden".as_ptr()) };
        if init.is_null() || probe.is_null() {
            return None;
        }
        // Both signatures are the public pp_hidden ABI of the pinned providers.
        Some(unsafe { (std::mem::transmute::<*mut c_void, Init>(init),
                       std::mem::transmute::<*mut c_void, Probe>(probe)) })
    }
}

impl Drop for Library {
    fn drop(&mut self) {
        unsafe { dlclose(self.0); }
    }
}

struct Stages {
    image: Probe,
    brent: Probe,
}

static STAGES: OnceLock<Option<Stages>> = OnceLock::new();

fn stages() -> Option<&'static Stages> {
    STAGES.get_or_init(|| {
        let image_path = env::var_os("SEQUENCE_IMAGE_LIB")
            .unwrap_or_else(|| env!("SEQUENCE_DEFAULT_IMAGE").into());
        let brent_path = env::var_os("SEQUENCE_BRENT_LIB")
            .unwrap_or_else(|| env!("SEQUENCE_DEFAULT_BRENT").into());
        let image = Library::open(&image_path)?;
        let brent = Library::open(&brent_path)?;
        let (init_image, image_probe) = image.entries()?;
        let (init_brent, brent_probe) = brent.entries()?;
        if unsafe { init_image(2) } != 1 || unsafe { init_brent(0) } != 1 {
            return None;
        }
        // These code pointers and their provider state live until process exit.
        std::mem::forget(image);
        std::mem::forget(brent);
        Some(Stages { image: image_probe, brent: brent_probe })
    }).as_ref()
}

#[no_mangle]
pub extern "C" fn pp_hidden_init_mode(mode: u32) -> c_int {
    if mode <= 1 && stages().is_some() { 1 } else { -1 }
}

#[inline(always)]
unsafe fn run<const TRACE: bool>(
    out: *mut Mpz, n: *const Mpz, mode: u32, status: *mut c_int,
) -> c_int {
    if TRACE {
        *status = -2;
        *status.add(1) = -2;
    }
    if out.is_null() || n.is_null() || (*n).size <= 0 || mode > 1 {
        return -1;
    }
    let Some(s) = stages() else { return -1 };
    let ((first, a), (second, b)) = if mode == 0 {
        ((s.image, 2), (s.brent, 0))
    } else {
        ((s.brent, 0), (s.image, 2))
    };
    let x = first(out, n, a);
    if TRACE { *status = x; }
    if x != 0 {
        return x;
    }
    let y = second(out, n, b);
    if TRACE { *status.add(1) = y; }
    y
}

/// A success returns the first actual proper divisor found; a miss returns 0.
/// Invalid arguments and backend errors propagate to the full driver.
#[no_mangle]
pub unsafe extern "C" fn pp_hidden(out: *mut Mpz, n: *const Mpz, mode: u32) -> c_int {
    run::<false>(out, n, mode, std::ptr::null_mut())
}

/// Out-of-band replay. status contains the ordered return codes; -2 means skipped.
#[no_mangle]
pub unsafe extern "C" fn pp_sequence_replay(
    out: *mut Mpz, n: *const Mpz, mode: u32, status: *mut c_int,
) -> c_int {
    if status.is_null() { return -1; }
    run::<true>(out, n, mode, status)
}
