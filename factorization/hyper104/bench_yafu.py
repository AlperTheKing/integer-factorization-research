"""Wrap the pinned upstream zFermat source, retaining its sieve and per-call table construction."""
from pathlib import Path
import argparse
import subprocess

PIN="aa04cda61605377f0bc1ea12c167d45aa9ebe0d0"

SHIM=r'''
#include "../batch104/experiment.h"
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
typedef struct { Word n, divisor; } Sink;
typedef struct {
    struct { mpz_t gmp_n; } div_obj;
    Sink *factors;
    int VFLAG,NUM_WITNESSES,LOGFLAG;
    const char *flogname;
} fact_obj_t;
static void add_to_factor_list(Sink *s,const mpz_t z,int v,int w,int unused)
{
    (void)v; (void)w; (void)unused;
    Word d=word_from_mpz(z);
    if (!s->divisor && d>1 && d<s->n && s->n%d==0) s->divisor=d;
}
/* Benchmark outputs are checked and completed by the common factoring service.
   The upstream primality call below is used only to choose the log text. */
#define is_mpz_prp(z,w) mpz_probab_prime_p(z,w)
#define logprint(...) ((void)0)
#define gmp_base10(z) 0
#define mpz_add_u64(z,x,y) mpz_add_ui(z,x,y)
'''

WRAP=r'''
Word bench_yafu(Word n,uint64_t first,unsigned terms)
{
    fact_obj_t f={0};
    Sink s={.n=n};
    f.factors=&s; f.NUM_WITNESSES=10;
    mpz_init(f.div_obj.gmp_n);
    word_to_mpz(f.div_obj.gmp_n,n);
    uint64_t start=first/2;
    if ((Word)start*start>n) --start;
    uint64_t max=(first+terms-1)/2;
    zFermat(max-start,1,&f);
    mpz_clear(f.div_obj.gmp_n);
    /* Upstream tests squareness again after a final wheel jump past its
       limit. Restrict the exposed split to this comparison's exact window. */
    if (s.divisor && s.divisor+n/s.divisor>first+terms-1) return 0;
    return s.divisor;
}
'''


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkout",type=Path); p.add_argument("output",type=Path)
    args=p.parse_args()
    if subprocess.check_output(["git","-C",str(args.checkout),"rev-parse","HEAD"],text=True).strip()!=PIN:
        raise ValueError("unexpected YAFU revision")
    src=subprocess.check_output(["git","-C",str(args.checkout),"show",f"{PIN}:factor/trialdiv.c"],text=True)
    src=src[src.index("#define setbit("):src.index("int sptestsqr(")]
    args.output.write_text(SHIM+src+WRAP)


if __name__=="__main__":
    main()
