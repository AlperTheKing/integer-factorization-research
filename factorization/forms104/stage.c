/* Bounded Schnorr–Lenstra class-group trials on small synthetic integers. */
#include "stage.h"
#include "wordform.h"
#include <flint/ulong_extras.h>
#include <stdlib.h>

typedef struct {
    unsigned engine;
    FsStats *stats;
    fmpz_t d, fourth_root;
} Arithmetic;

typedef union { qfb flint; WfForm word; } Form;
typedef struct { uint64_t a; int64_t b; } Key;

/* Positive odd part of lcm(1,...,B), little-endian words. */
static const uint64_t exponent32[] = {UINT64_C(0x41aac93cbd5)};
static const uint64_t exponent128[] = {
    UINT64_C(0xc389ac3ac28f164f), UINT64_C(0x21f8b4f8bf49fe20), UINT64_C(0x116d6e563d21a)
};

static const uint16_t split_primes[] = {
    3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59,61,67,71,73,79,83,89,
    97,101,103,107,109,113,127,131,137,139,149,151,157,163,167,173,179,
    181,191,193,197,199,211,223,227,229,233,239,241,251,257,263,269,271,
    277,281,283,293,307,311,313,317,331,337,347,349,353,359,367,373,379,
    383,389,397,401,409,419,421,431,433,439,443,449,457,461,463,467,479,
    487,491,499,503,509,521,523,541,547,557,563,569,571,577,587,593,599,
    601,607,613,617,619,631,641,643,647,653,659,661,673,677,683,691,701,
    709,719,727,733,739,743,751,757,761,769,773,787,797,809,811,821,823,
    827,829,839,853,857,859,863,877,881,883,887,907,911,919,929,937,941,
    947,953,967,971,977,983,991,997,1009,1013,1019,1021
};

FsWord fs_generator(FsWord n, unsigned k, unsigned generator, fmpz_t D,
                    qfb_t seed, unsigned *split_prime)
{
    if (!(n&1) || n<3 || n>>104 || generator>3 ||
        (k!=1 && k!=3 && k!=5 && k!=7)) abort();
    *split_prime=0;
    if (k>1 && n%k==0 && n>k) return k;
    FsWord absD=n*k;
    if ((absD&3)!=3) absD*=4;
    fmpz_set_uiui(D,(ulong)(absD>>64),(ulong)absD);
    fmpz_neg(D,D);
    for (size_t i=0; i<sizeof(split_primes)/sizeof(*split_primes); ++i) {
        ulong p=split_primes[i], r=(ulong)(absD%p);
        if (!r) {
            if (n%p==0 && n>p) return p;
            continue;
        }
        if (n_jacobi_unsigned(p-r,p)!=1) continue;
        if (generator) {
            --generator;
            continue;
        }
        fmpz_t fp;
        fmpz_init_set_ui(fp,p);
        qfb_prime_form(seed,D,fp);
        qfb_reduce(seed,seed,D);
        fmpz_clear(fp);
        *split_prime=(unsigned)p;
        return 0;
    }
    return 0;
}

static FsWord proper_gcd(FsWord n, FsWord x)
{
    FsWord a=n;
    while (x) {
        FsWord r=a%x;
        a=x; x=r;
    }
    return a>1 && a<n ? a : 0;
}

FsWord fs_ambiguous_divisor(FsWord n, uint64_t a, int64_t b, FsWord c)
{
    FsWord left, right;
    if (!b) { left=a; right=c; }                         /* |D|=4ac */
    else if (b==(int64_t)a) { left=a; right=4*c-a; }     /* |D|=a(4c-a) */
    else if (a==c) {                                    /* |D|=(2a-b)(2a+b) */
        left=2*(FsWord)a-(FsWord)b;
        right=2*(FsWord)a+(FsWord)b;
    } else return 0;
    FsWord d=proper_gcd(n,left);
    return d ? d : proper_gcd(n,right);
}

static void form_init(Arithmetic *ar, Form *x)
{
    if (!ar->engine) qfb_init(&x->flint);
}

static void form_clear(Arithmetic *ar, Form *x)
{
    if (!ar->engine) qfb_clear(&x->flint);
}

static void copy_form(Arithmetic *ar, Form *dst, const Form *src)
{
    if (ar->engine) dst->word=src->word;
    else qfb_set(&dst->flint,(qfb *)&src->flint);
}

static void square(Arithmetic *ar, Form *x)
{
    if (ar->engine) wordform_square(&x->word,&x->word);
    else {
        qfb_nudupl(&x->flint,&x->flint,ar->d,ar->fourth_root);
        qfb_reduce(&x->flint,&x->flint,ar->d);
    }
    ++ar->stats->squares;
    ++ar->stats->reductions;
}

static void multiply(Arithmetic *ar, Form *x, const Form *factor)
{
    if (ar->engine) wordform_compose(&x->word,&x->word,&factor->word);
    else {
        qfb_nucomp(&x->flint,&x->flint,&factor->flint,ar->d,ar->fourth_root);
        qfb_reduce(&x->flint,&x->flint,ar->d);
    }
    ++ar->stats->compositions;
    ++ar->stats->reductions;
}

static Key key(Arithmetic *ar, const Form *x)
{
    if (ar->engine) return (Key){x->word.a,x->word.b};
    return (Key){fmpz_get_ui(x->flint.a),fmpz_get_si(x->flint.b)};
}

static void power(Arithmetic *ar, Form *dst, const Form *src,
                  const uint64_t *limbs, unsigned bits)
{
    copy_form(ar,dst,src);
    for (unsigned remaining=bits-1; remaining; --remaining) {
        unsigned i=remaining-1;
        square(ar,dst);
        if ((limbs[i/64]>>(i%64))&1) multiply(ar,dst,src);
    }
}

/* Leave x at P^(2^depth) on exhaustion; return 1 when the two-part is resolved. */
static int sweep(Arithmetic *ar, FsWord n, Form *x, unsigned depth, FsWord *divisor)
{
    for (unsigned i=0;; ++i) {
        ++ar->stats->checkpoints;
        Key k=key(ar,x);
        if (k.a==1) {
            ++ar->stats->principals;
            return 1;
        }
        int symmetric=ar->engine ? x->word.a==x->word.c : fmpz_equal(x->flint.a,x->flint.c);
        if (!k.b || k.b==(int64_t)k.a || symmetric) {
            FsWord c;
            if (ar->engine) c=x->word.c;
            else {
                ulong hi,lo;
                fmpz_get_uiui(&hi,&lo,x->flint.c);
                c=((FsWord)hi<<64)|lo;
            }
            ++ar->stats->ambiguities;
            *divisor=fs_ambiguous_divisor(n,k.a,k.b,c);
            return 1;
        }
        if (i==depth) return 0;
        square(ar,x);
    }
}

/* Meet two powers of R. The smallest positive exponent found need only be
   a multiple of its order; removing powers of two retains its entire odd part. */
static unsigned collision(Arithmetic *ar, const Form *r)
{
    Key baby[32];
    baby[0]=(Key){1,(int64_t)fmpz_is_odd(ar->d)};
    Form step,giant;
    form_init(ar,&step); form_init(ar,&giant);
    copy_form(ar,&step,r);
    for (unsigned i=1; i<32; ++i) {
        baby[i]=key(ar,&step);
        multiply(ar,&step,r);
    }
    copy_form(ar,&giant,&step);
    unsigned order_multiple=0;
    for (unsigned j=1; j<=32; ++j) {
        Key g=key(ar,&giant);
        for (unsigned i=0; i<32; ++i) {
            if (baby[i].a==g.a && baby[i].b==g.b) {
                order_multiple=32*j-i;
                break;
            }
        }
        if (order_multiple || j==32) break;
        multiply(ar,&giant,&step);
    }
    form_clear(ar,&giant); form_clear(ar,&step);
    return order_multiple;
}

FsWord fs_split_depth(FsWord n, unsigned k, unsigned generator, unsigned bound,
                      unsigned stage2, unsigned engine, unsigned depth, FsStats *stats)
{
    if ((bound!=32 && bound!=128) || (stage2!=0 && stage2!=1024) || engine>1 || depth>64)
        abort();
    FsStats local;
    if (!stats) stats=&local;
    *stats=(FsStats){0};
    Arithmetic ar={.engine=engine,.stats=stats};
    fmpz_init(ar.d); fmpz_init(ar.fourth_root);
    qfb_t seed;
    qfb_init(seed);
    FsWord d=fs_generator(n,k,generator,ar.d,seed,&stats->split_prime);
    if (!d && stats->split_prime) {
        ++stats->reductions;
        Form g,p,x;
        form_init(&ar,&g); form_init(&ar,&p); form_init(&ar,&x);
        if (engine) wordform_import(&g.word,seed);
        else {
            fmpz_abs(ar.fourth_root,ar.d);
            fmpz_root(ar.fourth_root,ar.fourth_root,4);
            qfb_set(&g.flint,seed);
        }
        power(&ar,&p,&g,bound==32 ? exponent32 : exponent128,bound==32 ? 43 : 177);
        copy_form(&ar,&x,&p);
        if (!sweep(&ar,n,&x,depth,&d) && stage2) {
            unsigned e=collision(&ar,&x);
            if (e) {
                e>>=__builtin_ctz(e);
                stats->stage2_exponent=e;
                uint64_t limb=e;
                power(&ar,&x,&p,&limb,32u-(unsigned)__builtin_clz(e));
                (void)sweep(&ar,n,&x,depth,&d);
            }
        }
        form_clear(&ar,&x); form_clear(&ar,&p); form_clear(&ar,&g);
    } else if (d) stats->direct=1;
    qfb_clear(seed); fmpz_clear(ar.fourth_root); fmpz_clear(ar.d);
    if (d && (d<=1 || d>=n || n%d)) abort();
    return d;
}

FsWord fs_split(FsWord n, unsigned k, unsigned generator, unsigned bound,
                unsigned stage2, unsigned engine, FsStats *stats)
{
    return fs_split_depth(n,k,generator,bound,stage2,engine,64,stats);
}
