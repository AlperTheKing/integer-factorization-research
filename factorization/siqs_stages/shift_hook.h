// Observational hooks on the stock sieve's polynomial lifetime and signed scans.
#include <inttypes.h>
struct shift_counts { uint64_t total, forward[129], reverse[129]; };
bool shift_add(struct shift_counts*,uint32_t,uint32_t,uint32_t,uint32_t,uint32_t);
struct shift_context {
    siqs_sieve_t native;
    uint32_t negative_filled, negative_scanned;
    bool positive_entered;
};

static void shift_filled(siqs_sieve_t* s) {
    struct shift_context* context=(struct shift_context*)s;
    int32_t chunk=s->next_chunkno_to_fill;
    if (chunk>0) {
        context->positive_entered=true;
        return;
    }
    uint32_t position=(uint32_t)(-chunk-1)*s->chunk_size;
    uint32_t length=(uint32_t)(-chunk)==s->nchunks ? s->endlast+1 : s->chunk_size;
    if (position!=context->negative_filled || position!=context->negative_scanned) abort();
    context->negative_filled=position+length;
}

static void shift_measure(const siqs_sieve_t* s, uint32_t width, uint32_t extent,
                          struct shift_counts *counts) {
    const siqs_poly_t* poly=s->poly;
    const uint32_t* primes=poly->factor_base->data;
    uint32_t avoided=0;
    for (uint32_t i=s->first_sieved;i<poly->factor_base->length;i++) {
        while (avoided<poly->nprimes_in_a && poly->idx_of_a[avoided]<i) avoided++;
        if (i<s->nprimes_no_buckets && avoided<poly->nprimes_in_a && poly->idx_of_a[avoided]==i) continue;
        if (!shift_add(counts,width,extent,primes[i],(uint32_t)poly->sol1->data[i],(uint32_t)poly->sol2->data[i])) abort();
    }
}

static int shift_best(const uint64_t *a) {
    int best=64;
    for (int i=0;i<129;i++)
        if (a[i]>a[best] || (a[i]==a[best] && abs(i-64)<abs(best-64))) best=i;
    return best;
}

static void shift_emit(const struct shift_counts* c) {
    int f=shift_best(c->forward),r=shift_best(c->reverse);
    fprintf(stderr," %"PRIu64" %"PRIu64" %d %"PRIu64" %d",c->total,c->forward[f],f-64,c->reverse[r],r-64);
}

static void shift_finish(siqs_sieve_t* s) {
    struct shift_context* context=(struct shift_context*)s;
    if (!context->positive_entered) return;
    uint32_t w=(s->nchunks-1)*s->chunk_size+s->endlast+1;
    uint32_t scan=context->negative_scanned, fill=context->negative_filled;
    if (scan>fill || fill>w) abort();
    if (fill==0) {
        fprintf(stderr,"SHIFT0\n");
    } else {
        struct shift_counts consumed={0}, paid={0};
        shift_measure(s,w,scan,&consumed);
        fprintf(stderr,"SHIFT %u %u %u %u %u",w,scan,fill,s->nchunks,s->use_buckets ? 1U : 0U);
        shift_emit(&consumed);
        if (fill==scan) shift_emit(&consumed);
        else {
            shift_measure(s,w,fill,&paid);
            shift_emit(&paid);
        }
        fputc('\n',stderr);
    }
    context->positive_entered=false;
    context->negative_scanned=context->negative_filled=0;
}
