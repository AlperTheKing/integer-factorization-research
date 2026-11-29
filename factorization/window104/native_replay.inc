/* Factor-base scratch, relation storage and polynomial-generator state are shared.
   Only values consumed by the sieve or exact evaluator change on a revisit. */
typedef struct { unsigned used, read, restoring, exhausted; } WindowBatch;

static unsigned PREFIX_window_next(PREFIX_ctx_t *qs,WindowBatch *batch,unsigned *ordinal,unsigned *active)
{
    if (!batch->restoring) {
        if (!batch->exhausted && PREFIX_next_pol(qs)) {
            *active=++*ordinal;
            PREFIX_window_record *r=&qs->window_records[batch->used++];
            r->ordinal=*active;
            SAVE_FIELDS
            if (batch->used==win_divisor) batch->restoring=1;
            return 1;
        }
        batch->exhausted=1;
        if (!batch->used) return 0;
        batch->restoring=1;
    }
    PREFIX_window_record *r=&qs->window_records[batch->read++];
    RESTORE_FIELDS
    *active=r->ordinal;
    if (batch->read==batch->used) {
        batch->used=0;
        batch->read=0;
        batch->restoring=0;
    }
    return 2;
}

/* Return the priority region or its exact complement in ascending order. */
static unsigned PREFIX_replay_intervals(PREFIX_ctx_t *qs,unsigned ordinal,double sqrt_kn,
                                         unsigned complement,WinInterval output[3])
{
    WinInterval chosen[2];
    unsigned count;
    if (win_mode==5) {
        count=1;
        chosen[0]=(WinInterval){0,(qs->sievelen/128)*64};
    } else {
        count=win_intervals(3,2,ordinal,qs->sievelen,qs->disp,WIN_A,WIN_B,sqrt_kn,chosen);
    }
    if (!complement) {
        memcpy(output,chosen,count*sizeof(*chosen));
        return count;
    }
    unsigned prev=0,n=0;
    for (unsigned i=0;i<count;++i) {
        if (chosen[i].start>prev) output[n++]=(WinInterval){prev,chosen[i].start-prev};
        prev=chosen[i].start+chosen[i].length;
    }
    if (prev<qs->sievelen) output[n++]=(WinInterval){prev,qs->sievelen-prev};
    return n;
}
