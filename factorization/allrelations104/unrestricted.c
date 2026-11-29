/* Offline prime decomposition of every residual in the supplied exact prefix. */
#include <flint/ulong_extras.h>
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

typedef __int128 wide;
typedef __uint128_t uwide;
typedef struct { uwide p; unsigned e; } Atom;
enum { MAXLEN = 65536, CACHE = 1<<20 };
static uwide residual[MAXLEN];
static unsigned char proved[CACHE];
static uint64_t positions, wider;

static void check(int ok, const char *reason)
{
    if (!ok) { fprintf(stderr, "unrestricted: %s\n", reason); exit(1); }
}

static unsigned mod_small(wide a, unsigned p)
{
    int r = a % p;
    return r >= 0 ? r : r + (int)p;
}

static void print_uwide(uwide v)
{
    if (v <= UINT64_MAX) { printf("%" PRIu64, (uint64_t)v); return; }
    char digits[40], *tail = digits+sizeof(digits);
    do { *--tail = '0'+(char)(v%10); v /= 10; } while (v);
    fwrite(tail, 1, digits+sizeof(digits)-tail, stdout);
}

static void certify_word(uint64_t p)
{
    if (p < CACHE && proved[p]) return;
    check(n_is_prime(p), "composite word atom");
    if (p < CACHE) proved[p] = 1;
}

static unsigned atoms(uwide v, Atom *out)
{
    if (v == 1) return 0;
    if (v <= UINT64_MAX) {
        n_factor_t f;
        n_factor_init(&f);
        n_factor(&f, (ulong)v, 1);
        check(f.num > 0 && f.num < 32, "word factor count");
        for (int j=0; j<f.num; ++j) {
            certify_word(f.p[j]);
            out[j] = (Atom){ f.p[j], (unsigned)f.exp[j] };
        }
        return f.num;
    }
    wider++;
    fmpz_t z;
    fmpz_factor_t f;
    fmpz_init(z);
    fmpz_set_uiui(z, (ulong)(v>>64), (ulong)v);
    fmpz_factor_init(f);
    fmpz_factor(f, z);
    unsigned count = (unsigned)f->num;
    check(count > 0 && count < 32, "wide factor count");
    for (unsigned j=0; j<count; ++j) {
        ulong hi,lo;
        fmpz_factor_get_fmpz(z, f, j);
        check(fmpz_is_prime(z), "composite wide atom");
        fmpz_get_uiui(&hi, &lo, z);
        out[j] = (Atom){ ((uwide)hi<<64)|lo, (unsigned)f->exp[j] };
    }
    fmpz_factor_clear(f);
    fmpz_clear(z);
    return count;
}

static void emit(unsigned i, uwide v)
{
    Atom out[32];
    unsigned count = atoms(v, out);
    for (unsigned j=1; j<count; ++j) {
        Atom a = out[j];
        unsigned at=j;
        while (at && out[at-1].p>a.p) { out[at]=out[at-1]; --at; }
        out[at]=a;
    }
    printf("U %u", i);
    for (unsigned j=0; j<count; ++j) {
        uwide p=out[j].p;
        check(p>1 && out[j].e>0 && (!j || p>out[j-1].p), "duplicate or invalid atom");
        for (unsigned e=0; e<out[j].e; ++e) {
            check(v%p==0, "atom fails exact division");
            v /= p;
        }
        putchar(' ');
        print_uwide(p);
        printf(" %u", out[j].e);
    }
    check(v==1, "incomplete prime factorization");
    putchar('\n');
}

static void polynomial(char *line, uwide n, unsigned work)
{
    char *s=line+1;
    unsigned length=strtoul(s,&s,10), disp=strtoul(s,&s,10);
    int64_t a=strtoll(s,&s,10), b=strtoll(s,&s,10);
    unsigned k=strtoul(s,&s,10);
    (void)strtoul(s,&s,10); /* native selected count */
    (void)strtoul(s,&s,10); /* ordinary prime bound */
    check(n && work && work<=length && length<=MAXLEN && a>0 && k && k<=65535,
          "invalid polynomial geometry");
    wide num=(wide)b*b-(wide)(k*n);
    check(num%a==0, "nonintegral polynomial coefficient");
    wide c=num/a;
    for (unsigned i=0; i<work; ++i) {
        wide x=(int)i-(int)disp, q=((wide)a*x+2*(wide)b)*x+c;
        check(q!=0, "zero norm");
        residual[i]=(uwide)(q<0 ? -q : q);
    }
    for (;;) {
        char *end;
        unsigned p=strtoul(s,&end,10);
        if (s==end) break;
        s=end;
        check(p>=2 && p<CACHE, "factor base out of range");
        certify_word(p);
        unsigned ap=mod_small(a,p), bp=mod_small(2*(wide)b,p), cp=mod_small(c,p);
        for (unsigned h=0; h<p; ++h) {
            if ((((uint64_t)ap*h+bp)%p*h+cp)%p) continue;
            for (unsigned i=(h+disp)%p; i<work; i+=p) {
                check(residual[i]%p==0, "invalid factor-base root");
                do { residual[i]/=p; } while (residual[i]%p==0);
            }
        }
    }
    fputs(line, stdout);
    for (unsigned i=0; i<work; ++i) emit(i, residual[i]);
    positions += work;
}

int main(void)
{
    char *line=NULL;
    size_t space=0;
    unsigned work=0;
    uwide n=0;
    while (getline(&line,&space,stdin)>=0) {
        if (line[0]=='I') {
            char hex[32];
            check(!n && sscanf(line+1,"%*u %*u %*u %31s",hex)==1,"bad input header");
            for (char *h=hex; *h; ++h) {
                int d=*h>='0' && *h<='9' ? *h-'0' :
                      *h>='a' && *h<='f' ? *h-'a'+10 : -1;
                check(d>=0 && !(n>>100), "bad 104-bit number");
                n=(n<<4)+(unsigned)d;
            }
            fputs(line,stdout);
        } else if (line[0]=='T') {
            check(!work && sscanf(line+1,"%u",&work)==1 && work, "invalid cutoff");
        } else if (line[0]=='P') {
            polynomial(line,n,work);
            work=0;
        } else if (line[0]=='Z') {
            check(n && !work, "truncated input");
            n=0;
            fputs(line,stdout);
        } else check(0,"unexpected record");
    }
    check(!n && !work, "truncated prefix");
    fprintf(stderr,"positions=%" PRIu64 " wider_than_word=%" PRIu64 "\n",positions,wider);
    free(line);
    return ferror(stdin) || fflush(stdout);
}
