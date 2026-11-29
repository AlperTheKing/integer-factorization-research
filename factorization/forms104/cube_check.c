/* Exhaust every signed coefficient tuple directly in FLINT's group. */
#include "cube.h"
#include <flint/ulong_extras.h>
#include <stdio.h>
#include <stdlib.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr,"cube_check.c:%d\n",__LINE__); abort(); } } while (0)

static void compose(qfb_t out, const qfb_t a, const qfb_t b, fmpz_t D, fmpz_t L)
{
    qfb_nucomp(out,a,b,D,L);
    qfb_reduce(out,out,D);
}

/* Stop exactly at the group's possible two-part. For a pure 2-element the
   last nonidentity form squares to 1. Its reduced coefficients give the split. */
static ulong cyclic_divisor(ulong n, qfb_t f, fmpz_t D, fmpz_t L, unsigned v, ulong *certificate)
{
    qfb_t cur,next;
    qfb_init(cur); qfb_init(next); qfb_set(cur,f);
    ulong result=0;
    for (unsigned i=0;i<v && !qfb_is_principal_form(cur,D);++i) {
        compose(next,cur,cur,D,L);
        if (qfb_is_principal_form(next,D)) {
            ulong a=fmpz_get_ui(cur->a),c=fmpz_get_ui(cur->c),d=fmpz_get_ui(D);
            slong b=fmpz_get_si(cur->b);
            if (certificate) {
                certificate[0]=a; certificate[1]=(ulong)b; certificate[2]=c;
                certificate[3]=i;
            }
            ulong t;
            if (b==0) t=a;
            else if ((ulong)b==a) t=a;
            else { CHECK(a==c && b>=0); t=2*a-(ulong)b; }
            CHECK(d%t==0);
            result=n_gcd(n,t);
            if (result==1 || result==n) result=n_gcd(n,d/t);
            if (result==1 || result==n) result=0;
            break;
        }
        qfb_set(cur,next);
    }
    qfb_clear(next); qfb_clear(cur);
    return result;
}

static void exponent(fmpz_t M, unsigned bound)
{
    fmpz_t j;
    fmpz_init(j); fmpz_one(M);
    for (unsigned p=1;p<=bound;++p) {
        fmpz_set_ui(j,p);
        fmpz_lcm(M,j,M);
    }
    fmpz_fdiv_q_2exp(M,M,fmpz_val2(M));
    fmpz_clear(j);
}

static void seeds(qfb seed[4], ulong primes[4], fmpz_t D)
{
    fmpz_t ell,disc;
    fmpz_init(ell); fmpz_init(disc);
    ulong ell0=1;
    for (unsigned g=0;g<4;++g) {
        do {
            ell0=n_nextprime(ell0,1);
            if (ell0==2) ell0=3;
            fmpz_set_ui(ell,ell0);
        } while (fmpz_kronecker(D,ell)!=1);
        primes[g]=ell0;
        qfb_prime_form(seed+g,D,ell);
        qfb_reduce(seed+g,seed+g,D);
        qfb_discriminant(disc,seed+g);
        CHECK(fmpz_equal(disc,D) && qfb_is_primitive(seed+g) && qfb_is_reduced(seed+g));
    }
    fmpz_clear(disc); fmpz_clear(ell);
}

typedef struct {
    unsigned cases,hit,miss,mixed,mixed_global;
    unsigned long tuples;
} Totals;

static void check(ulong p, ulong q, unsigned k, Totals *totals)
{
    ulong n=p*q, kd=k*n;
    fmpz_t D,L,M;
    fmpz_init_set_si(D,-(slong)(kd%4==3 ? kd : 4*kd));
    fmpz_init(L); fmpz_abs(L,D); fmpz_root(L,L,4);
    fmpz_init(M);
    qfb *forms=NULL;
    slong h=qfb_reduced_forms(&forms,fmpz_get_si(D));
    CHECK(h>0);
    qfb_array_clear(&forms,h);
    unsigned v=(unsigned)__builtin_ctzl((ulong)h);
    qfb seed[4],powers[4][5];
    qfb_t x,y,z;
    qfb_init(x);qfb_init(y);qfb_init(z);
    for (unsigned g=0;g<4;++g) {
        qfb_init(seed+g);
        for (unsigned j=0;j<5;++j) qfb_init(&powers[g][j]);
    }
    ulong prime[4];
    seeds(seed,prime,D);
    unsigned isolated_unbounded=0;
    for (unsigned g=0;g<4;++g) {
        qfb_pow_ui(x,seed+g,D,(ulong)h);
        CHECK(qfb_is_principal_form(x,D));
        qfb_pow_ui(x,seed+g,D,(ulong)h>>v);
        isolated_unbounded+=cyclic_divisor(n,x,D,L,v,NULL)!=0;
    }
    for (unsigned B=32;B<=128;B*=4) {
        exponent(M,B);
        for (unsigned g=0;g<4;++g) {
            qfb_pow(&powers[g][3],seed+g,D,M);
            qfb_principal_form(&powers[g][2],D);
            compose(&powers[g][4],&powers[g][3],&powers[g][3],D,L);
            qfb_inverse(&powers[g][0],&powers[g][4]);
            qfb_inverse(&powers[g][1],&powers[g][3]);
        }
        FsCubeStats native;
        FsWord d=fs_cube(n,k,B,2,&native);
        CHECK(!native.direct && (!d || d==p || d==q));
        unsigned successful=0,single=0,witness=0;
        ulong certificate[4]={0};
        for (int a=-2;a<=2;++a) for (int b=-2;b<=2;++b) {
            compose(x,&powers[0][a+2],&powers[1][b+2],D,L);
            for (int c=-2;c<=2;++c) for (int e=-2;e<=2;++e) {
                compose(y,&powers[2][c+2],&powers[3][e+2],D,L);
                compose(z,x,y,D,L);
                int *coef=native.coefficients;
                int matches=a==coef[0] && b==coef[1] && c==coef[2] && e==coef[3];
                ulong candidate=cyclic_divisor(n,z,D,L,v,matches ? certificate : NULL);
                ++totals->tuples;
                if (!candidate) continue;
                CHECK(candidate==p || candidate==q);
                ++successful;
                if ((a!=0)+(b!=0)+(c!=0)+(e!=0)==1) ++single;
                if (matches) {
                    CHECK(candidate==d);
                    ++witness;
                }
            }
        }
        CHECK((d!=0)==(successful!=0) && witness==(unsigned)(d!=0));
        ++totals->cases;
        totals->hit+=d!=0;
        totals->miss+=d==0;
        if (d && !single) {
            CHECK((native.coefficients[0]!=0)+(native.coefficients[1]!=0)+
                  (native.coefficients[2]!=0)+(native.coefficients[3]!=0)>=2);
            if (!totals->mixed || (!isolated_unbounded && !totals->mixed_global)) {
                printf("Mixed-only witness: N=%lu=%lu*%lu k=%u D=%ld B=%u h=%ld prime_forms=%lu,%lu,%lu,%lu "
                       "coefficients=%d,%d,%d,%d involution=(%lu,%lu,%lu) squarings_to_involution=%lu proper_gcd=%lu productive_tuples=%u isolated_boxes=0 "
                       "isolated_if_odd_order_free=%u\n",n,p,q,k,fmpz_get_si(D),B,h,prime[0],prime[1],
                       prime[2],prime[3],native.coefficients[0],native.coefficients[1],
                       native.coefficients[2],native.coefficients[3],certificate[0],certificate[1],
                       certificate[2],certificate[3],(ulong)d,successful,isolated_unbounded);
            }
            ++totals->mixed;
            totals->mixed_global+=!isolated_unbounded;
        }
    }
    for (unsigned g=0;g<4;++g) {
        qfb_clear(seed+g);
        for(unsigned j=0;j<5;++j) qfb_clear(&powers[g][j]);
    }
    qfb_clear(z); qfb_clear(y); qfb_clear(x);
    fmpz_clear(M); fmpz_clear(L); fmpz_clear(D);
}

int main(void)
{
    Totals totals={0};
    for (unsigned i=0;i<64;++i) {
        ulong p=n_nextprime(1031+36*i,1),q=n_nextprime(2027+46*i,1);
        CHECK(q>p && p>1021);
        for (unsigned k=1;k<=7;k+=2) check(p,q,k,&totals);
    }
    CHECK(totals.cases==512 && totals.tuples==320000 && totals.mixed && totals.miss && totals.hit);
    printf("%u cases, %lu signed tuples, %u positive and %u negative cases; "
           "%u successes from mixed coefficients alone, %u even if each isolated odd order were free.\n",
           totals.cases,totals.tuples,totals.hit,totals.miss,totals.mixed,totals.mixed_global);
    return 0;
}
