"""Replay two label-blind native dispatches with the same deterministic seed per input."""
import csv
import ctypes as C
import hashlib
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

here=Path(__file__).resolve().parent
src=Path(sys.argv[1]).resolve()
gmp=Path(os.environ.get("GMP_PREFIX","/opt/homebrew/opt/gmp"))
a4path=Path(os.environ.get("A4_LIB","/tmp/pairproof-a4-01"))/"liba4pair.dylib"
ec=src/"factor/gmp-ecm"
assert hashlib.sha256((ec/"microecm_edw.c").read_bytes()).hexdigest()=="0d4c1c4097c247f589002df0bf4ed3e57b7b6b01cdc915c35de1bcebdb8c5dd1"
assert hashlib.sha256((ec/"edw_tiny_v2.h").read_bytes()).hexdigest()=="ee1565d828a1b0177964e98ba8acf689afa6c45c12218f55ba0b7d6e48cf5a86"
s=(ec/"microecm_edw.c").read_text()
start=s.index("static uint64_t uedw_stage2_gen(")
end=s.index("/* the B2 = 25 B1 pair tables",start)
piece=s[start:end]
def edit(old,new):
    global piece
    assert piece.count(old)==1
    piece=piece.replace(old,new)
edit("    int i, j, k;","    ++sw_counts[0];\n    int A=30;\n    int i, j, k;")
edit("            uedw_pt nx;", "            A+=120;\n            uedw_pt nx;")
edit("        uint64_t tmp = MUL(acc, tt2);\n        if (tmp == 0)\n            break;", """        ++sw_counts[1];
        uint64_t tmp = MUL(acc,tt2);
        if (tmp==0) {
            ++sw_counts[2];
            uint64_t old_gcd=uedw_bingcd64(c->n,acc);
            if (old_gcd!=1) { ++sw_counts[3]; break; }
            ++sw_counts[4];
            if (tt2!=0) abort();
            sw_detail[0]=s2len; sw_detail[1]=A; sw_detail[2]=b;
            sw_detail[3]=P->X; sw_detail[4]=P->Z;
            sw_detail[5]=cv->a24n; sw_detail[6]=cv->a24d;
            if (sw_change==2) {
                if (P->Z==0) { ++sw_counts[7]; break; }
                ++sw_counts[8];
                continue;
            }
            uedw_pt s=sw_mulsmall(P,A+1,cv,c), t=sw_mulsmall(P,b+1,cv,c);
            if (!sw_valid(cur,c) || !sw_valid(Pb[uedw_map[b]],c) || !sw_valid(s,c) || !sw_valid(t,c)) {
                ++sw_counts[7];
                break;
            }
            uint64_t v=SUB(MUL(s.X,t.Z),MUL(t.X,s.Z));
            uint64_t d=uedw_bingcd64(c->n,v);
            sw_detail[7]=d;
            if (d>1 && d<c->n) { ++sw_counts[5]; if (sw_change) return v; }
            else { ++sw_counts[6]; }
            if (!sw_change) break;
            continue;
        }""")
instrumented=s[:start]+(here/"probe_fragment.c").read_text()+"\n"+piece+s[end:]

def seed(n):
    mask=(1<<64)-1
    z=(n+0x9e3779b97f4a7c15)&mask
    z=((z^(z>>30))*0xbf58476d1ce4e5b9)&mask
    z=((z^(z>>27))*0x94d049bb133111eb)&mask
    return z^(z>>31)

def factor(dll,n):
    state=C.c_uint64(seed(n))
    f=dll.getfactor_uecm_edw(n,1,C.byref(state))
    return f,state.value

with TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    (tmp/"copy.c").write_text(instrumented)
    def build(name,source):
        lib=tmp/f"{name}.dylib"
        cmd=["cc","-std=gnu11","-O3","-DNDEBUG","-dynamiclib","-fno-vectorize","-fno-slp-vectorize"]
        cmd.extend("-I"+str(p) for p in [ec,src/"arith/limb",src/"ytools",src/"include",gmp/"include"])
        subprocess.run(cmd+[str(source),str(ec/"micropm1.c"),"-L"+str(gmp/"lib"),"-lgmp","-o",str(lib)],check=True)
        dll=C.CDLL(str(lib))
        dll.getfactor_uecm_edw.argtypes=[C.c_uint64,C.c_int,C.POINTER(C.c_uint64)]
        dll.getfactor_uecm_edw.restype=C.c_uint64
        return dll
    pristine=build("pristine",ec/"microecm_edw.c")
    probe=build("probe",tmp/"copy.c")
    probe.sw_count.argtypes=[C.c_int]; probe.sw_count.restype=C.c_uint64
    probe.sw_get.argtypes=[C.c_int]; probe.sw_get.restype=C.c_uint64
    a4=C.CDLL(str(a4path)).a4pair_verdict
    a4.argtypes=[C.c_uint64,C.c_uint64]; a4.restype=C.c_int
    print("panel\tbits\tn\tmode\tfactor\tnative_factor\tstage2_calls\tcomparisons\tsaturations\told_proper\tcurrent_global\toriented_proper\toriented_trivial\tinvalid_xz\tskipped\ts2len\tA\tb\tQX\tQZ\tA24n\tA24d\torientation_gcd",flush=True)
    for panel,directory in [("primary",here/"../../../octahedral/wide"),("confirmation",here/"../bench")]:
        with (directory/"inputs.tsv").open() as f: inputs=list(csv.DictReader(f,delimiter="\t"))
        with (directory/"labels.tsv").open() as f: labels={int(r["n"]):(int(r["p"]),int(r["q"])) for r in csv.DictReader(f,delimiter="\t")}
        assert len(inputs)==len(labels)==144
        for row in inputs:
            n=int(row["n"])
            ref,ref_state=factor(pristine,n)
            assert ref in labels[n]
            for mode in [0,1,2]:
                probe.sw_reset(mode)
                d,state=factor(probe,n)
                assert state==ref_state
                if mode==0: assert d==ref
                assert d in labels[n] and n%d==0
                assert a4(0,d) in (1,2) and a4(0,n//d) in (1,2)
                nums=[probe.sw_count(i) for i in range(9)]
                assert nums[2]==nums[3]+nums[4] and nums[4]==sum(nums[5:])
                print(panel,row["bits"],n,mode,d,ref,*nums,*(probe.sw_get(i) for i in range(8)),sep="\t")
