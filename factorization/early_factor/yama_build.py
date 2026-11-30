"""Build one-worker complete Yamaquasi Auto with the pinned scalar dependencies."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tarfile

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
sys.path.insert(0,str(BASE/"reference104"))
from rustlib_build import REVISION,LOCK,WIDE,digest,packages

OUT=Path("/private/tmp/factor-power-dispatch/stock_tifa/early_yama")
SRC=Path("/private/tmp/asal-rust104-yamaquasi")
OLD=Path("/private/tmp/asal-yama-study1")
PORT=OLD/"portable"
VENDOR=OLD/"wide-0.7.33"
CARGO=Path("/private/tmp/yamaquasi-cargo-deps")
GMP=Path("/opt/homebrew/opt/gmp")

def confirm_portable():
    assert platform.machine() in ("arm64","aarch64")
    rev=subprocess.check_output(["git","-C",str(SRC),"rev-parse","HEAD"],text=True).strip()
    assert rev==REVISION and digest(SRC/"Cargo.lock")==LOCK
    subprocess.run(["git","-C",str(SRC),"diff","--quiet",rev,"--","src","Cargo.toml","Cargo.lock"],check=True)
    assert packages(PORT/"Cargo.lock")==packages(SRC/"Cargo.lock")
    manifest=(SRC/"Cargo.toml").read_text()
    assert (PORT/"Cargo.toml").read_text()==manifest+'\n[patch.crates-io]\nwide = { path = "../wide-0.7.33" }\n'
    original=[p for p in (SRC/"src").rglob("*.rs") if "bin" not in p.relative_to(SRC).parts]
    actual=[p for p in (PORT/"src").rglob("*.rs") if "bin" not in p.relative_to(PORT).parts]
    assert {p.relative_to(SRC) for p in original}=={p.relative_to(PORT) for p in actual}
    assert all(p.read_bytes()==(PORT/p.relative_to(SRC)).read_bytes() for p in original)
    pin,=CARGO.glob("registry/cache/*/wide-0.7.33.crate")
    assert digest(pin)==WIDE
    guards=0; checked=0; regular=set()
    with tarfile.open(pin,"r:*") as tf:
        for member in tf.getmembers():
            if not member.isfile(): continue
            rel=Path(member.name).relative_to("wide-0.7.33")
            contents=tf.extractfile(member).read()
            if str(rel).startswith("src/") and rel.suffix==".rs":
                contents,n=re.subn(rb'target_feature\s*=\s*"neon"',b"any()",contents)
                guards+=n
            assert contents==(VENDOR/rel).read_bytes(),rel
            regular.add(rel); checked+=1
    assert all(p.relative_to(VENDOR) in regular for p in VENDOR.rglob("*") if p.is_file())
    assert guards==211
    return dict(upstream=rev,upstream_lock=LOCK,wide_crate=WIDE,library_sources_checked=len(original),
                portable_neon_guard_replacements=guards,vendor_files_checked=checked)

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    trace=confirm_portable()
    pins=json.loads((OLD/"build.json").read_text())
    flags=pins["rustflags"]
    assert flags.startswith("-C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp")
    env=dict(os.environ,CARGO_HOME=str(CARGO),CARGO_TARGET_DIR=str(OUT/"cargo_target"),RUSTFLAGS=flags)
    cargo=["cargo","build","--release","--locked","--offline","-j1","--lib","--message-format=json"]
    log=subprocess.run(cargo,cwd=PORT,env=env,check=True,stdout=subprocess.PIPE,text=True)
    lines=[json.loads(s) for s in log.stdout.splitlines()]
    archives={r["target"]["name"]:Path(a) for r in lines if r.get("reason")=="compiler-artifact"
              for a in r["filenames"] if a.endswith(".rlib")}
    lib=archives["yamaquasi"]
    provider=OUT/"libyama_auto.dylib"
    args=["rustc","--edition=2021","--crate-type=cdylib","-C","opt-level=3",*flags.split(),
          "--extern","yamaquasi="+str(lib),*[item for path in sorted({p.parent for p in archives.values()}) for item in ("-L","dependency="+str(path))],str(HERE/"yama.rs"),
          "-C","link-arg=-Wl,-install_name,@loader_path/"+provider.name,"-o",str(provider)]
    subprocess.run(args,check=True)
    cflags=["clang","-O3","-std=c11","-fno-vectorize","-fno-slp-vectorize",
            "-I"+str(GMP/"include"),"-I"+str(BASE/"power_decomposition"),"-c",str(HERE/"yama_full.c"),"-o",str(OUT/"yama.o")]
    subprocess.run(cflags,check=True)
    foundation=BASE/"power_dispatch/tifa_build.json"
    base=json.loads(foundation.read_text())
    cmd=base["command"].copy()
    cmd[cmd.index(str(BASE/"power_dispatch/tifa_backend.c"))]=str(OUT/"yama.o")
    cmd[cmd.index(base["archive"])]=str(provider)
    cmd[-1]=str(OUT/"driver")
    subprocess.run(cmd,check=True)
    paths=[Path(__file__),HERE/"yama.rs",HERE/"yama_full.c",foundation,OUT/"yama.o",OUT/"driver",
           PORT/"Cargo.toml",PORT/"Cargo.lock",VENDOR/"Cargo.toml",provider,lib,OLD/"build.json",
           *(Path(s) for s in cmd if s.endswith(".c") or s.endswith(".a"))]
    trace.update(commands=[cargo,args,cflags,cmd],cargo_cwd=str(PORT),cargo_env={k:env[k] for k in
                 ("CARGO_HOME","CARGO_TARGET_DIR","RUSTFLAGS")},dependency_rlibs={k:digest(p) for k,p in archives.items()},
                 sha256={str(p):digest(p) for p in paths})
    (HERE/"yama_build.json").write_text(json.dumps(trace,indent=2)+"\n")
    print(OUT/"driver",digest(OUT/"driver"))

if __name__=="__main__":main()
