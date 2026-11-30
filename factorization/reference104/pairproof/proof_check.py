"""Check the divisor exclusion and count the exact routes on a labeled TSV."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import tempfile

here=Path(__file__).resolve().parent
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument("build",type=lambda s:Path(s).resolve())
ap.add_argument("inputs",type=Path)
a=ap.parse_args()
manifest=json.loads((a.build/"proof_build.json").read_text())
cmd=list(manifest["commands"][1])
source=here/"proof.rs"

# Append a read-only diagnostic to the exact source under test. Ordinary
# exports keep the public API small, and the timed binary is never rebuilt.
driver=r'''
fn main() {
    use std::io::{self,BufRead};
    let mut checked=0;
    for f in (3u128..=75).chain([1<<24,1<<50,(1<<54)-33]) {
        for a in 1..=64 {
            for b in 1..=64 {
                for plus in [false,true] {
                    let n=(a*f+1)*(if plus {b*f-1} else {b*f+1});
                    if n>=1u128<<112 {continue;}
                    assert!(!excludes_split(n,f,plus),"n={n} f={f} plus={plus}");
                    checked+=1;
                }
            }
        }
    }
    eprintln!("{checked} algebraically admissible true splits retained");
    for line in io::stdin().lock().lines() {
        let n=u128::from_str_radix(&line.unwrap(),16).unwrap();
        let screen=unsafe{proof_screen(n.into())};
        let route=if screen>=0 {"screen"}
            else if n>=1u128<<112 {"flint"}
            else if let Some(bit)=prove_side(n,false,0) {assert!(bit); "minus"}
            else if let Some(bit)=prove_side(n,true,0) {assert!(bit); "plus"}
            else {"flint"};
        assert_eq!(unsafe{proof_full(n.into())},1);
        println!("{route}");
    }
}
'''
with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp)
    src=folder/"probe.rs"
    src.write_text(source.read_text()+"\n"+driver)
    cmd[cmd.index("--crate-type=cdylib")]="--crate-type=bin"
    cmd[next(i for i,part in enumerate(cmd) if part.endswith("/proof.rs"))]=str(src)
    cmd.remove("link-arg=-Wl,-install_name,@rpath/libpairproof.dylib")
    # Drop its preceding -C after removing the argument.
    idx=next(i for i in range(len(cmd)-1) if cmd[i:i+2]==["-C","-C"])
    cmd.pop(idx)
    cmd[-1]=str(folder/"probe")
    subprocess.run(cmd,check=True)
    with a.inputs.open() as stream:
        rows=[row for row in csv.DictReader(stream,delimiter="\t") if row["panel"]!="warm"]
    data="".join(row[key]+"\n" for row in rows for key in ("p_hex","q_hex"))
    proc=subprocess.run([cmd[-1]],input=data,stdout=subprocess.PIPE,text=True,check=True)
    from collections import Counter
    types=proc.stdout.splitlines()
    assert len(types)==len(rows)*2
    print("smaller factor",dict(Counter(types[::2])))
    print("larger factor",dict(Counter(types[1::2])))
