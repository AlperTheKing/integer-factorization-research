/* Included in a temporary copy of the pinned scalar source before its default
   stage-two function. The per-query counters are read outside the factor call. */
static uint64_t sw_counts[9];
static uint64_t sw_detail[10];
static int sw_change;
void sw_reset(int enabled) { memset(sw_counts, 0, sizeof(sw_counts)); memset(sw_detail,0,sizeof(sw_detail)); sw_change=enabled; }
uint64_t sw_count(int i) { return sw_counts[i]; }
uint64_t sw_get(int i) { return sw_detail[i]; }

static uedw_pt sw_mulsmall(const uedw_pt *p, unsigned int k, const uedw_curve *cv, const uedw_ctx *c)
{
    uedw_pt lo=*p, hi, sum;
    uedw_mdup(p,&hi,cv,c);
    unsigned int bit=1;
    while (bit<=k/2) bit*=2;
    for (bit/=2;bit;bit/=2) {
        uedw_uadd(lo,hi,*p,&sum,c);
        if (k&bit) { uedw_mdup(&hi,&hi,cv,c); lo=sum; }
        else { uedw_mdup(&lo,&lo,cv,c); hi=sum; }
    }
    return lo;
}

static int sw_valid(uedw_pt p, const uedw_ctx *c)
{
    return uedw_bingcd64(c->n,uedw_bingcd64(p.X,p.Z))==1;
}
