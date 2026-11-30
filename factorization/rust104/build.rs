#![forbid(unsafe_code)]
use std::{env, fs, path::PathBuf};

fn main() {
    println!("cargo::rustc-check-cfg=cfg(a4pair_native)");
    println!("cargo::rerun-if-changed=build.rs");
    println!("cargo::rerun-if-env-changed=A4PAIR_LIB");
    let Some(path) = env::var_os("A4PAIR_LIB") else {
        return;
    };
    let path = PathBuf::from(path);
    let target = env::var("CARGO_CFG_TARGET_OS").unwrap();
    assert!(
        matches!(target.as_str(), "macos" | "linux"),
        "A4PAIR_LIB requires a macOS or Linux target"
    );
    let library = fs::canonicalize(&path)
        .unwrap_or_else(|e| panic!("cannot open A4PAIR_LIB {}: {e}", path.display()));
    assert!(library.is_file(), "A4PAIR_LIB must name a shared library");
    let directory = library.parent().unwrap();
    println!("cargo::rerun-if-changed={}", path.display());
    println!("cargo::rerun-if-changed={}", library.display());
    println!("cargo::rustc-cfg=a4pair_native");
    println!("cargo::rustc-link-arg={}", library.display());
    for arg in ["-Xlinker", "-rpath", "-Xlinker"] {
        println!("cargo::rustc-link-arg={arg}");
    }
    println!("cargo::rustc-link-arg={}", directory.display());
}
