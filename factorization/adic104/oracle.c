/* Untimed observer. Truth is obtained from Q(x) independently of native sieve roots. */
#include "oracle.h"
#include "kmpqs.h"
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <inttypes.h>

enum { LIMIT = 65536, METHODS = 9, HIST = 4096 };
typedef __int128 wide;
typedef __uint128_t uwide;
static uint8_t stock[LIMIT];
static uint16_t selected[LIMIT];
static uwide residual[LIMIT];
static int score[METHODS][LIMIT];
unsigned lp_policy = 1, lp_observed;

void oracle_scores(const uint8_t *src, unsigned n)
{
    if (n>LIMIT) abort();
    memcpy(stock,src,n);
}

static unsigned modp(wide v, unsigned p)
{
    int r = v % p;
    return r < 0 ? r+(int)p : r;
}

static void rank_candidates(unsigned len, unsigned budget, unsigned method)
{
    unsigned freq[HIST] = {0};
    for (unsigned i=0;i<len;i++) {
        int s=score[method][i]+256;
        if (s<0 || s>=HIST) abort();
        freq[s]++;
    }
    int cut=HIST-1;
    while (cut>0 && freq[cut]<budget) budget-=freq[cut--];
    for (unsigned i=0;i<len;i++) {
        int s=score[method][i]+256;
        if (s>cut || (s==cut && budget)) {
            selected[i] |= 2U<<method;
            if (s==cut) budget--;
        }
    }
}

static int cmp64(const void *a, const void *b)
{
    uint64_t x=*(const uint64_t *)a, y=*(const uint64_t *)b;
    return (x>y)-(x<y);
}

void oracle_poly(mpz_t n, unsigned k, unsigned pmax, int64_t a, int64_t b, uint64_t c_low,
                 unsigned len, unsigned disp, struct oracle_prime *fb,unsigned count, unsigned ordinary,
                 uint16_t **survivors,unsigned ev)
{
    uwide raw_n=0;
    size_t words=0;
    if (mpz_sizeinbase(n,2)>104 || a<=0 || !len || len>LIMIT) abort();
    mpz_export(&raw_n,&words,-1,sizeof(raw_n),0,0,n);
    wide num=(wide)b*b-(wide)(k*raw_n);
    if (words!=1 || num%a) abort();
    wide c=num/a;
    if ((uint64_t)c!=c_low) abort();
    memset(selected,0,len*sizeof(selected[0]));
    for (unsigned j=0;j<ev;j++) {
        unsigned i=survivors[j][0];
        if (i>=len || selected[i] || stock[i]<128) abort();
        selected[i]=1;
    }
    for (unsigned i=0;i<len;i++) {
        wide x=(int)i-(int)disp, q=((wide)a*x+2*(wide)b)*x+c;
        if (!q) abort();
        residual[i]=q<0 ? -q : q;
        for (unsigned m=0;m<METHODS;m++) score[m][i]=stock[i];
    }
    for (unsigned j=0;j<count;j++) {
        unsigned p=fb[j].p, w=fb[j].weight;
        if (p<2) abort();
        for (unsigned h=0;h<j;h++) if (fb[h].p==p) abort();
        unsigned ap=modp(a,p), bp=modp(2*(wide)b,p), cp=modp(c,p);
        for (unsigned r=0;r<p;r++) {
            if ((((ap*r+bp)%p)*r+cp)%p) continue;
            for (unsigned i=(r+disp)%p;i<len;i+=p) {
                unsigned e=0;
                do {
                    if (residual[i]%p) abort();
                    residual[i]/=p;
                    e++;
                } while (residual[i]%p==0);
                if (p==2) {
                    if (e<3) abort();
                    int carry=(e==3 || e==4) ? e : 6;
                    int clipped=e>10 ? 10 : (int)e;
                    if (e>=6) score[7][i]+=(clipped-5)*(int)w;
                    score[8][i]+=(clipped-carry)*(int)w;
                    score[5][i]+=((int)e-carry)*(int)w;
                } else {
                    /* One native mark is already included. Rank methods use
                       p^2 at p<=31, all powers at <=31 / <=97 / all, and exact 2. */
                    int extra=(e-1)*w;
                    if (p<=31 && e>=2) score[1][i]+=w;
                    if (j<ordinary && p<=31) {
                        unsigned hits=0;
                        for (unsigned power=p; hits+1<e && power<=4096/p; power*=p)
                            hits++;
                        for (unsigned m=6;m<=8;m++) score[m][i]+=hits*w;
                    }
                    if (p<=31) score[2][i]+=extra;
                    if (p<=97) score[3][i]+=extra;
                    score[4][i]+=extra;
                    score[5][i]+=extra;
                }
            }
        }
    }
    for (unsigned m=0;m<METHODS;m++) rank_candidates(len,ev,m);
    printf("P %u %u %" PRId64 " %" PRId64 " %u %u %u",len,disp,a,b,k,ev,pmax);
    for (unsigned j=0;j<count;j++) printf(" %u",fb[j].p);
    putchar('\n');
    unsigned sorted_count=0;
    static uint64_t sorted[LIMIT];
    for (unsigned i=0;i<len;i++) {
        uwide v=residual[i];
        if (v==1 || (v>pmax && v<1048576))
            sorted[sorted_count++] = ((uint64_t)v<<32)|i;
    }
    unsigned chosen=ev<sorted_count ? ev : sorted_count;
    /* Eight byte keys order by exact residual, then position. This omniscient
       comparator is only an experiment's ceiling; it is never timed. */
    qsort(sorted,sorted_count,sizeof(sorted[0]),cmp64);
    for (unsigned h=0;h<chosen;h++) selected[(uint32_t)sorted[h]] |= 1U<<(METHODS+1);
    for (unsigned i=0;i<len;i++) {
        uwide v=residual[i];
        if (v==1 || (v>pmax && v<1048576))
            printf("R %u %u %u\n",i,(unsigned)v,selected[i]);
    }
}

void *kmpqs1_ctx_new(void);
void *kmpqs3_ctx_new(void);
int kmpqs1_run(void *,mpz_t,size_t,mpz_t **);
int kmpqs3_run(void *,mpz_t,size_t,mpz_t **);
void kmpqs1_ctx_free(void *);
void kmpqs3_ctx_free(void *);

int main(void)
{
    void *ctx1=kmpqs1_ctx_new(), *ctx3=kmpqs3_ctx_new();
    mpz_t n,product;
    mpz_inits(n,product,NULL);
    char line[256],hex[32];
    if (!fgets(line,sizeof(line),stdin)) abort();
    while (fgets(line,sizeof(line),stdin)) {
        unsigned seed,id,bits;
        if (sscanf(line,"%u %u %u %31s",&seed,&id,&bits,hex)!=4 || mpz_set_str(n,hex,16) ||
            bits<72 || bits>104 || mpz_sizeinbase(n,2)!=bits) abort();
        printf("I %u %u %u %s\n",seed,id,bits,hex);
        mpz_t *f=NULL;
        int nr=bits<=KMPQS1_MAX_BITS ? kmpqs1_run(ctx1,n,104,&f) : kmpqs3_run(ctx3,n,104,&f);
        if (nr==2 && f) {
            mpz_mul(product,f[0],f[1]);
            if (mpz_cmp(n,product)) abort();
        }
        printf("Z %d\n",nr);
    }
    kmpqs1_ctx_free(ctx1);
    kmpqs3_ctx_free(ctx3);
    mpz_clears(n,product,NULL);
    return ferror(stdin)||fflush(stdout);
}
