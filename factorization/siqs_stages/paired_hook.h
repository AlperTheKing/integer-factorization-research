/* Appended after the original includes and SIEVE_SLACK definition. */
#include "stopping.h"
_Static_assert(SIEVE_SLACK >= 64, "Rust spill addresses require 64 extra bytes");
extern void paired_mark(unsigned char*, unsigned char*, size_t, const uint32_t*, const uint8_t*,
                        const int32_t*, const int32_t*, size_t, size_t);
struct paired_context {
    siqs_sieve_t native;
    unsigned char *spare;
    bool ready;
};

#ifdef PAIRED_CHECK
static uint64_t pairs_checked, halves_used, halves_discarded, bytes_checked, stock_chunks, stock_short, single_eligible;
/* A direct signed-coordinate progression oracle. It runs only in the check binary. */
static void check_pair(const siqs_sieve_t *s, const unsigned char *pos, const unsigned char *neg)
{
    const uint32_t w=s->endlast+1;
    unsigned char *want=malloc(2*(size_t)w);
    if (!want) abort();
    memset(want,s->threshold,2*(size_t)w);
    const siqs_poly_t *poly=s->poly;
    for (uint32_t i=s->first_sieved;i<s->nprimes_no_buckets;i++) {
        bool skip=false;
        for (uint32_t j=0;j<poly->nprimes_in_a;j++) if (poly->idx_of_a[j]==i) skip=true;
        if (skip) continue;
        const int64_t p=poly->factor_base->data[i];
        for (unsigned j=0;j<2;j++) {
            int64_t root=j ? poly->sol2->data[i] : poly->sol1->data[i];
            if (root<0 || root>=p) abort();
            for (int64_t x=root;x<(int64_t)w;x+=p) want[x]-=s->log_primes->data[i];
            for (int64_t x=root-p;x>=-(int64_t)w;x-=p) want[w-1-x]-=s->log_primes->data[i];
        }
    }
    if (memcmp(want,pos,w) || memcmp(want+w,neg,w)) abort();
    free(want);
    pairs_checked++;
    bytes_checked+=2*(uint64_t)w;
}
__attribute__((destructor)) static void paired_receipt(void) {
    fprintf(stderr,"PAIRS %llu %llu %llu %llu %llu %llu %llu\n",
        (unsigned long long)pairs_checked,(unsigned long long)halves_used,(unsigned long long)halves_discarded,
        (unsigned long long)bytes_checked,(unsigned long long)stock_chunks,(unsigned long long)stock_short,
        (unsigned long long)single_eligible);
}
#endif

static void paired_forget(siqs_sieve_t *s)
{
    struct paired_context *state=(struct paired_context*)s;
#ifdef PAIRED_CHECK
    if (state->ready) halves_discarded++;
#endif
    state->ready=false;
}

static bool paired_fill(siqs_sieve_t *s)
{
    struct paired_context *state=(struct paired_context*)s;
    if (state->spare && s->next_chunkno_to_fill == 1) {
        const uint32_t width=s->endlast+1;
        const siqs_poly_t *poly=s->poly;
        unsigned char *pos=s->sieve->data, *neg=state->spare;
        if (!s->clean) memset(pos,s->threshold,width);
        memset(neg,s->threshold,width);
        uint32_t from=s->first_sieved, stop=s->nprimes_no_buckets;
        for (uint32_t k=0;k<=poly->nprimes_in_a;k++) {
            uint32_t to=k<poly->nprimes_in_a ? MIN(poly->idx_of_a[k],stop) : stop;
            if (from<to) paired_mark(pos,neg,width,poly->factor_base->data,s->log_primes->data,
                                     poly->sol1->data,poly->sol2->data,from,to);
            if (to+1>from) from=to+1;
        }
#ifdef PAIRED_CHECK
        if (state->ready) abort();
        check_pair(s,pos,neg);
#endif
        state->ready=true;
        s->clean=false;
        return true;
    }
    if (state->ready && s->next_chunkno_to_fill == -1) {
        unsigned char *old=s->sieve->data;
        s->sieve->data=state->spare;
        state->spare=old;
        state->ready=false;
        s->clean=false;
#ifdef PAIRED_CHECK
        halves_used++;
#endif
        return true;
    }
#ifdef PAIRED_CHECK
    stock_chunks++;
    if (s->endlast+1<s->chunk_size && (uint32_t)ABS(s->next_chunkno_to_fill)==s->nchunks) stock_short++;
#endif
    return false;
}
