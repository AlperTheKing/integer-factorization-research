/* Auxiliary check build only. Paint sampled native terminal fragments from signed x. */
#include <stdatomic.h>
static _Atomic uint64_t short_pos,short_neg,short_verified,short_bytes;

static void signed_short(const siqs_sieve_t* s) {
    const uint32_t chunk=(uint32_t)ABS(s->next_chunkno_to_fill);
    const uint32_t end=s->endlast+1;
    if (chunk!=s->nchunks || end>=s->chunk_size) return;
    const bool positive=s->next_chunkno_to_fill>0;
    /* Four visible terminal chunks per direction suffice for this control. */
    if (atomic_fetch_add(positive ? &short_pos : &short_neg,1)>=4) return;
    const int64_t offset=(int64_t)(chunk-1)*s->chunk_size;
    unsigned char *want=malloc(end);
    if (!want) abort();
    memset(want,s->threshold,end);
    const siqs_poly_t *poly=s->poly;
    for (uint32_t i=s->first_sieved;i<poly->factor_base->length;i++) {
        bool skip=false;
        for (uint32_t j=0;j<poly->nprimes_in_a;j++) if (poly->idx_of_a[j]==i) skip=true;
        if (skip) continue;
        const int64_t p=poly->factor_base->data[i];
        for (unsigned j=0;j<2;j++) {
            const int64_t r=j ? poly->sol2->data[i] : poly->sol1->data[i];
            if (r<0 || r>=p) abort();
            int64_t start=((positive ? r : -1-r)-offset)%p;
            if (start<0) start+=p;
            for (int64_t x=start;x<end;x+=p) want[x]-=s->log_primes->data[i];
        }
    }
    if (memcmp(want,s->sieve->data,end)) abort();
    free(want);
    short_verified++;
    short_bytes+=end;
}
