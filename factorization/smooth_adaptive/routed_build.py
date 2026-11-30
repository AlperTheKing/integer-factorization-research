"""Attach the fixed width/support rule to the unchanged certified-quotient solver."""
import json
from pathlib import Path
import shutil
import subprocess

from kernel_build import HERE, OUT, sha


def once(s, old, new):
    if s.count(old)!=1: raise ValueError(old)
    return s.replace(old,new)


def main():
    build=json.loads((HERE/"kernel_build.json").read_text())
    assert sha(HERE/"kernel.rs")==build["sha256"]["kernel.rs"]
    s=(HERE/"kernel.rs").read_text()
    s=once(s,"mod interval;","mod interval;\ninclude!(\"route_rule.rs\");")
    s=once(s,"if method > 4 {","if method > 5 {")
    marker="        Some(Self {\n            method,\n            routes:"
    s=once(s,marker,"""        if method==5 {
            refs[0]=unsafe { sa_ref_new(3) };
            if refs[0].is_null() { return None; }
        }
"""+marker)
    pos="        if self.method == 2 {\n            let use_carry"
    s=once(s,pos,"""        let cap=if self.method==5 {
            if !route_certified(unsafe { &*n }) {
                self.routes[1]+=1;
                if n==residual {
                    self.odd.copy(n);
                    return unsafe { sa_ref_extract(self.refs[0],self.odd.p(),exp.as_mut_ptr(),residual,1) }==1;
                }
                return unsafe { sa_ref_extract(self.refs[0],n,exp.as_mut_ptr(),residual,1) }==1;
            }
            self.routes[0]+=1;
            1
        } else { cap };
"""+pos)
    # The certified implementation's exact interval branch is method 4.
    s=once(s,"self.work.work(self.method, &self.plan, 0,","self.work.work(if self.method==5 {4} else {self.method}, &self.plan, 0,")
    dest=OUT/"routed-src"
    dest.mkdir(exist_ok=True)
    src=dest/"kernel.rs"
    src.write_text(s)
    for n in ("interval.rs","route_rule.rs"): shutil.copyfile(HERE/n,dest/n)
    cmd=[str(src) if t==str(HERE/"kernel.rs") else t.replace("libsa_kernel.dylib","libsa_routed.dylib")
         for t in build["command"]]
    subprocess.run(cmd,check=True)
    wide=dest/"wide.rs"
    wide.write_text(once((HERE/"kernel.rs").read_text(),"const FAST_LIMBS: usize = 64;",
                         "const FAST_LIMBS: usize = 128;"))
    wide_cmd=[str(wide) if t==str(HERE/"kernel.rs") else t.replace("libsa_kernel.dylib","libsa_wide.dylib")
              for t in build["command"]]
    subprocess.run(wide_cmd,check=True)
    (HERE/"routed_build.json").write_text(json.dumps(dict(command=cmd, parent=build["sha256"]["kernel.rs"],
        rule=sha(HERE/"route_rule.rs"),derived=sha(src),binary=sha(OUT/"libsa_routed.dylib"),
        wide_command=wide_cmd,wide_source=sha(wide),wide_binary=sha(OUT/"libsa_wide.dylib")),indent=2)+"\n")


if __name__=="__main__": main()
