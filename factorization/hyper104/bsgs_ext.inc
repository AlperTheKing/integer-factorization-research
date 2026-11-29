/* Prespecified extended-window arms on the replication manifest. */
static Word search(Word n,unsigned m,Counts *s)
{
    enum { SHORT_MASK=4, PLAIN, FILTERED, CRT4, CRT5, SHORT_FILTERED, SHORT_CRT4, SHORT_CRT5 };
    if (m<SHORT_MASK || m>=METHODS) abort();
    if (s) *s=(Counts){.offset=UINT32_MAX};
    if (m==SHORT_MASK || m>=SHORT_FILTERED) {
        HyperStats h={0};
        Word d=hyper_split(n,1,1u<<16,HYPER_STRIDE_MASK,s ? &h : NULL);
        if (s) {
            s->span=h.span; s->survivors=h.survivors; s->roots=h.roots;
            s->blocks=h.blocks; s->offset=h.split_offset; s->hit_k=d!=0;
        }
        if (d || m==SHORT_MASK) return d;
        if (s) s->second=1;
        m=FILTERED+(m-SHORT_FILTERED);
    }
    Word d;
    if (m==PLAIN || m==FILTERED) {
        BsgsStats b={0};
        d=bsgs_split(n,1u<<24,m==FILTERED,s ? &b : NULL);
        if (s) {
            s->left=b.babies; s->right=b.giants; s->survivors+=b.collisions;
            s->roots+=b.square_tests; s->blocks+=b.stride; s->offset=b.offset;
        }
    } else {
        CrtStats c={0};
        d=crt_split(n,1u<<24,m==CRT4 ? 4 : 5,s ? &c : NULL);
        if (s) {
            s->left=c.left; s->right=c.right; s->survivors+=c.candidates;
            s->roots+=c.roots; s->blocks+=c.intervals; s->offset=c.offset;
        }
    }
    if (s) s->hit_k=d!=0;
    return d;
}
