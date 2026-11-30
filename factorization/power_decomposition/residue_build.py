"""Build the scalar residue splitter and pin its GMP and Rust sources."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("/tmp").resolve()/"power-decomposition")
    parser.add_argument("--gmp-lib", type=Path, default=os.environ.get("GMP_LIB", "/opt/homebrew/opt/gmp/lib"))
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    suffix = "dylib" if platform.system()=="Darwin" else "so"
    gmp = args.gmp_lib / ("libgmp." + suffix)
    limbs = ctypes.c_int.in_dll(ctypes.CDLL(str(gmp)), "__gmp_bits_per_limb").value
    if ctypes.sizeof(ctypes.c_ulong)!=8 or limbs!=64:
        raise RuntimeError("The GMP binding requires LP64 and 64-bit limbs")
    binary = args.out / ("libpp_hidden."+suffix)
    source = HERE/"residue.rs"
    image = HERE/"residue_image.rs"
    command = ["rustc","--edition=2021","--cfg","residue_image","--crate-type=cdylib",
               "-C","opt-level=3","-C","panic=abort","-C","target-cpu=generic",
               "-C","no-vectorize-loops","-C","no-vectorize-slp","-L","native="+str(args.gmp_lib),
               str(source),"-o",str(binary)]
    subprocess.run(command, check=True)
    lib = ctypes.CDLL(str(binary))
    lib.pp_hidden_bytes_mode.restype = ctypes.c_size_t
    lib.pp_hidden_count.restype = ctypes.c_size_t
    stats = {}
    for mode in range(3):
        assert lib.pp_hidden_init_mode(mode)==1
        stats[str(mode)] = {"bytes":lib.pp_hidden_bytes_mode(mode),
                            "direct_and_square_rules":lib.pp_hidden_count(mode, 0),
                            "distinct_source_moduli":lib.pp_hidden_count(mode, 1)}
    report = {"command":command, "compiler":subprocess.check_output(["rustc","-V"],text=True).strip(),
              "host":platform.machine(),"modes":stats,
              "sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in (binary,gmp,source,image,Path(__file__))}}
    (HERE/"residue_build.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))


if __name__ == "__main__":
    main()
