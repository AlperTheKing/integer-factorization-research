/* Embedded in a private clone; PREFIX and MACRO are replaced by the generator. */
static void PREFIX_window_prepare(PREFIX_ctx_t *qs,WinInterval w)
{
    unsigned off=w.start;
    qs->window_length=w.length;
    qs->window_disp=(int)qs->disp-(int)off;
    for (unsigned j=1;j<qs->nFB;++j) {
        unsigned p=qs->FB[2*j], delta=win_mod(off,p,qs->FB_lim[j]);
        qs->window_fb[2*j]=win_shift(qs->FB_start[2*j],delta,p);
        qs->window_fb[2*j+1]=win_shift(qs->FB_start[2*j+1],delta,p);
    }
    for (unsigned j=0;j<qs->nFBk;++j) {
        unsigned p=qs->FBk[j], delta=win_mod(off,p,qs->FBk_lim[j]);
        qs->window_k[j]=win_shift(qs->FBk_start[j],delta,p);
    }
    for (unsigned j=0;j<qs->nAdiv_total;++j) {
        unsigned p=qs->Adiv_all[j], delta=win_mod(off,p,qs->FB_A_lim[j]);
        qs->window_a1[j]=win_shift(qs->Adiv_start1[j],delta,p);
        if (!qs->Adiv_active[j])
            qs->window_a2[j]=win_shift(qs->Adiv_start2[j],delta,p);
    }
    win_clip_scores(qs->sinit_tab,qs->window_tiers,off,w.length);
}

static unsigned PREFIX_window_collect(PREFIX_ctx_t *qs,unsigned ordinal,double sqrt_kn)
{
    WinInterval windows[2];
    unsigned count=win_intervals(win_mode,win_divisor,ordinal,qs->sievelen,qs->disp,
                                 WIN_A,WIN_B,sqrt_kn,windows);
#ifdef WIN_AUDIT
    PREFIX_sieve(qs);
    memcpy(qs->window_reference,qs->sievearray,qs->sievelen);
#endif
    unsigned total=0;
    for (unsigned j=0;j<count;++j) {
        WinInterval w=windows[j];
        PREFIX_window_prepare(qs,w);
        PREFIX_window_sieve(qs);
#ifdef WIN_AUDIT
        if (memcmp(qs->window_reference+w.start,qs->sievearray,w.length)) {
            fprintf(stderr,"window sieve mismatch: mode %u div %u start %u length %u\n",
                    win_mode,win_divisor,w.start,w.length);
            abort();
        }
        win_checked_bytes+=w.length;
#endif
        unsigned survivors=PREFIX_window_evaluate(qs);
        if (survivors) PREFIX_window_decompose(qs);
#ifndef WIN_SILENT
        win_stats.positions+=w.length;
        win_stats.survivors+=survivors;
#endif
        total+=survivors;
    }
    qs->nsurvivors=(uint16_t)total;
    return total;
}
