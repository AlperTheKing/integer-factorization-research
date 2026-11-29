#include "stage.h"
#include "../hyper104/bsgs.h"
#define COLLISION_EXTRA_STATS

enum { BSGS=4, INTERVAL16, INTERVAL64, SEPARATE16, SEPARATE64,
       COLLECTIVE16, COLLECTIVE64, SCALAR16, POLICY_COUNT };
static const char *const policy_names[POLICY_COUNT]={
    "classical","stock","FLINT","PARI","filtered-bsgs","interval-16384","interval-65536",
    "separate-16384","separate-65536","collective-16384","collective-65536","scalar-16384"
};
static void policy_init(void)
{
    uint64_t start=nanos(CLOCK_MONOTONIC);
    size_t bytes=bsgs_init();
    printf("# filtered_bsgs_bytes=%zu init_ns=%" PRIu64 "\n",bytes,nanos(CLOCK_MONOTONIC)-start);
}

static uint64_t collective_root(Word n)
{
    uint64_t x=(uint64_t)sqrt((double)n);
    while ((Word)x*x>n) --x;
    while ((Word)(x+1)*(x+1)<=n) ++x;
    return x;
}

static Word split_stage(Word n,unsigned m,Observation *o)
{
    if (m==BSGS) {
        BsgsStats b={0};
        Word d=bsgs_split(n,1u<<24,1,o ? &b : NULL);
        if (o) {o->terms=b.babies; o->products=b.giants; o->squares=b.square_tests; o->offset=b.offset;}
        return d;
    }
    unsigned limit=(m==INTERVAL64 || m==SEPARATE64 || m==COLLECTIVE64) ? 65536 : 16384;
    if (m==INTERVAL16 || m==INTERVAL64) {
        uint64_t center=(collective_root(56*n)-collective_root(16*n))/5;
        unsigned radius=(limit+8)/9+2;
        uint64_t low=center>radius+2 ? center-radius : 3;
        uint64_t high=center+3;
        for (uint64_t p=high-!(high%2);p>=low;p-=2) {
            if (o) ++o->terms;
            if (!(n%p) && p<n) return p;
        }
        return 0;
    }
    if (m<SEPARATE16 || m>=POLICY_COUNT) abort();
    unsigned mode=(m==SCALAR16 ? 2 : (m==SEPARATE16 || m==SEPARATE64 ? 3 : 4));
    CollisionStats s={0};
    Word d=collision_split(n,43,limit,mode,o ? &s : NULL);
    if (o) {
        o->pairs=s.pairs; o->terms=s.terms; o->gcds=s.gcds; o->products=s.products;
        o->saturations=s.saturations; o->squares=s.square_tests; o->hit_a=s.hit_a;
        o->hit_b=s.hit_b; o->offset=s.hit_offset;
        o->convolutions=s.convolutions; o->scratch_bytes=s.scratch_bytes;
    }
    return d;
}
