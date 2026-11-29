/* One Harvey-style polynomial of all giant targets, evaluated at powers of 2.
   Each ab target contributes a short geometric progression of scaled giants. */
static void all_values(Poly *p,const Mod *m,unsigned babies,CollisionStats *st)
{
    unsigned r=p->degree;
    for (unsigned width=1;width<r;width*=2) {
        for (unsigned first=0;first+width<r;first+=2*width) {
            unsigned b=r-first-width;
            merge_monic(p,m,first,width,b<width ? b : width,st);
        }
    }
    p->coeff[r]=m->one;
    CWord c=m->one,step=m->one;
    for (unsigned j=0;j<=r;++j) {
        pack(p->left,r-j,multiply(m,p->coeff[j],c));
        c=multiply(m,c,step);
        step=(step+((step&1) ? m->n : 0))>>1;
    }
    c=step=m->one;
    for (unsigned j=0;j<r+babies;++j) {
        pack(p->right,j,c);
        c=multiply(m,c,step); step=twice(m,step);
    }
    convolution(p,r+1,r+babies,st);
}

static CWord value_recovery(Poly *p,Search *s,unsigned pairs,unsigned d,unsigned g,CWord stride)
{
    Mod *m=&s->mod;
    CollisionStats *st=s->stats;
    CWord baby=m->one;
    for (unsigned j=0;j<d;++j) {
        ++st->gcds;
        CWord h=gcd_word(unpack_product(m,p->product,p->degree+j),m->n);
        if (h>1 && h<m->n) return h;
        if (h==m->n) {
            for (unsigned k=0;k<pairs;++k) {
                CWord giant=s[k].target;
                for (unsigned i=0;i<g;++i) {
                    h=single(s+k,difference(m,giant,baby),i*d+j);
                    if (h) {
                        st->hit_a=s[k].pair.a; st->hit_b=s[k].pair.b;
                        return h;
                    }
                    giant=multiply(m,giant,stride);
                }
            }
        }
        baby=twice(m,baby);
    }
    return 0;
}

static CWord collective(Mod m,unsigned pairs,unsigned terms,CollisionStats *st)
{
    unsigned d=1;
    while (2*d<=terms && (uint64_t)4*d*d<=(uint64_t)pairs*terms) d*=2;
    unsigned g=terms/d,full=d*g,r=pairs*g;
    if (r>=65535) abort();
    Poly p={0};
    poly_space(&p,r,d,st);
    Search search[COLLISION_PAIRS];
    Targets t={0};
    CWord stride=power_two(&m,d,1);
    for (unsigned k=0;k<pairs;++k) {
        search[k]=(Search){.mod=m,.stats=st,.pair=oriented[k]};
        make_target(search+k,&t,pairs);
        CWord y=search[k].target;
        for (unsigned i=0;i<g;++i) {
            p.coeff[k*g+i]=m.n-y;
            y=multiply(&m,y,stride);
        }
    }
    all_values(&p,&m,d,st);
    CWord product=m.one;
    for (unsigned j=0;j<d;++j)
        product=multiply(&m,product,unpack_product(&m,p.product,r+j));
    ++st->gcds; st->pairs=pairs; st->terms=(uint64_t)full*pairs; st->products=d;
    CWord factor=gcd_word(product,m.n);
    if (factor==m.n) { ++st->saturations; factor=value_recovery(&p,search,pairs,d,g,stride); }
    else if (factor==1) factor=0;
    poly_clear(&p);
    if (!factor && full<terms) {
        CWord first=power_two(&m,full,0);
        for (unsigned k=0;k<pairs;++k) {
            factor=grouped(search+k,full,terms-full,terms-full,first);
            if (factor) { st->hit_a=oriented[k].a; st->hit_b=oriented[k].b; break; }
        }
    }
    return factor;
}
