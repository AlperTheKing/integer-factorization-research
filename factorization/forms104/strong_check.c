/* Test the exact BSGS endpoints and powers from the compiled implementation. */
#include "strong.c"
#include <flint/ulong_extras.h>
#include <stdio.h>
#include <string.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr,"strong_check.c:%d\n",__LINE__); abort(); } } while (0)

static FsWord hex_value(const char *s)
{
    FsWord n=0;
    for (;*s;++s) {
        unsigned d=*s>='a' && *s<='f' ? (unsigned)(*s-'a'+10) : (unsigned)(*s-'0');
        CHECK(d<16 && n>>124==0);
        n=16*n+d;
    }
    return n;
}

/* In the order of conductor f in Q(i), h=(f−1)/2 for a prime f=1 mod 4.
   Certify the chosen cyclic element from powers even without using that formula. */
static void boundary(unsigned m)
{
    ulong f=4*m+1;
    while (!n_is_prime(f)) f+=4*m;
    fmpz_t D,ell,e;
    qfb_t generator,r,pow;
    fmpz_init(D); fmpz_init(ell); fmpz_init(e);
    qfb_init(generator); qfb_init(r); qfb_init(pow);
    fmpz_set_ui(D,f); fmpz_mul(D,D,D); fmpz_mul_si(D,D,-4);
    int found=0;
    for (ulong p=5;p<20000;p+=4) {
        if (p==f || !n_is_prime(p)) continue;
        fmpz_set_ui(ell,p);
        qfb_prime_form(generator,D,ell); qfb_reduce(generator,generator,D);
        qfb_pow_ui(r,generator,D,(f-1)/(2*m));
        qfb_pow_ui(pow,r,D,m);
        if (!qfb_is_principal_form(pow,D)) continue;
        unsigned rest=m;
        found=1;
        for (unsigned t=2;t<=rest;++t) {
            if (rest%t) continue;
            qfb_pow_ui(pow,r,D,m/t);
            if (qfb_is_principal_form(pow,D)) found=0;
            while (rest%t==0) rest/=t;
        }
        if (found) break;
    }
    CHECK(found);
    WfForm w,got;
    wordform_import(&w,r);
    FsStats s={0};
    unsigned val=odd_multiple(w,0,&s);
    CHECK(m>65536 ? val==0 : val>0 && val<=65536 && (val&1) && val%m==0);
    for (unsigned bound=32;bound<=512;bound*=4) {
        fmpz_one(e);
        for (unsigned i=2;i<=bound;++i) {
            fmpz_set_ui(ell,i); fmpz_lcm(e,e,ell);
        }
        fmpz_fdiv_q_2exp(e,e,fmpz_val2(e));
        qfb_pow(pow,r,D,e);
        got=fs_word_odd_lcm(w,bound,&s);
        wordform_export(generator,&got);
        CHECK(qfb_equal(generator,pow));
    }
    fmpz_clear(e); fmpz_clear(ell); fmpz_clear(D);
    qfb_clear(pow); qfb_clear(r); qfb_clear(generator);
}

static uint64_t odd_residual(uint64_t o, unsigned b)
{
    o>>=__builtin_ctzll(o);
    for (unsigned p=3;p<=b;p+=2) {
        if (o%p || !n_is_prime(p)) continue;
        for (unsigned power=p;power<=b && o%p==0;power*=p) o/=p;
    }
    return o;
}

static void gp_orders(const char *path)
{
    FILE *f=fopen(path,"r");
    CHECK(f);
    char line[2048];
    CHECK(fgets(line,sizeof(line),f));
    unsigned decisions=0, splits[4]={0}, seen=0;
    while (fgets(line,sizeof(line),f)) {
        char *v[23], *state=NULL;
        for (unsigned i=0;i<23;++i) {
            v[i]=strtok_r(i ? NULL : line,"\t\r\n",&state);
            CHECK(v[i]);
        }
        CHECK(!strtok_r(NULL,"\t\r\n",&state));
        FsWord n=hex_value(v[3]);
        unsigned k=(unsigned)strtoul(v[4],NULL,10);
        for (unsigned gen=0;gen<4;++gen) {
            unsigned prime=(unsigned)strtoul(v[11+3*gen],NULL,10);
            uint64_t order=strtoull(v[12+3*gen],NULL,10);
            FsWord top=hex_value(v[13+3*gen]);
            CHECK(order && (!top || (top>1 && top<n && n%top==0 && !(order&1))));
            ++seen;
            for (unsigned bi=0;bi<2;++bi) {
                unsigned bound=bi ? 512 : 128;
                uint64_t rem=odd_residual(order,bound);
                for (unsigned sx=0;sx<2;++sx) {
                    FsStats s;
                    FsWord d=fs_strong(n,k,gen,bound,sx ? 65536 : 0,&s);
                    CHECK(s.split_prime==prime);
                    CHECK(d == (rem<=(sx ? 65536u : 1u) ? top : 0));
                    if (s.stage2_exponent) CHECK(sx && rem<=65536 && s.stage2_exponent%rem==0);
                    splits[2*bi+sx]+=d!=0;
                    ++decisions;
                }
            }
        }
    }
    CHECK(!ferror(f) && seen && !fclose(f));
    printf("%u exact seed orders checked against %u complete stage decisions. Proper splits "
           "B128/direct=%u, B128/65536=%u, B512/direct=%u, B512/65536=%u.\n",
           seen,decisions,splits[0],splits[1],splits[2],splits[3]);
}

int main(int argc,char **argv)
{
    static const unsigned orders[]={1,3,127,129,251,253,255,257,507,509,511,513,
        1009,32003,64891,65025,65279,65281,65521,65533,65535,65537,99991};
    for (unsigned i=0;i<sizeof(orders)/sizeof(*orders);++i) boundary(orders[i]);
    printf("23 certified cyclic form orders, including 65535, 65537 and 99991; "
           "all BSGS decisions and three sliding-window exponents checked against FLINT.\n");
    CHECK(argc==1 || argc==2);
    if (argc==2) gp_orders(argv[1]);
    return 0;
}
