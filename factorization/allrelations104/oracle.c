/* Offline exact relation collector, independent of the native score threshold.
   The only input required for expansion is the I/P polynomial geometry.
   An inherited R/K stream, when present, checks its exact residuals. */
#include <flint/ulong_extras.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef __int128 wide;
typedef __uint128_t uwide;
enum { L = 1 << 20, MAX_LEN = 65536, MAX_FB = 2048 };
static const uint64_t cap = (uint64_t)(L-1)*(L-1);
static unsigned char composite[L], observed[MAX_LEN];
static uwide remainder[MAX_LEN];

static void require(int ok, const char *msg)
{
    if (!ok) {
        fprintf(stderr,"allrelations: %s\n",msg);
        exit(1);
    }
}

static unsigned modp(wide v, unsigned p)
{
    int r = v % p;
    return r < 0 ? r+(int)p : r;
}

static uwide hex_n(const char *s)
{
    uwide n=0;
    for (;*s;s++) {
        int d=(*s>='0' && *s<='9') ? *s-'0' : *s-'a'+10;
        require(d>=0 && d<16 && !(n>>100),"bad 104-bit hex modulus");
        n=(n<<4)+d;
    }
    return n;
}

/* Each accepted atom is proved prime by the complete Eratosthenes table;
   FLINT gives a complete word factorization for composite remainders. */
static int atoms(uint64_t r, unsigned *p, unsigned *q)
{
    *p=*q=1;
    if (r==1) return 1;
    if (r<L && !composite[r]) { *q=(unsigned)r; return 1; }
    if (r>=L && n_is_prime(r)) return 0;
    n_factor_t f;
    n_factor_init(&f);
    n_factor(&f,r,1);
    if (f.num==1 && f.exp[0]==2 && f.p[0]<L) {
        *p=*q=(unsigned)f.p[0];
    } else if (f.num==2 && f.exp[0]==1 && f.exp[1]==1 &&
               f.p[0]<L && f.p[1]<L) {
        *p=(unsigned)f.p[0]; *q=(unsigned)f.p[1];
        if (*p>*q) { unsigned t=*p; *p=*q; *q=t; }
    } else return 0;
    require(!composite[*p] && !composite[*q] && (uint64_t)(*p)*(*q)==r,
            "invalid certified residual product");
    return 1;
}

int main(int argc, char **argv)
{
    int geometry_only=argc==2 && !strcmp(argv[1],"--geometry-only");
    require(argc==1 || geometry_only,"usage: oracle [--geometry-only]");
    composite[0]=composite[1]=1;
    for (unsigned p=2;p<=L/p;p++)
        if (!composite[p])
            for (unsigned j=p*p;j<L;j+=p) composite[j]=1;
    char *line=NULL;
    size_t space=0;
    uwide n=0;
    unsigned len=0,pmax=0,expected=0,received=0;
    /* Canonical R records are complete unless --geometry-only is selected. */
    while (getline(&line,&space,stdin)>=0) {
        unsigned idx,rem;
        if (line[0]=='R' || line[0]=='K') {
            require(sscanf(line+1,"%u %u",&idx,&rem)==2 && idx<len &&
                    remainder[idx]==rem && (rem==1 || (rem>pmax && rem<L)),
                    "inherited residual disagreement");
            if (line[0]=='R') {
                require(!observed[idx],"duplicate historical R");
                observed[idx]=1;
                received++;
            }
            continue;
        }
        if (line[0]=='S' || line[0]=='D') continue;
        require(geometry_only || received==expected,"incomplete historical R list");
        received=expected=0;
        if (line[0]=='I') {
            char hex[32];
            unsigned seed,id,bits;
            require(sscanf(line+1,"%u %u %u %31s",&seed,&id,&bits,hex)==4
                    && bits>=72 && bits<=104,"invalid I line");
            n=hex_n(hex); len=0; fputs(line,stdout);
        } else if (line[0]=='Z') {
            fputs(line,stdout); len=0;
        } else if (line[0]=='P') {
            fputs(line,stdout);
            char *ptr=line+1;
            len=(unsigned)strtoul(ptr,&ptr,10);
            unsigned disp=(unsigned)strtoul(ptr,&ptr,10);
            int64_t a=strtoll(ptr,&ptr,10), b=strtoll(ptr,&ptr,10);
            unsigned k=(unsigned)strtoul(ptr,&ptr,10);
            (void)strtoul(ptr,&ptr,10);
            pmax=(unsigned)strtoul(ptr,&ptr,10);
            require(n && len && len<=MAX_LEN && disp<=len && a>0 && k && k<=65535,
                    "invalid polynomial");
            wide constant=(wide)b*b-(wide)(k*n);
            require(constant%a==0,"nonintegral constant");
            wide c=constant/a;
            memset(observed,0,len);
            for (unsigned i=0;i<len;i++) {
                wide x=(int)i-(int)disp, v=((wide)a*x+2*(wide)b)*x+c;
                require(v!=0,"zero polynomial value");
                remainder[i]=(uwide)(v<0?-v:v);
            }
            unsigned count=0;
            for (;;) {
                char *next;
                unsigned p=(unsigned)strtoul(ptr,&next,10);
                if (next==ptr) break;
                ptr=next;
                require(++count<=MAX_FB && p<L && !composite[p],"invalid base prime");
                unsigned ap=modp(a,p),bp=modp(2*(wide)b,p),cp=modp(c,p);
                for (unsigned h=0;h<p;h++) {
                    if ((((uint64_t)ap*h+bp)%p*h+cp)%p) continue;
                    for (unsigned i=(h+disp)%p;i<len;i+=p) {
                        require(remainder[i]%p==0,"invalid or repeated base root");
                        do {remainder[i]/=p;} while (remainder[i]%p==0);
                    }
                }
            }
            unsigned emitted=0;
            for (unsigned i=0;i<len;i++) {
                if (remainder[i]>cap) continue;
                uint64_t r=(uint64_t)remainder[i];
                int old=r==1 || (r>pmax && r<L);
                expected+=old;
                unsigned p,q;
                int accepted=atoms(r,&p,&q);
                if (!accepted && !old) continue;
                if (!accepted) p=q=0;
                printf("R %u %" PRIu64 " %u %u\n",i,r,p,q);
                emitted++;
            }
            printf("C %u %u %u\n",len,expected,emitted);
        } else require(0,"unknown trace record");
    }
    require(geometry_only || received==expected,"incomplete historical R list at EOF");
    free(line);
    return ferror(stdin) || fflush(stdout);
}
