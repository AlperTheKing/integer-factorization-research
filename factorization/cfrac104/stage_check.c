/* Untimed tests of individual operations and a heap census of the unchanged
   stage. Build this file on its own; it imports the private stage helpers. */
#include <assert.h>
#include <inttypes.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <gmp.h>

static size_t live_bytes, peak_bytes;

typedef union { max_align_t alignment; unsigned __int128 wide; size_t bytes; } Header;
static void *counted_calloc(size_t n, size_t bytes)
{
    size_t request = n * bytes;
    Header *p = calloc(1, sizeof(*p) + request);
    if (!p) abort();
    p->bytes = request;
    live_bytes += request;
    if (live_bytes > peak_bytes) peak_bytes = live_bytes;
    return p + 1;
}

static void counted_free(void *data)
{
    if (!data) return;
    Header *p = (Header *)data - 1;
    assert(live_bytes >= p->bytes);
    live_bytes -= p->bytes;
    free(p);
}

#define calloc counted_calloc
#define free counted_free
#include "stage.c"
#undef calloc
#undef free

_Static_assert(_Alignof(Header) >= _Alignof(Slot), "allocator must preserve slot alignment");

static uint64_t rng = UINT64_C(0x876af413cad027a8);
static uint64_t random64(void)
{
    rng ^= rng >> 12;
    rng ^= rng << 25;
    rng ^= rng >> 27;
    return rng * UINT64_C(2685821657736338717);
}

static CfWord random_word(void)
{
    CfWord hi = random64();
    return (hi << 64) | random64();
}

static void set_word(mpz_t z, CfWord w)
{
    uint64_t a[2] = {(uint64_t)w, (uint64_t)(w >> 64)};
    mpz_import(z, 2, -1, sizeof(*a), 0, 0, a);
}

static CfWord get_word(mpz_t z)
{
    uint64_t a[2] = {0,0};
    size_t count;
    assert(mpz_sgn(z) >= 0 && mpz_sizeinbase(z,2) <= 128);
    mpz_export(a, &count, -1, sizeof(*a), 0, 0, z);
    return ((CfWord)a[1] << 64) | a[0];
}

static uint64_t check_arithmetic(void)
{
    mpz_t mod, zx, zy, product;
    mpz_inits(mod, zx, zy, product, NULL);
    uint64_t checks = 0;
    for (unsigned bits = 2; bits <= 104; ++bits) {
        for (unsigned sample = 0; sample < 12; ++sample) {
            CfWord top = (CfWord)1 << (bits-1);
            CfWord n = top | (random_word() & (top-1)) | 1;
            CfStats stats = {0};
            Context c;
            init_context(&c, n, 251, &stats);
            set_word(mod, n);
            for (unsigned pair = 0; pair < 24; ++pair) {
                CfWord x = pair == 0 ? n-1 : random_word() % n;
                CfWord y = pair < 2 ? n-1 : random_word() % n;
                set_word(zx, x);
                set_word(zy, y);
                mpz_mul(product, zx, zy);
                mpz_mod(product, product, mod);
                CfWord candidate = mont(&c, mont(&c, residue(&c,x), residue(&c,y)), 1);
                assert(get_word(product) == candidate);
                ++checks;
            }
        }
    }
    for (unsigned j = 1; j < N_PRIMES; ++j) {
        const Trial *t = &trials[j];
        assert(t->p * t->inverse == 1 && t->quotient_limit == UINT64_MAX / t->p);
        for (unsigned i = 0; i < 256; ++i) {
            uint64_t x = random64();
            if (i < 128) x -= x % t->p;
            uint64_t q = x * t->inverse;
            assert((q <= t->quotient_limit) == !(x % t->p));
            if (!(x % t->p)) assert(q == x / t->p);
            ++checks;
        }
    }
    mpz_clears(mod, zx, zy, product, NULL);
    return checks;
}

static uint64_t check_convergents(void)
{
    mpz_t D, S, N, P, Q, t, a, x, y, prev_x, prev_y, norm, expected;
    mpz_inits(D,S,N,P,Q,t,a,x,y,prev_x,prev_y,norm,expected,NULL);
    uint64_t checks = 0;
    for (unsigned sample = 0; sample < 256; ++sample) {
        unsigned bits = 9 + random64()%96;
        CfWord top = (CfWord)1 << (bits-1);
        CfWord n = top | (random_word() & (top-1)) | 1;
        unsigned k[2]={0};
        choose_multipliers(n,k);
        set_word(N,n);
        CfStats stats = {0};
        Context ctx;
        init_context(&ctx,n,251,&stats);
        for (unsigned stream = 0; stream < 2; ++stream) {
            Stream z;
            start_stream(&z,n,k[stream]);
            mpz_mul_ui(D,N,k[stream]);
            if (mpz_perfect_square_p(D)) continue;
            mpz_sqrt(S,D);
            mpz_set(P,S);
            mpz_mul(Q,S,S);
            mpz_sub(Q,D,Q);
            mpz_set(x,S); mpz_set_ui(prev_x,1);
            mpz_set_ui(y,1); mpz_set_ui(prev_y,0);
            for (unsigned j=0; j<96; ++j) {
                mpz_mod(t,x,N);
                assert(z.s == get_word(S) && z.p == get_word(P) &&
                       z.q == get_word(Q) && z.current == get_word(t) && z.index == j);
                mpz_mul(norm,y,y); mpz_mul(norm,norm,D);
                mpz_mul(t,x,x); mpz_sub(norm,t,norm);
                mpz_set(expected,Q);
                if (!(j&1)) mpz_neg(expected,expected);
                assert(mpz_cmp(norm,expected)==0);
                ++checks;
                advance(&ctx,&z);
                mpz_add(a,S,P); mpz_fdiv_q(a,a,Q);
                mpz_mul(t,a,Q); mpz_sub(P,t,P);
                mpz_mul(t,P,P); mpz_sub(t,D,t); assert(mpz_divisible_p(t,Q));
                mpz_divexact(Q,t,Q);
                mpz_addmul(prev_x,a,x); mpz_swap(prev_x,x);
                mpz_addmul(prev_y,a,y); mpz_swap(prev_y,y);
            }
        }
    }
    mpz_clears(D,S,N,P,Q,t,a,x,y,prev_x,prev_y,norm,expected,NULL);
    return checks;
}

static uint64_t check_small(void)
{
    uint64_t positives=0, strata[3]={0}, mixed_pairs=0, mixed_dependencies=0;
    for (CfWord n=1; n<=2048; ++n) {
        for (unsigned mode=0; mode<=2; ++mode) {
            CfStats stats;
            CfWord d=cf_split(n,31,256,mode,&stats);
            assert(!live_bytes && stats.steps<=256);
            assert(!d || (d>1 && d<n && n%d==0));
            if (d) {++positives; ++strata[mode];}
            if (mode!=CF_SHARED) assert(!stats.cross_pairs && !stats.cross_dependencies);
            mixed_pairs+=stats.cross_pairs; mixed_dependencies+=stats.cross_dependencies;
        }
    }
    for (unsigned i=0;i<3;++i) assert(strata[i]>1200);
    assert(mixed_pairs>0 && mixed_dependencies>0);
    assert(!cf_split(9,7,2,0,NULL) && !cf_split(9,251,MAX_STEPS+1,0,NULL));
    printf("# small inputs x modes 6144; proper factors %" PRIu64
           "; mixed anchor pairs %" PRIu64 "; mixed-ancestry dependencies %" PRIu64 "\n",
           positives,mixed_pairs,mixed_dependencies);
    return positives;
}

static CfWord hex_word(const char *s)
{
    CfWord x=0;
    for (; *s; ++s) {
        assert((*s>='0' && *s<='9') || (*s>='a' && *s<='f'));
        x=(x<<4)+(unsigned)(*s<='9' ? *s-'0' : *s-'a'+10);
    }
    return x;
}

static void check_memory(const char *name)
{
    static const unsigned policies[][3]={
        {127,256,0},{127,2048,0},{127,2048,1},{127,2048,2},
        {251,8192,0},{251,8192,1},{251,8192,2}};
    uint64_t hits[7]={0}, attempts=0, sum_peak[7]={0};
    size_t max_peak[7]={0};
    FILE *f=fopen(name,"r"); assert(f);
    char line[512];
    assert(fgets(line,sizeof(line),f));
    while (fgets(line,sizeof(line),f)) {
        char ns[40],ps[40],qs[40];
        unsigned seed,id,bits;
        assert(sscanf(line,"%u %u %u %39s %39s %39s",&seed,&id,&bits,ns,ps,qs)==6);
        CfWord n=hex_word(ns),p=hex_word(ps),q=hex_word(qs);
        assert(n==p*q && p<q);
        ++attempts;
        for (unsigned i=0;i<7;++i) {
            CfStats stats;
            peak_bytes=0;
            CfWord d=cf_split(n,policies[i][0],policies[i][1],policies[i][2],&stats);
            assert(!live_bytes && (!d || d==p || d==q));
            hits[i]+=!!d;
            sum_peak[i]+=peak_bytes;
            if (peak_bytes>max_peak[i]) max_peak[i]=peak_bytes;
        }
    }
    fclose(f);
    assert(attempts);
    printf("# stage heap requested bytes, transient old+new hash tables during growth included; "
           "Row %zu, Slot %zu, Context %zu, Collector %zu, Stream %zu, Stats %zu bytes\n",
           sizeof(Row),sizeof(Slot),sizeof(Context),sizeof(Collector),sizeof(Stream),sizeof(CfStats));
    puts("bound\tsteps\tmode\tinputs\tproper_factors\tmean_input_peak_heap_bytes\tmax_peak_heap_bytes");
    for(unsigned i=0;i<7;++i) printf("%u\t%u\t%u\t%" PRIu64 "\t%" PRIu64 "\t%.1f\t%zu\n",
         policies[i][0],policies[i][1],policies[i][2],attempts,hits[i],
         (double)sum_peak[i]/attempts,max_peak[i]);
}

int main(int argc,char **argv)
{
    if(argc==2) {check_memory(argv[1]); return 0;}
    assert(argc==1);
    printf("# GMP Montgomery and inverse-division checks %" PRIu64 "\n",check_arithmetic());
    printf("# exact signed convergents and modular numerators checked %" PRIu64 "\n",check_convergents());
    check_small();
    return 0;
}
