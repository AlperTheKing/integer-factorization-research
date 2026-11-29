/* Fixed, input-blind schedules. Numbering is shared with ext_bench_report.py. */
static Word search(Word n,unsigned m,Counts *s)
{
    if (m<4 || m>=METHODS) abort();
    if (s) *s=(Counts){.offset=UINT32_MAX};
    if (m<=6 || m>=10) {
        unsigned limit=m==6 ? 1u<<24 : 1u<<16;
        unsigned kernel=m==4 ? HYPER_WHEEL : HYPER_STRIDE_MASK;
        HyperStats h={0};
        Word d=hyper_split(n,1,limit,kernel,s?&h:NULL);
        if (s) {
            s->span=h.span;
            s->survivors=h.survivors;
            s->roots=h.roots;
            s->blocks=h.blocks;
            s->offset=h.split_offset;
            s->hit_k=d!=0;
        }
        if (d || m<=6) return d;
        if (s) s->second=1;
    }
    const unsigned crt_modes[]={1,4,5};
    unsigned kernel=crt_modes[(m-7)%3];
    CrtStats c={0};
    Word d=crt_split(n,1u<<24,kernel,s?&c:NULL);
    if (s) {
        s->survivors+=c.candidates;
        s->roots+=c.roots;
        s->blocks+=c.intervals;
        s->left=c.left;
        s->right=c.right;
        s->offset=c.offset;
        s->hit_k=d!=0;
    }
    return d;
}
