/* The upstream routine has populated the odd/two-adic tiny-prime pattern. */
  unsigned length=qs->sievelen, shift=lanes.shift, width=length>>shift;
  unsigned period=16*qs->tiny_prod;
  if (width+1>sizeof(qs->stride_buf) || (width&7)) abort();
  memset(qs->sievearray,0,length);
  /* The lifted-root sieve has the same odd factor base, including the sentinel. */
  uint16_t sentinel=qs->FB[2*qs->nFB];
  qs->FB[2*qs->nFB]=0xffff;
  for (unsigned h=0;h<lanes.count;++h) {
    unsigned r=lanes.r[h];
    stride_fill(qs->stride_buf,length,qs->sinit_tab,qs->tinyarray,period,qs->FB_log[0],r,shift);
    for (unsigned j=qs->sievebegin;j<qs->nFB;++j) {
      unsigned prime=qs->FB[2*j];
      qs->stride_roots[2*j]=stride_root(qs->FB_start[2*j],prime,r,shift);
      qs->stride_roots[2*j+1]=stride_root(qs->FB_start[2*j+1],prime,r,shift);
    }
    kmpqs_sieve_fb(qs->stride_buf,width,qs->FB,qs->stride_roots,qs->FB_log,qs->sievebegin);
    for (unsigned j=0;j<qs->nAdiv_total;++j) {
      unsigned prime=qs->Adiv_all[j];
      unsigned u=stride_root(qs->Adiv_start1[j],prime,r,shift);
      kmpqs_sieve_one(qs->stride_buf,width,prime,u,qs->Adiv_log[j]);
      if (!qs->Adiv_active[j]) {
        u=stride_root(qs->Adiv_start2[j],prime,r,shift);
        kmpqs_sieve_one(qs->stride_buf,width,prime,u,qs->Adiv_log[j]);
      }
    }
    for (unsigned j=qs->sievebegink;j<qs->nFBk;++j) {
      unsigned prime=qs->FBk[j];
      unsigned u=stride_root(qs->FBk_start[j],prime,r,shift);
      kmpqs_sieve_one(qs->stride_buf,width,prime,u,qs->FBk_log[j]);
    }
#ifdef STRIDE_AUDIT
    for (unsigned j=0;j<width;++j)
      if (qs->stride_buf[j]!=qs->stride_exact[r+(j<<shift)]) {
        fprintf(stderr,"stride score mismatch index %u width %u level %u: %u != %u\n",
                r+(j<<shift),length,stride_level,qs->stride_buf[j],qs->stride_exact[r+(j<<shift)]);
        abort();
      }
#endif
    stride_emit(qs->sievearray,qs->stride_buf,width,r,shift);
  }
  qs->FB[2*qs->nFB]=sentinel;
}
