"""Build matched merged and fixed-band TIFA diagnostics, or the timeable fixed-band executable."""
import argparse
import hashlib
from pathlib import Path
import subprocess
from build_variant import compile_objects, link
from fill_build import fill_source
from scan_build import scan_source
from tail_build import tail_source

HERE=Path(__file__).resolve().parent
FLAGS=['--edition=2021','-O','-C','target-cpu=generic','-C','no-vectorize-loops','-C','no-vectorize-slp']


def one(text, before, after):
    if text.count(before)!=1: raise ValueError(before)
    return text.replace(before,after)


def patched(sieve, solver):
    pos='siqs_sieve_t* alloc_siqs_sieve(mpz_t n,'
    sieve=one(sieve,pos,'''extern void tifa_crop_prepare(uint32_t*, uint32_t*, const uint32_t*, uint32_t, uint32_t, uint32_t);
extern void tifa_crop_fill(unsigned char*, uint32_t, uint32_t, const uint32_t*, const unsigned char*, const int32_t*, const int32_t*, const uint32_t*, const uint32_t*, uint32_t, uint32_t, const uint32_t*, uint32_t);
static _Thread_local bool crop_requested;
bool tifa_crop_request(bool on) { bool saved = crop_requested; crop_requested = on; return saved; }
static uint32_t crop_lo(uint32_t h) { return (uint32_t)((3*(uint64_t)h+7)/8); }
static uint32_t crop_hi(uint32_t h) { return (uint32_t)((7*(uint64_t)h+7)/8); }
static bool crop_on(siqs_sieve_t *s) {
    return single_rust_fill(s) && single_counts(s)[3*s->nprimes_no_buckets] != 0;
}
#ifdef TIFA_CROP_TRACE
static _Thread_local uint64_t stats[6];
void tifa_crop_receipt(uint64_t *out) { memcpy(out,stats,sizeof(stats)); memset(stats,0,sizeof(stats)); }
#endif
''' +pos)
    sieve=one(sieve,'(size_t)factor_base->length * sizeof(uint32_t)', '(3*(size_t)factor_base->length+1) * sizeof(uint32_t)')
    old='''    if (single_rust_fill(sieve))
        tifa_fill_counts(single_counts(sieve), factor_base->data, fblen, sieve->chunk_size);'''
    sieve=one(sieve,old,'''    if (single_rust_fill(sieve)) {
        uint32_t *table = single_counts(sieve);
        tifa_fill_counts(table, factor_base->data, fblen, sieve->chunk_size);
        table[3*fblen] = crop_requested && sieve->chunk_size >= 8;
        if (table[3*fblen]) tifa_crop_prepare(table+fblen, table+2*fblen, factor_base->data,
            fblen,crop_lo(sieve->chunk_size),crop_hi(sieve->chunk_size));
    }''')
    mark='''    if (single_rust_fill(sieve)) {
        tifa_rust_fill_single(sieve_data'''
    sieve=one(sieve,mark,'''#ifdef TIFA_CROP_TRACE
    stats[0]++; stats[1] += iend+1;
#endif
    if (crop_on(sieve)) {
        const uint32_t n = sieve->nprimes_no_buckets, lo=crop_lo(sieve_length), hi=crop_hi(sieve_length);
        const uint32_t *t = single_counts(sieve);
#ifdef TIFA_CROP_TRACE
        unsigned char *reference = malloc((size_t)sieve_length + SIEVE_SLACK);
        if (!reference) abort();
        memcpy(reference,sieve_data,sieve_length); memset(reference+sieve_length,0,SIEVE_SLACK);
        tifa_rust_fill_single(reference,sieve_length,fbdata,log_primes->data,sol1data,sol2data,t,
                              n,sieve->first_sieved,poly->idx_of_a,nprimes_in_a);
        stats[2]++; stats[1] -= sieve_length - (hi-lo);
#endif
        tifa_crop_fill(sieve_data,lo,hi,fbdata,log_primes->data,sol1data,sol2data,t+n,t+2*n,
                       n,sieve->first_sieved,poly->idx_of_a,nprimes_in_a);
#ifdef TIFA_CROP_TRACE
        if (memcmp(reference+lo,sieve_data+lo,hi-lo)) abort();
        free(reference);
#endif
        sieve->scan_begin=lo;
        STOP_EXTRA_TIMER(fill); return SUCCESS;
    }
    if (single_rust_fill(sieve)) {
        tifa_rust_fill_single(sieve_data''')
    mark='    scan_chunk(siqs_sieve->sieve->data, iend, sieve_begin,'
    assert sieve.count(mark)==2
    for sign in ('1','-1'):
        signed = mark + ' ' + sign + ','
        sieve=one(sieve,signed,'''    if (crop_on(siqs_sieve)) iend = crop_hi(sieve_length)-1;
#ifdef TIFA_CROP_TRACE
    const uint32_t old_begin=siqs_sieve->scan_begin, old_count=survivors->length;
    const uint32_t room=nsurvivors-old_count;
    int32_t *oracle_x=malloc(room*sizeof(*oracle_x));
    unsigned char *oracle_byte=malloc(room);
    if (!oracle_x || !oracle_byte || room==0) abort();
    uint32_t oracle_count=0, oracle_next=old_begin;
    while (oracle_next<=iend && oracle_count<room) {
        uint32_t i=oracle_next++;
        const unsigned char v=siqs_sieve->sieve->data[i];
        if (v & 128) {
            oracle_x[oracle_count]=SIGN*(sieve_begin+(int32_t)i);
            oracle_byte[oracle_count++]=v;
        }
    }
#endif
'''.replace('SIGN',sign)+signed)

    mark='    end_of_scan(siqs_sieve, iend);'; assert sieve.count(mark)==2
    sieve=sieve.replace(mark,'''#ifdef TIFA_CROP_TRACE
    if (oracle_next!=siqs_sieve->scan_begin || old_count+oracle_count!=survivors->length ||
        memcmp(oracle_x,survivors->data+old_count,oracle_count*sizeof(*oracle_x)) ||
        memcmp(oracle_byte,bytes+old_count,oracle_count)) abort();
    free(oracle_x); free(oracle_byte);
    stats[5] += crop_on(siqs_sieve) && old_begin>crop_lo(sieve_length);
    stats[3] += siqs_sieve->scan_begin-old_begin;
    stats[4] += survivors->length-old_count;
#endif
    if (crop_on(siqs_sieve)) {
        if (siqs_sieve->scan_begin==iend+1) {
            siqs_sieve->scan_begin=sieve_length;
            siqs_sieve->clean=true;
        }
    } else { end_of_scan(siqs_sieve, iend); }''')
    mark='        ecode = run_machine(&machine);'
    solver=one(solver,mark,'''        extern bool tifa_crop_request(bool);
        const uint32_t bits = (uint32_t)mpz_sizeinbase(n,2);
        bool request = attempt==0 && bits>=72 && bits<=104;
#ifdef TIFA_CROP_OFF
        request=false;
#endif
        bool old_mode=tifa_crop_request(request);
'''+mark+'''
        tifa_crop_request(old_mode);
#ifdef TIFA_CROP_FORCE_RETRY
        if (request) ecode=GIVING_UP;
#endif''')
    return sieve,solver


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for field in ['stock','out','gmp','flint','mpfr']:p.add_argument(field,type=Path)
    p.add_argument('--count', choices=['stock','crop','retry']);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False); lib=a.stock/'tifa_factor-0.5.1/lib'
    sieve=(lib/'utils/src/siqs_sieve.c').read_bytes();solver=(lib/'algo/src/siqs.c').read_bytes()
    assert hashlib.sha256(sieve).hexdigest()=='a19e5fa1bae71cfe4865d69d73f1984131683b0a1b4e40bc2e6d6000ebb2bee7'
    assert hashlib.sha256(solver).hexdigest()=='5c47926b8c410e68c57c59d232f3890309482c02610d1e0d200a6a2d58413f35'
    sieve,solver=patched(scan_source(fill_source(sieve.decode())),tail_source(solver.decode()))
    extra=['-DTIFA_CROP_TRACE'] if a.count else []
    if a.count=='stock':extra.append('-DTIFA_CROP_OFF')
    if a.count=='retry':extra.append('-DTIFA_CROP_FORCE_RETRY')
    objects=compile_objects(a.stock,a.out,{'siqs.c':solver,'siqs_sieve.c':sieve},extra)
    for name in ['tail','scan','fill','crop']:
        obj=a.out/f'{name}.o';subprocess.run(['rustc',*FLAGS,'--emit=obj','--crate-type=lib','-C','panic=abort',str(HERE/f'{name}.rs'),'-o',str(obj)],check=True);objects.append(obj)
    bridge=(HERE.parent/'hasse104/tifa_driver.c').read_text();bridge=one(bridge,'TIFA_FACTOR_RANDOM','TIFA_FACTOR_BALANCED')
    if a.count:
        mark='        if (p != expected_p || q != expected_q) abort();'
        bridge=one(bridge,mark,mark+'''
        extern void tifa_crop_receipt(uint64_t*); uint64_t stats[6]; tifa_crop_receipt(stats);
        fprintf(stderr,"%s",hex);
        for (int z=0;z<6;z++) fprintf(stderr,"\\t%llu",(unsigned long long)stats[z]);
        fputc('\\n',stderr);''')
    driver=a.out/'driver.c';driver.write_text(bridge);link(a.stock,a.out/'service',driver,objects,a.flint,a.gmp,a.mpfr)


if __name__=='__main__': main()
