/* Post-hoc ordinary-input crossover. Reuse the same complete service and search call. */
static Time cross(Word n,uint64_t p,uint64_t q,unsigned m,unsigned *k)
{
    extern unsigned lp_observed;
    skip_search=m==1;
    lp_observed=0;
    Time t=complete(n,p,q,m==0 ? CLASSICAL : LONG+3);
    if (split || !lp_observed || (*k && lp_observed!=*k)) abort();
    *k=lp_observed;
    return t;
}

static void benchmark(Word n,uint64_t p,uint64_t q,unsigned seed,unsigned id,unsigned bits,
                      const char *hex,const char *panel)
{
    if (strcmp(panel,"ordinary")) return;
    Time runs[9][6];
    uint64_t state=(uint64_t)n^seed;
    unsigned k=0;
    (void)cross(n,p,q,0,&k);
    for (int rep=0;rep<6;++rep) {
        unsigned order[]={0,1,2,3,4,5,6,7,8};
        for (unsigned j=8;j>0;--j) {
            state=state*UINT64_C(6364136223846793005)+UINT64_C(1442695040888963407);
            unsigned t=(state>>32)%(j+1),x=order[j]; order[j]=order[t];order[t]=x;
        }
        for (unsigned j=0;j<9;++j) {
            unsigned t=order[j];
            (void)cross(n,p,q,t/3,&k);
            runs[t][rep]=cross(n,p,q,t%3,&k);
        }
    }
    for (unsigned t=0;t<9;++t) {
        printf("%u\t%u\t%u\t%s\t%u\t%u\t%u",seed,id,bits,hex,t/3,t%3,k);
        for (unsigned cpu=0;cpu<2;++cpu) {
            putchar('\t');
            for (unsigned j=0;j<6;++j) printf("%s%" PRIu64,j?",":"",cpu?runs[t][j].cpu:runs[t][j].wall);
        }
        putchar('\n');
    }
}
