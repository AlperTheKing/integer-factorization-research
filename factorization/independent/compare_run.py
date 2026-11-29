"""Compare frozen factor callbacks and a shared verified MPQS fallback."""
import argparse
import csv
import ctypes
import hashlib
import importlib.util
import random
import sys
from pathlib import Path
from time import perf_counter_ns, process_time_ns
from compare_roster import header,validate_files,hash_file

U64=ctypes.c_uint64
PAIR=U64*2
U64MAX=(1<<64)-1


def bind(lib,name,args,result):
    f=getattr(lib,name)
    f.argtypes=args
    f.restype=result
    return f


class Native:
    def __init__(self,location):
        self.library=ctypes.CDLL(str(location.resolve()))
        ptr=ctypes.c_void_p
        pair=ctypes.POINTER(U64)
        self.create=bind(self.library,"comparison_create",[],ptr)
        self.free=bind(self.library,"comparison_free",[ptr],None)
        self.factor=bind(self.library,"comparison_classical",[ptr,U64,U64,pair],ctypes.c_int)
        self.one=bind(self.library,"comparison_verify",[U64,U64,U64,pair],ctypes.c_int)
        self.two=bind(self.library,"comparison_proved_pair",[U64,U64,U64,U64,pair],ctypes.c_int)
        self.miss=bind(self.library,"comparison_miss",[U64,U64],U64)


def load_candidate(kind,path,entry,expected_hash=None):
    if kind=="native":
        if expected_hash is not None and hash_file(path)!=expected_hash:
            raise ValueError("native artifact changed before load")
        lib=ctypes.CDLL(str(path.resolve()))
        fun=bind(lib,entry,[U64,U64],U64)
        initialize=bind(lib,entry+"_init",[],None) if hasattr(lib,entry+"_init") else None
        clear=bind(lib,entry+"_clear",[],None) if hasattr(lib,entry+"_clear") else None
        return (lambda n:fun(n>>64,n&U64MAX)),initialize,clear
    if kind=="python":
        source=path.read_bytes()
        if expected_hash is not None and hashlib.sha256(source).hexdigest()!=expected_hash:
            raise ValueError("Python artifact changed before load")
        modname="frozen_compare_"+hashlib.sha256(str(path.resolve()).encode()).hexdigest()[:12]
        spec=importlib.util.spec_from_file_location(modname,path)
        if spec is None or spec.loader is None: raise ValueError("invalid Python source")
        module=importlib.util.module_from_spec(spec)
        sys.modules[modname]=module
        # Bind the executed source to its digest even if a timestamp-valid .pyc exists.
        exec(compile(source,str(path),"exec"),module.__dict__)
        return getattr(module,entry),getattr(module,entry+"_init",None),getattr(module,entry+"_clear",None)
    raise ValueError("unsupported candidate language")


class Service:
    def __init__(self,lib,callback):
        self.native=lib
        self.ctx=lib.create()
        if not self.ctx: raise MemoryError("native context")
        self.output=PAIR()
        self.callback=callback

    def close(self):
        self.native.free(self.ctx)

    def run(self,n):
        hi,lo=n>>64,n&U64MAX
        refcode=0
        hit=0
        if self.callback is not None:
            result=self.callback(n)
            if type(result) is int and result!=0:
                if result<2 or result>U64MAX or not self.native.one(hi,lo,result,self.output):
                    raise ValueError(f"invalid claimed divisor on {n:x}")
                hit=1
            elif isinstance(result,(tuple,list)) and len(result)==2:
                if any(type(a) is not int or not 2<=a<=U64MAX for a in result) or not self.native.two(hi,lo,*result,self.output):
                    raise ValueError(f"invalid claimed pair on {n:x}")
                hit=1
            elif result is not None and (type(result) is not int or result!=0):
                raise ValueError("expected a factor, a pair, zero or None")
        if not hit:
            refcode=self.native.factor(self.ctx,hi,lo,self.output)
            if refcode not in (1,2): raise ValueError(f"native factorization failed on {n:x}")
        return self.output[0],self.output[1],hit,int(refcode==2)


def read_cases(manifest,native,check_only):
    with manifest.open() as f:
        data=list(csv.DictReader(f,delimiter="\t"))
    cases=[]
    for r in data:
        n,p,q=(int(r[k],16) for k in ("n_hex","p_hex","q_hex"))
        panel,ident,bits=(int(r[k]) for k in ("panel","id","bits"))
        if p>=q or not 72<=bits<=104 or n.bit_length()!=bits or p*q!=n or not native.two(n>>64,n&U64MAX,p,q,PAIR()):
            raise ValueError("incorrect factor labels or width")
        cases.append((panel,ident,bits,n,p,q))
    if not cases or len({r[3] for r in cases})!=len(cases):
        raise ValueError("duplicate or empty manifest")
    if not check_only and (len(cases)!=132 or {(r[0],r[1],r[2]) for r in cases}!=
                           {(panel,i,72+i%33) for panel in (1,2) for i in range(66)}):
        raise ValueError("incomplete blind panel")
    return cases


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("reference",type=Path)
    ap.add_argument("manifest",type=Path)
    ap.add_argument("--candidate",nargs=4,metavar=("NAME","KIND","FILE","ENTRY"),action="append",default=[])
    run_mode=ap.add_mutually_exclusive_group()
    run_mode.add_argument("--roster",type=Path,help="frozen JSON roster for a final run")
    run_mode.add_argument("--exploratory",action="store_true",help="time an explicitly non-final public comparison")
    ap.add_argument("--check-only",action="store_true",help="validate outputs once, without clocks")
    a=ap.parse_args()
    sys.dont_write_bytecode=True
    if a.roster:
        a.candidate,record=validate_files(a.roster,a.reference,a.candidate,
                                          "check-only" if a.check_only else "final")
    elif not (a.check_only or a.exploratory):
        ap.error("timing requires --roster for the final run, or --exploratory for a public comparison")
    else:
        record={"mode":"check-only" if a.check_only else "exploratory"}
    print(header(record))
    frozen={c["name"]:c["sha256"] for c in record.get("candidates",[])}
    native=Native(a.reference)
    if a.roster and hash_file(a.reference)!=record["reference_sha256"]:
        raise ValueError("reference artifact changed during initialization")
    cases=read_cases(a.manifest,native,a.check_only)
    callbacks={"classical":None,"empty-native":lambda n:native.miss(n>>64,n&U64MAX)}
    if any(kind=="python" for _,kind,_,_ in a.candidate):
        callbacks["empty-python"]=lambda n:None
    services={}
    cleanup=[]
    try:
        for name,kind,source,entry in a.candidate:
            if name in callbacks or name=="conditioner" or not name or any(c.isspace() for c in name):
                raise ValueError("invalid candidate name")
            path=Path(source)
            start=perf_counter_ns()
            callbacks[name],initialize,clear=load_candidate(kind,path,entry,frozen.get(name))
            elapsed=perf_counter_ns()-start
            start=perf_counter_ns()
            if initialize: initialize()
            init_ns=perf_counter_ns()-start
            if clear: cleanup.append(clear)
            actual=hash_file(path)
            if name in frozen and actual!=frozen[name]: raise ValueError(f"{name} changed during initialization")
            print(f"# candidate={name} source_sha256={actual} kind={kind} load_ns={elapsed} init_ns={init_ns}")
        for name,callback in [("conditioner",None),*callbacks.items()]:
            start=perf_counter_ns()
            services[name]=Service(native,callback)
            print(f"# context={name} init_ns={perf_counter_ns()-start}")
        names=list(callbacks)
        w=csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
        w.writerow("panel id bits n_hex method sweep prime1_hex prime2_hex candidate_hit flint_fallback wall_ns cpu_ns".split())
        for rep in range(1 if a.check_only else 7):
            order=list(range(len(cases)))
            random.Random(831521+rep).shuffle(order)
            for j in order:
                panel,ident,bits,n,p,q=cases[j]
                for s in range(len(names)):
                    m=(j+rep+(s if (j+rep)%2==0 else -s))%len(names)
                    name=names[m]
                    if a.check_only:
                        u,v,hit,flint=services[name].run(n)
                        wall=cpu=0
                    else:
                        if services["conditioner"].run(n)[:2]!=(p,q): raise ValueError("conditioning failed")
                        c=process_time_ns()
                        start=perf_counter_ns()
                        u,v,hit,flint=services[name].run(n)
                        wall=perf_counter_ns()-start
                        cpu=process_time_ns()-c
                    if (u,v)!=(p,q): raise ValueError("unexpected factorization")
                    if rep or a.check_only:
                        w.writerow([panel,ident,bits,f"{n:x}",name,rep,f"{u:x}",f"{v:x}",hit,flint,wall,cpu])
            sys.stdout.flush()
    finally:
        for srv in services.values(): srv.close()
        for clear in reversed(cleanup): clear()


if __name__=="__main__": main()
