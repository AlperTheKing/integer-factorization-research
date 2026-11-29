"""Build scalar MPQS with native-score, dyadically compressed arithmetic progressions."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent/"cm104"))
sys.path.insert(0,str(HERE.parent/"lp104"))
from kmpqs_profile import PIN, replace_once
from multiplier_build import header, instrument


def add_progressions(source, v, followup=False):
    name="mpqs" if v==1 else "mpqs3"
    macro=name.upper()
    ctx=name+"_ctx_t"
    fields=f"""
  uint8_t stride_buf[32768+1];
  uint16_t stride_roots[2*{macro}_MAX_FBSIZE+2];
#ifdef STRIDE_AUDIT
  uint8_t stride_exact[65536];
#endif
"""
    source=replace_once(source,"} "+ctx+";",fields+"} "+ctx+";")
    sieve=f"static void {name}_sieve({ctx} *qs)"
    start=source.index(sieve)
    end=source.index("/* contribution of log |q(x)| */",start)
    tiny=source[start:end].replace(sieve,f"static void {name}_compressed({ctx} *qs,StrideLanes lanes)")
    paint=(HERE/"stride_paint.inc").read_text()
    extra=tiny+paint
    if followup:
        optimized=tiny.replace(name+"_compressed",name+"_inplace")+paint
        optimized=optimized.replace("lanes.shift, width=length>>shift","1, width=length>>1")
        optimized=optimized.replace("memset(qs->sievearray,0,length);","if (lanes.shift!=1 || lanes.count!=1) abort();")
        optimized=optimized.replace("qs->stride_buf","qs->sievearray").replace(
            "width+1>sizeof(qs->sievearray)","width>32768")
        optimized=optimized.replace("j=qs->sievebegin;j<qs->nFB","j=1;j<qs->nFB")
        optimized=optimized.replace("    stride_emit(qs->sievearray,qs->sievearray,width,r,shift);","")
        extra+=optimized
    where=f"static uint16_t {name}_evaluate("
    source=replace_once(source,where,extra+"\n"+where)
    a,b,c=(f"qs->{field}"+("_64" if v==3 else "") for field in ("A","twoB","C"))
    choose=f"""
    StrideLanes lanes={{0}};
    if (stride_mode) lanes=stride_classes({a},{b},{c},qs->disp,stride_level,stride_complement);
    if (stride_mode==STRIDE_COMPRESSED) {{
#ifdef STRIDE_AUDIT
      if (qs->sievelen>sizeof(qs->stride_exact)) abort();
      {name}_sieve(qs);
      memcpy(qs->stride_exact,qs->sievearray,qs->sievelen);
#endif
      {name}_compressed(qs,lanes);
    }} else {{
      {name}_sieve(qs);
      if (stride_mode==STRIDE_DENSE) {{
        unsigned mask=(1u<<lanes.shift)-1;
        for (unsigned j=0;j<qs->sievelen;++j)
          if ((j&mask)!=lanes.r[0] && (lanes.count==1 || (j&mask)!=lanes.r[1])) qs->sievearray[j]=0;
      }}
    }}
#ifdef STRIDE_AUDIT
    unsigned selected=stride_mode ? (qs->sievelen>>lanes.shift)*lanes.count : qs->sievelen;
    ++stride_stats.polys;
    stride_stats.selected+=selected;
    stride_stats.painted+=stride_mode==STRIDE_COMPRESSED ? selected : qs->sievelen;
#endif
"""
    source=replace_once(source,f"    {name}_sieve(qs);",choose)
    marker=f"    ev={name}_evaluate(qs);"
    source=replace_once(source,marker,marker+"\n#ifdef STRIDE_AUDIT\n    stride_stats.candidates+=ev;\n#endif")
    marker=f"  while (1) {{\n    if (!{name}_next_pol(qs))"
    preloop="#ifdef STRIDE_AUDIT\n  ++stride_stats.attempts;\n#endif\n"
    if followup:
        preloop+="  unsigned stride_serial=0;\n"
    source=replace_once(source,marker,preloop+marker)
    if followup:
        source=add_inplace_dispatch(source,name,ctx,choose,a,b)
    return '#include "stride.h"\n'+source


def add_inplace_dispatch(source,name,ctx,choose,a,b):
    start=source.index(f"static uint16_t {name}_evaluate(")
    end=source.index("  return qs->nsurvivors;\n}",start)+len("  return qs->nsurvivors;\n}")
    ev=source[start:end].replace(name+"_evaluate",name+"_inplace_evaluate").replace("qs->sievelen","(qs->sievelen>>1)")
    # Split the original scan's four-byte clipping groups at pairs of compact indices.
    at="  for (i=0; i<qs->nsurvivors; i++)"
    ev=replace_once(ev,at,"""  if (qs->nsurvivors>nmaxsurv-8) {
    unsigned keep=nmaxsurv-7, group=buffer[keep-1]>>1;
    while (keep<qs->nsurvivors && (buffer[keep]>>1)==group) ++keep;
    qs->nsurvivors=keep;
  }
"""+at)
    start=source.index(f"static void {name}_decompose(")
    end=source.index(f"static int {name}_matrix_init(",start)
    decompose=source[start:end].replace(name+"_decompose("+ctx+" *qs)",
        name+"_inplace_decompose("+ctx+" *qs,unsigned lane)")
    decompose=decompose.replace("qs->FB_start","qs->stride_roots").replace("qs->sievelen","(qs->sievelen>>1)")
    decompose=replace_once(decompose,"x=(short)(ind)-qs->disp;","x=(int)(2u*ind+lane)-(int)qs->disp;")
    source=source[:end]+ev+"\n"+decompose+source[end:]
    new_choose=choose.replace("stride_mode","current")
    new_choose=new_choose.replace("if (current==STRIDE_COMPRESSED)","if (current>=STRIDE_COMPRESSED)")
    new_choose=new_choose.replace(f"      {name}_compressed(qs,lanes);",
        f"      if (current==STRIDE_INPLACE) {name}_inplace(qs,lanes);\n      else {name}_compressed(qs,lanes);")
    new_choose=new_choose.replace("current==STRIDE_COMPRESSED ?","current>=STRIDE_COMPRESSED ?")
    new_choose="    ++stride_serial;\n    unsigned current=stride_every && !(stride_serial%stride_every) ? STRIDE_OFF : stride_mode;\n"+new_choose
    source=replace_once(source,choose,new_choose)
    marker=f"    ev={name}_evaluate(qs);"
    source=replace_once(source,marker,f"    ev=current==STRIDE_INPLACE ? {name}_inplace_evaluate(qs) : {name}_evaluate(qs);")
    marker="    stride_stats.candidates+=ev;"
    source=replace_once(source,marker,marker+f"""
    stride_stats.digest=(stride_stats.digest^(uint64_t){a})*UINT64_C(1099511628211);
    stride_stats.digest=(stride_stats.digest^(uint64_t){b})*UINT64_C(1099511628211);
    for (unsigned h=0;h<ev;++h) {{
      unsigned i=qs->rel_buffer[h][0];
      if (current==STRIDE_INPLACE) i=2*i+lanes.r[0];
      stride_stats.digest=(stride_stats.digest^i)*UINT64_C(1099511628211);
    }}""")
    marker=f"      {name}_decompose(qs);"
    return replace_once(source,marker,
        f"      if (current==STRIDE_INPLACE) {name}_inplace_decompose(qs,lanes.r[0]);\n      else {name}_decompose(qs);")


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out",type=Path)
    ap.add_argument("reference",type=Path)
    ap.add_argument("--followup",action="store_true")
    args=ap.parse_args()
    out,ref=args.out.resolve(),args.reference.resolve()
    src,gmp=(Path(os.environ[k]).resolve() for k in ("YAFU_SRC","GMP_PREFIX"))
    git=["git","-C",str(src)]
    if src==out or src in out.parents or subprocess.check_output([*git,"rev-parse","HEAD"],text=True).strip()!=PIN:
        raise ValueError("use a separate output directory and the pinned YAFU checkout")
    subprocess.run([*git,"diff","--quiet",PIN],check=True)
    out.mkdir(parents=True,exist_ok=True)
    (out/"moment_weights.h").write_text(header())
    up=src/"factor/kmpqs"
    cc=[os.getenv("CC","cc"),"-std=gnu11","-O3","-DNDEBUG","-DKMPQS_NO_SIMD"]
    cc+=["-I"+str(p) for p in (HERE,up,src/"arith/limb",src/"include",src/"ytools",gmp/"include")]
    extra=[]
    for v in (1,3):
        k=f"kmpqs{v}"
        local=out/(k+".c")
        local.write_text(add_progressions(instrument((up/local.name).read_text(),v),v,args.followup))
        for prefix in ("ad","silent"):
            flags=["-DSTRIDE_AUDIT"] if prefix=="ad" else []
            renames=[f"-D{k}_{s}={prefix}_{k}_{s}" for s in ("ctx_new","ctx_free","run","param","row")]
            target=str(out/(prefix+"_"+k+".o"))
            subprocess.run(cc+flags+renames+["-c",str(local),"-o",target],check=True)
            if prefix=="silent": extra.append(target)
    subprocess.run(cc+["-c",str(HERE/"stride_state.c"),"-o",str(out/"native_adic.o")],check=True)
    modes="stride_followup.h" if args.followup else "stride_modes.h"
    subprocess.run(["sh","bench_build.sh",str(ref),str(out),str(out/"bench"),str(HERE/modes),*extra],
                   cwd=HERE.parent/"adic104",check=True)


if __name__=="__main__": main()
