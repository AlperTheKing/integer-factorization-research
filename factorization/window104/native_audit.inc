/* Check signed exact integer identities before native hash/matrix acceptance. */
static void PREFIX_window_check_relation(PREFIX_ctx_t *qs,const uint16_t *exps,unsigned residual,
                                         unsigned ind, const unsigned *words, unsigned nwords)
{
    mpz_t y,rhs,z;
    mpz_inits(y,rhs,z,NULL);
    mpz_set_si(y,(long)(WIN_AINT));
    mpz_mul_si(y,y,(long)ind-qs->window_disp);
    mpz_set_si(z,(long)(WIN_BINT));
    mpz_add(y,y,z);
    mpz_abs(y,y);
    mpz_import(z,nwords,-1,sizeof(*words),0,0,words);
    if (mpz_cmp(y,z)) abort();
    mpz_mul(y,y,y);
    mpz_sub(y,y,qs->kN);
    mpz_set_ui(rhs,residual);
    for (unsigned j=1;j<=exps[0];++j) {
        unsigned idx=exps[j], p;
        if (!idx) { mpz_neg(rhs,rhs); continue; }
        if (idx<=qs->nFBk) p=qs->FBk[idx-1];
        else if (idx<=qs->nFBk+qs->nFB) p=qs->FB[2*(idx-1-qs->nFBk)];
        else {
            unsigned k=idx-1-qs->nFBk-qs->nFB;
            if (k>=qs->nAdiv_total) abort();
            p=qs->Adiv_all[k];
        }
        mpz_mul_ui(rhs,rhs,p);
    }
    if (mpz_cmp(y,rhs)) abort();
    ++win_checked_relations;
    mpz_clears(y,rhs,z,NULL);
}
