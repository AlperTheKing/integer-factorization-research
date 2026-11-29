#include "stage.h"
#include "form.h"
#include "../hyper104/bsgs.h"

typedef struct { unsigned pairs,terms,mode; } CollisionPolicy;
static const CollisionPolicy collision_policy[]={
    {1,128,2},{1,2048,2},{9,128,0},{9,128,1},{9,128,2},{9,2048,2},
    {1,128,3},{1,2048,3},{9,128,3},{9,2048,3}
};
enum { BSGS=4, TRIAL_SHORT, TRIAL_LONG, FORM_SHORT, FORM_LONG, COLLISION,
       POLICY_COUNT=COLLISION+sizeof(collision_policy)/sizeof(*collision_policy) };
static const char *const policy_names[POLICY_COUNT]={
    "classical","stock","FLINT","PARI","filtered-bsgs","interval-128","interval-2048","form-128","form-2048",
    "product-1-128","product-1-2048","individual-9-128","block-9-128","product-9-128","product-9-2048",
    "geometric-1-128","geometric-1-2048","geometric-9-128","geometric-9-2048"
};

static void policy_init(void)
{
    uint64_t start=nanos(CLOCK_MONOTONIC);
    size_t bytes=bsgs_init();
    printf("# filtered_bsgs_bytes=%zu init_ns=%" PRIu64 "\n",bytes,nanos(CLOCK_MONOTONIC)-start);
    start=nanos(CLOCK_MONOTONIC);
    bytes=form_init();
    printf("# form_bytes=%zu init_ns=%" PRIu64 "\n",bytes,nanos(CLOCK_MONOTONIC)-start);
}

static uint64_t root_floor(Word n)
{
    uint64_t x=(uint64_t)sqrt((double)n);
    while ((Word)x*x>n) --x;
    while ((Word)(x+1)*(x+1)<=n) ++x;
    return x;
}

static Word approximate_divisor(Word n,unsigned limit,Observation *o)
{
    uint64_t c=root_floor(2*n)-root_floor(n);
    unsigned radius=(limit+4)/5+1;
    uint64_t lo=c>radius+2 ? c-radius : 3;
    uint64_t d=(c+2)-((c+1)%2);
    for (;d>=lo;d-=2) {
        if (o) ++o->terms;
        if (!(n%d) && d<n) return d;
    }
    return 0;
}

static Word split_stage(Word n,unsigned method,Observation *o)
{
    if (method==BSGS) {
        BsgsStats b={0};
        Word d=bsgs_split(n,1u<<24,1,o ? &b : NULL);
        if (o) { o->terms=b.babies; o->products=b.giants; o->squares=b.square_tests; o->offset=b.offset; }
        return d;
    }
    if (method==TRIAL_SHORT || method==TRIAL_LONG)
        return approximate_divisor(n,method==TRIAL_SHORT ? 128 : 2048,o);
    if (method==FORM_SHORT || method==FORM_LONG)
        return form_split(n,method==FORM_SHORT ? 128 : 2048,o ? &o->squares : NULL);
    if (method<COLLISION || method>=POLICY_COUNT) abort();
    CollisionPolicy c=collision_policy[method-COLLISION];
    CollisionStats s={0};
    Word d=collision_split(n,c.pairs,c.terms,c.mode,o ? &s : NULL);
    if (o) {
        o->pairs=s.pairs; o->terms=s.terms; o->gcds=s.gcds; o->products=s.products;
        o->saturations=s.saturations; o->squares=s.square_tests; o->hit_a=s.hit_a;
        o->hit_b=s.hit_b; o->offset=s.hit_offset;
    }
    return d;
}
