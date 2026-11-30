"""Compile the scalar Rust/GMP library next to the archived comparison providers."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
OUT=Path("/private/tmp/smooth-adaptive")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    out=OUT/"libsa_kernel.dylib"
    gmp=Path(os.environ.get("GMP_LIB","/opt/homebrew/opt/gmp/lib"))
    reference=OUT/"libsa_ref.dylib"
    if not reference.exists():
        raise SystemExit("Build the archived references with ref_build.py first")
    command=["rustc","--edition","2021","--crate-type=cdylib","-C","opt-level=3","-C","panic=abort",
             "-C","target-cpu=generic","-C","no-vectorize-loops","-C","no-vectorize-slp",
             "-L","native="+str(gmp),"-L","native="+str(OUT),
             "-C","link-arg=-Wl,-install_name,@loader_path/libsa_kernel.dylib","-C","link-arg=-Wl,-rpath,@loader_path",
             str(HERE/"kernel.rs"),"-o",str(out)]
    subprocess.run(command,check=True)
    rustc=subprocess.check_output(["rustc","--version"],text=True).strip()
    pins=dict(command=command,rustc=rustc,sha256={name:sha(path) for name,path in
              [("kernel",out),("references",reference),("kernel.rs",HERE/"kernel.rs"),("interval.rs",HERE/"interval.rs"),
               ("builder",Path(__file__)),("gmp",gmp/"libgmp.dylib")]})
    (HERE/"kernel_build.json").write_text(json.dumps(pins,indent=2)+"\n")
    print(pins["sha256"]["kernel"])


if __name__=="__main__":
    main()
