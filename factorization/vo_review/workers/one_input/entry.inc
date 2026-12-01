static u256 fixture_call(int id,int role,vo_ctx208_t *ctx,void *channel,int retry) {
    if (id<0 || id>=FIXTURE_COUNT || role<0 || role>2) return u256_zero();
    u256 n=fixture_n[id];
    fixture_id=id; family_role=role; exchange=channel;
#ifdef FIXTURE_AUDIT
    work_polys=work_families=0;
    if (role!=2) {
        char path[1024];
        const char *dir=getenv("VO_CHECK_DIR");
        if (!dir || snprintf(path,sizeof(path),"%s/%02d-%s.tsv",dir,id,role?"coop":"serial") >= (int)sizeof(path)) abort();
        ledger=fopen(path,"w"); if(!ledger) abort();
        fputs("family\tpoly\tpos\tx\tnegative\tlp1\tlp2\tfactors\n",ledger);
    }
#endif
    vo208_param_t par=vo_siqs208_default_params(u256_bitlen(n));
    par.q_cnt=8; par.lp_mult=104;
    u256 result=retry ? vo_siqs208_factor(ctx,n,NULL) : vo_siqs208_factor_params(ctx,n,&par,NULL);
#ifdef FIXTURE_AUDIT
    {
        char path[1024];
        if (snprintf(path,sizeof(path),"%s/%02d-role%d-work.tsv",getenv("VO_CHECK_DIR"),id,role)>=(int)sizeof(path)) abort();
        FILE *out=fopen(path,"w"); if (!out) abort();
        fprintf(out,"families\tpolys\n%u\t%u\n",work_families,work_polys);
        if (fclose(out)) abort();
    }
    if (role!=2) { if(fclose(ledger)) abort(); ledger=NULL; }
#endif
    fixture_id=-1; family_role=0; exchange=NULL;
    return result;
}
u256 fixture_pass(int id,int role,vo_ctx208_t *ctx,void *channel) {
    return fixture_call(id,role,ctx,channel,0);
}
u256 fixture_retry(int id,vo_ctx208_t *ctx) {
    return fixture_call(id,0,ctx,NULL,1);
}
