/* Differential tests for pure-word composition at small and large discriminants. */
#include "wordform.h"
#include <flint/ulong_extras.h>
#include <stdio.h>
#include <stdlib.h>

static uint64_t state = UINT64_C(0x620dde800b193e67);
static uint64_t next64(void)
{
    uint64_t z = (state += UINT64_C(0x9e3779b97f4a7c15));
    z = (z^(z>>30))*UINT64_C(0xbf58476d1ce4e5b9);
    z = (z^(z>>27))*UINT64_C(0x94d049bb133111eb);
    return z^(z>>31);
}

static void check(const WfForm *f, const qfb_t ref, const fmpz_t D)
{
    WfForm expected;
    wordform_import(&expected,ref);
    if (f->a != expected.a || f->b != expected.b || f->c != expected.c) {
        fprintf(stderr,"wordform mismatch; D = ");
        fmpz_fprint(stderr,D);
        fprintf(stderr,"\n");
        abort();
    }
}

static void fourthroot(fmpz_t L, const fmpz_t D)
{
    fmpz_neg(L,D);
    fmpz_root(L,L,4);
}

static void exhaustive(void)
{
    qfb_t r;
    fmpz_t D,L;
    qfb_init(r);
    fmpz_init(D);
    fmpz_init(L);
    unsigned long sets=0, squares=0, pairs=0;
    for (int magnitude=3;magnitude<=2048;++magnitude) {
        if (magnitude%4 != 0 && magnitude%4 != 3) continue;
        qfb *forms=NULL;
        slong n=qfb_reduced_forms(&forms,-magnitude);
        fmpz_set_si(D,-magnitude);
        fourthroot(L,D);
        ++sets;
        for (slong i=0;i<n;++i) {
            WfForm x, got;
            wordform_import(&x,&forms[i]);
            got=x;
            wordform_square(&got,&got);
            qfb_nudupl(r,&forms[i],D,L);
            qfb_reduce(r,r,D);
            check(&got,r,D);
            ++squares;
            for (slong j=0;j<n;++j) {
                WfForm y;
                wordform_import(&y,&forms[j]);
                wordform_compose(&y,&x,&y);
                qfb_nucomp(r,&forms[i],&forms[j],D,L);
                qfb_reduce(r,r,D);
                check(&y,r,D);
                ++pairs;
            }
        }
        qfb_array_clear(&forms,n);
    }
    printf("Small: %lu discriminants, %lu squares, %lu ordered compositions\n",
           sets,squares,pairs);
    qfb_clear(r);
    fmpz_clear(D);
    fmpz_clear(L);
}

static void large(void)
{
    fmpz_t D,L,p;
    fmpz_init(D);
    fmpz_init(L);
    fmpz_init(p);
    qfb_t x,y,tmp;
    qfb_init(x);
    qfb_init(y);
    qfb_init(tmp);
    unsigned long nwide=0;
    for (unsigned i=0;i<600;++i) {
        /* The last two cases reach the endpoint and its odd neighbor. */
        unsigned bits = 72 + (i%41);
        unsigned __int128 d = ((unsigned __int128)1 << (bits-1)) |
            ((((unsigned __int128)next64()<<64)|next64())%((unsigned __int128)1<<(bits-1)));
        d = (d & ~(unsigned __int128)3) + ((i&1) ? 3 : 0);
        if (i==598) d=(unsigned __int128)1<<112;
        if (i==599) d=((unsigned __int128)1<<112)-1;
        fmpz_set_uiui(D,(ulong)(d>>64),(ulong)d);
        fmpz_neg(D,D);
        fourthroot(L,D);
        ulong prime = 3;
        for (unsigned which=0;which<2;++which) {
            for (;;) {
                fmpz_set_ui(p,prime);
                prime=n_nextprime(prime,1);
                if (fmpz_kronecker(D,p)==1) break;
            }
            qfb *f=which ? y : x;
            qfb_prime_form(f,D,p);
            qfb_reduce(f,f,D);
        }
        WfForm a,b;
        wordform_import(&a,x);
        wordform_import(&b,y);
        nwide += a.c>UINT64_MAX;
        for (unsigned j=0;j<96;++j) {
            if (j%3==0) {
                qfb_nucomp(tmp,x,y,D,L);
                wordform_compose(&a,&a,&b);
                b=a;
            } else {
                qfb_nudupl(tmp,x,D,L);
                wordform_square(&a,&a);
            }
            qfb_reduce(x,tmp,D);
            if (j%3==0) qfb_set(y,x);
            check(&a,x,D);
        }
    }
    printf("Large: 600 discriminants, 57,600 mixed operations, %lu initial c above 64 bits\n",nwide);
    fmpz_clear(p);
    fmpz_clear(L);
    fmpz_clear(D);
    qfb_clear(tmp);
    qfb_clear(y);
    qfb_clear(x);
}

static void ramified(void)
{
    /* Force large gcd(a,b) with reduced primitive forms, including b=0
       and the b=a boundary. Uniform prime-form walks rarely exercise them. */
    qfb_t f,g,r;
    qfb_init(f);
    qfb_init(g);
    qfb_init(r);
    fmpz_t D,L;
    fmpz_init(D);
    fmpz_init(L);
    for (unsigned i=0;i<2000;++i) {
        uint64_t factor=UINT64_C(1)<<(i%52);
        uint64_t a=factor*((((UINT64_C(1)<<53) | (next64() & ((UINT64_C(1)<<53)-1))) / factor)|1);
        int64_t b=(int64_t)(factor*(next64()%(a/factor)));
        if (i%8==0) b=(int64_t)a;
        else if (i%8==1) b=0;
        else if (i%3==0) b=-b;
        uint64_t c=a+1+(next64()&((UINT64_C(1)<<53)-1));
        while (n_gcd(a,c)>1) ++c;
        WfForm x={a,b,c},y,got;
        wordform_export(f,&x);
        qfb_discriminant(D,f);
        if (!qfb_is_reduced(f) || !qfb_is_primitive(f)) abort();
        fourthroot(L,D);
        qfb_nudupl(r,f,D,L);
        qfb_reduce(r,r,D);
        wordform_square(&got,&x);
        check(&got,r,D);
        wordform_compose(&got,&x,&x);
        check(&got,r,D);
        qfb_inverse(g,f);
        wordform_import(&y,g);
        wordform_compose(&got,&x,&y);
        qfb_principal_form(r,D);
        check(&got,r,D);
    }
    puts("Forced gcd and ambiguity: 2,000 large discriminants, 6,000 operations");
    qfb_clear(f);
    qfb_clear(g);
    qfb_clear(r);
    fmpz_clear(D);
    fmpz_clear(L);
}

int main(void)
{
    exhaustive();
    large();
    ramified();
    flint_cleanup();
}
