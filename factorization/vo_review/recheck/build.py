import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess

HERE=Path(__file__).resolve().parent
SOURCE="05d3c82c6acda36401aa772d2aa1000aca8f605340ff77c9ccfbb9178d05e2e4"
HEADER="2a794a45707c4a134f80bba8e76b59a19ce2f86fcc089c1048a3279871bb90d1"
GATE="if (q64 > 1 && approx_log15_u64(q64) - S_rem > max_cof_log15) continue;"
PRE="if (approx_log15_u128(Q) - S_rem - small_est > max_cof_log15) continue;"

def transform(original, disabled, traced):
    assert original.count(GATE)==2 and original.count(PRE)==1
    if not traced:
        return original.replace(GATE, "/* Late residual-log gate disabled. */") if disabled else original
    text=original.replace('#include "vo_siqs128.h"', '''#include "vo_siqs128.h"
#include <string.h>
static uint64_t trace_counts[17], first_rescue[10];
void trace_reset(void){memset(trace_counts,0,sizeof(trace_counts));memset(first_rescue,0,sizeof(first_rescue));}
void trace_get(uint64_t* out,uint64_t* wit){memcpy(out,trace_counts,sizeof(trace_counts));memcpy(wit,first_rescue,sizeof(first_rescue));}
''')
    for token, idx in [('if (stats) memset(stats, 0, sizeof(*stats));',0),
                       ('if (stats) stats->families++;',1),('if (stats) stats->polys++;',2)]:
        assert text.count(token)==1
        text=text.replace(token,f'trace_counts[{idx}]++; '+token)
    decl="int ridx = ctx->n_rels++;"
    assert text.count(decl)==2
    parts=text.split(GATE)
    for branch in range(2):
        base=3+branch*7
        replace=f'''const int log_q=approx_log15_u64(q64);
            const int flagged=q64>1 && log_q-S_rem>max_cof_log15;
            const uint64_t initial_q=q64;
            const int initial_s=S_rem;
            if(flagged) trace_counts[{base}]++;
            '''
        if not disabled:
            replace+='if(flagged) continue;'
        parts[branch]=parts[branch]+replace
        assert parts[branch+1].count(decl)==1
        parts[branch+1]=parts[branch+1].replace(decl,f'''
            int kind=lp2>1 ? 2 : lp1>1 ? 1 : 0;
            trace_counts[{base+1}+kind]++;
            if(flagged){{
                trace_counts[{base+4}+kind]++;
                if(!first_rescue[0]){{
                    first_rescue[0]={branch+1}; first_rescue[1]=initial_q; first_rescue[2]=log_q;
                    first_rescue[3]=initial_s; first_rescue[4]=max_cof_log15; first_rescue[5]=lp1;
                    first_rescue[6]=lp2; first_rescue[7]=(uint64_t)(int64_t)x;
                    first_rescue[8]=trace_counts[2];first_rescue[9]=pos;
                }}
            }}
            '''+decl)
    return ''.join(parts)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--source',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--a4',type=Path,required=True,help='Directory containing liba4pair.dylib')
    args=ap.parse_args()
    src,out,a4=args.source.resolve(),args.out.resolve(),args.a4.resolve()
    assert out!=src and src not in out.parents
    out.mkdir(parents=True,exist_ok=True)
    c,h=src/'vo_siqs128.c',src/'vo_siqs128.h'
    assert sha256(c.read_bytes()).hexdigest()==SOURCE and sha256(h.read_bytes()).hexdigest()==HEADER
    shutil.copy2(h,out/h.name)
    for name,disabled,traced in [('base',False,False),('open',True,False),('trace_base',False,True),('trace_open',True,True)]:
        copy=out/(name+'.c')
        copy.write_text(transform(c.read_text(),disabled,traced))
        subprocess.run(['clang','-O3','-DNDEBUG','-fno-vectorize','-fno-slp-vectorize','-dynamiclib',
                        str(copy),str(HERE/'bridge.c'),'-I',str(out),'-L',str(a4),'-la4pair',
                        '-Wl,-rpath,'+str(a4),'-lm','-o',str(out/('lib'+name+'.dylib'))],check=True)

if __name__=='__main__': main()
