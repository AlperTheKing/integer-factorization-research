#ifdef WIN_AUDIT
/* Independent forward-only replay checks the generator after snapshot restoration. */
static _Thread_local uint64_t PREFIX_track_hash[4];
static _Thread_local unsigned PREFIX_track_count[4];

static uint64_t PREFIX_append(uint64_t h,uint64_t v)
{
    return (h^v)*UINT64_C(1099511628211);
}
static uint64_t PREFIX_trajectory(PREFIX_ctx_t *qs,uint64_t h)
{
    h=PREFIX_append(h,(uint64_t)(WIN_AINT));
    h=PREFIX_append(h,(uint64_t)(WIN_BINT));
    h=PREFIX_append(h,qs->sievelen);
    h=PREFIX_append(h,qs->disp);
    h=PREFIX_append(h,qs->multiplier);
    for (unsigned j=1;j<qs->nFB;++j) {
        h=PREFIX_append(h,qs->FB[2*j]);
        h=PREFIX_append(h,qs->FB_start[2*j]);
        h=PREFIX_append(h,qs->FB_start[2*j+1]);
    }
    for (unsigned j=0;j<qs->nFBk;++j) h=PREFIX_append(h,qs->FBk_start[j]);
    for (unsigned j=0;j<qs->nAdiv_total;++j) {
        h=PREFIX_append(h,qs->Adiv_active[j]);
        h=PREFIX_append(h,qs->Adiv_start1[j]);
        if (!qs->Adiv_active[j]) h=PREFIX_append(h,qs->Adiv_start2[j]);
    }
    return h;
}

void CHECK_SCHEDULE(void *ctx,mpz_t n)
{
    PREFIX_ctx_t *qs=ctx;
    if (setjmp(qs->jmpbuf)) abort();
    for (unsigned retry=0;retry<4;++retry) {
        if (!PREFIX_track_count[retry]) continue;
        mpz_set(qs->N,n);
        PREFIX_choose_multiplier(qs);
        PREFIX_choose_parameter(qs,retry);
        PREFIX_generate_FB(qs);
        if (PREFIX_SI_init(qs)<1) abort();
        uint64_t h=0;
        for (unsigned j=0;j<PREFIX_track_count[retry];++j) {
            if (!PREFIX_next_pol(qs)) abort();
            h=PREFIX_trajectory(qs,h);
        }
        if (h!=PREFIX_track_hash[retry]) abort();
    }
}
#endif
