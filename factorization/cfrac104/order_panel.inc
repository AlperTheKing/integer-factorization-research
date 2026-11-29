/* Included only in the order comparison; uses the same valuation sieve and
   collector as the ordinary norm panel. */
Word sss_multiplier_base(SssBase *base, Word n, unsigned k);

static unsigned order_multiplier(Word n)
{
    static const unsigned k[]={1,3,5,7,11,13,15,17,19,21,23,29,31};
    static const int penalty[]={0,141,206,249,307,328,347,363,377,390,401,431,440};
    static const unsigned p[]={3,5,7,11,13,17,19,23,29,31};
    static const int split[]={281,206,166,123,109,91,84,73,62,59};
    static const int ramified[]={94,82,71,56,51,43,40,35,30,28};
    static const unsigned qr[]={0x2,0x12,0x16,0x23a,0x161a,0x1a316,0x30af2,
                                 0x5335e,0x13d122f2,0x121d47b6};
    unsigned rem[10];
    for (unsigned j=0;j<10;++j) rem[j]=(unsigned)(n%p[j]);
    int high=INT_MIN;
    unsigned choice=0;
    for (unsigned i=0;i<sizeof(k)/sizeof(k[0]);++i) {
        if (((unsigned)n*k[i]&7)!=1) continue;
        int score=-penalty[i];
        for (unsigned j=0;j<10;++j) {
            unsigned r=k[i]*rem[j]%p[j];
            if (!r) score+=ramified[j];
            else if ((qr[j]>>r)&1) score+=split[j];
        }
        if (score>high) { high=score; choice=k[i]; }
    }
    return choice;
}

/* Projection to Z/n sends sqrt(D) to zero and omega=(1+sqrt(D))/2
   to 1/2 because n is odd and n divides D. */
static Word half_mod(Word x,Word n)
{
    return (x+(x&1 ? n : 0))/2;
}

CfWord norm_panel_split(CfWord n,unsigned radius,unsigned count,unsigned family,CfStats *out)
{
    if (!collector || radius<1 || radius>MAX_RADIUS || !count || count>64 ||
        family>6 || n<=UINT64_MAX || n>>104) abort();
    if (out) memset(out,0,sizeof(*out));
    if (!(n&1)) return 2;
    unsigned k=family<3 ? 1 : order_multiplier(n);
    Word disc=n*k, factor;
    SssBase base;
    factor=sss_multiplier_base(&base,n,k);
    if (factor) return factor;
    uint64_t root=isqrt_word(disc);
    if ((Word)root*root==disc) {
        /* After removal of primes dividing k, squarefree k implies k=1. */
        if (k!=1 || root<=1 || n%root) abort();
        return root;
    }
    SssStats s={0};
    sss_relations_reset(collector,&base,&s);
    Divider divs[SSS_FB]={{0}};
    for (unsigned i=1;i<SSS_FB;++i) {
        unsigned p=base.p[i];
        Word x=p;
        for (unsigned j=0;j<6;++j) x*=2-p*x;
        divs[i]=(Divider){x,~(Word)0/p};
    }
    unsigned den=((family==2 && (disc&3)==1) || family==5 || family==6) ? 2 : 1;
    unsigned ordinary=family==0 || family==3 || family==6;
    /* For the first convergent of (h+sqrt(D))/den, h=den-1.
       P1=a0*den-h, Q1=(D-P1²)/den.  Both Q0,Q1 are even
       for den=2; later Q/2 are signed integral norms. */
    unsigned h=den-1;
    uint64_t a0=(root+h)/den, p1=a0*den-h;
    Word x0=den==1 ? a0 : half_mod(p1,n);
    Convergent state={p1,(uint64_t)((disc-(Word)p1*p1)/den),den,x0,1,1};
    uint64_t target=isqrt_word(2*disc);
    unsigned size=2*radius+1;
    for (unsigned j=0;j<count && !factor;++j) {
        Polynomial f;
        int64_t left;
        if (ordinary) {
            /* Integral norm t²+(2/den)P1*t+(P1²-D)/den². */
            f=(Polynomial){1,p1,((Signed)((Word)p1*p1)-(Signed)disc)/(den*den),1,x0};
            left=(j&1) ? -(int64_t)(j/2+1)*size : (int64_t)(j/2)*size;
        } else {
            f=choose(&state,n,root,target,radius,radius);
            if (f.a%den || f.c%den) abort();
            f.a/=den;
            f.c/=den;
            uint64_t b=(uint64_t)(f.b<0 ? -f.b : f.b);
            uint64_t a=(uint64_t)(f.a<0 ? -f.a : f.a)*den;
            left=(int64_t)((2*b+a)/(2*a))-radius;
        }
        factor=run_polynomial(&base,divs,f,left,size,&s,den);
    }
    if (out) {
        out->steps=s.candidates; out->smooth=s.full; out->partials=s.partial;
        out->paired=s.pairs; out->dependencies=s.dependencies;
        out->cross_pairs=s.duplicates; out->cross_dependencies=s.capacity_drops;
        out->k[0]=(unsigned)s.progressions; out->k[1]=base.p[SSS_FB-1];
    }
    return factor;
}
