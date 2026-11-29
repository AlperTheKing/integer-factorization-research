#include "stage.c"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>

static uint64_t seed=UINT64_C(0x1236f1347fbab12);
static uint64_t draw(void)
{
    seed^=seed<<13; seed^=seed>>7; seed^=seed<<17;
    return seed;
}

static void set_word(mpz_t z,CWord x)
{
    uint64_t words[]={(uint64_t)x,(uint64_t)(x>>64)};
    mpz_import(z,2,-1,8,0,0,words);
}

static CWord get_word(mpz_srcptr z)
{
    uint64_t w[2]={0};
    size_t count=0;
    assert(mpz_sgn(z)>=0 && mpz_sizeinbase(z,2)<=128);
    mpz_export(w,&count,-1,8,0,0,z);
    return ((CWord)w[1]<<64)|w[0];
}

typedef struct {
    unsigned pair,offset;
    CWord factor;
    unsigned square_recovery,local_only,proper_events;
} Expected;
static uint64_t cases,decisions,products_compared,collective_values,prime_saturations,
                saturated_splits,local_cases,square_cases,mixed_term_cases,wide_targets;

static Expected oracle(CWord n,unsigned pairs,unsigned terms)
{
    mpz_t mod,base,e,rad,start,target,baby,d,g,z,y,h;
    mpz_inits(mod,base,e,rad,start,target,baby,d,g,z,y,h,NULL);
    set_word(mod,n); mpz_set_ui(base,2);
    Expected res={0,UINT_MAX,0,0,0,0};
    unsigned idx=0;
    for (unsigned k=1;k<=64 && idx<pairs && !res.factor;++k) {
        for (unsigned a=1;a<=8 && idx<pairs && !res.factor;++a) {
            unsigned b=k/a;
            if (!b || b>8 || k%a) continue;
            unsigned r=a,s=b;
            while (s) {unsigned t=r%s; r=s;s=t;}
            if (r!=1) continue;
            assert(oriented[idx].a==a && oriented[idx].b==b); ++idx;
            mpz_mul_ui(rad,mod,4*k);
            mpz_sub_ui(start,rad,1); mpz_sqrt(start,start); mpz_add_ui(start,start,1);
            mpz_mul_ui(e,mod,a); mpz_add_ui(e,e,b); mpz_sub(e,e,start);
            mpz_powm(target,base,e,mod); mpz_set_ui(baby,1);
            if (n>>64) {
                Targets data={0};
                Search nat={.mod=modulus(n),.pair=oriented[idx-1]};
                make_target(&nat,&data,idx==1 ? 1 : pairs);
                assert(nat.start==get_word(start));
                mpz_mul_2exp(h,target,128); mpz_mod(h,h,mod);
                assert(nat.target==get_word(h)); ++wide_targets;
            }
            CWord first_prime=0;
            for (unsigned j=0;j<terms;++j) {
                mpz_sub(d,target,baby); mpz_gcd(g,d,mod);
                int global=mpz_cmp(g,mod)==0;
                if (global) {
                    mpz_add_ui(z,start,j); mpz_mul(d,z,z); mpz_sub(d,d,rad);
                    mpz_set_ui(g,1);
                    if (mpz_perfect_square_p(d)) {
                        mpz_sqrt(y,d);
                        mpz_sub(h,z,y);
                        if (mpz_even_p(h)) {
                            mpz_fdiv_q_2exp(h,h,1); mpz_gcd(g,h,mod);
                            if (mpz_cmp_ui(g,1)==0 || mpz_cmp(g,mod)==0) {
                                mpz_add(h,z,y); mpz_fdiv_q_2exp(h,h,1); mpz_gcd(g,h,mod);
                            }
                        }
                    }
                }
                if (mpz_cmp_ui(g,1)>0 && mpz_cmp(g,mod)<0) {
                    CWord found=get_word(g);
                    if (!res.factor) {
                        res.pair=idx; res.offset=j; res.factor=found;
                        res.square_recovery=global;
                        res.local_only=!global;
                    }
                    if (!global && first_prime && first_prime!=found) res.proper_events=1;
                    if (!global) first_prime=found;
                }
                mpz_mul_2exp(baby,baby,1); mpz_mod(baby,baby,mod);
            }
        }
    }
    mpz_clears(mod,base,e,rad,start,target,baby,d,g,z,y,h,NULL);
    return res;
}

static void check(CWord n,unsigned pairs,unsigned terms)
{
    Expected e=oracle(n,pairs,terms);
    for (unsigned mode=0;mode<5;++mode) {
        CollisionStats st;
        CWord d=collision_split(n,pairs,terms,mode,&st);
        assert(!!d==!!e.factor);
        if (d) {
            assert(d>1 && d<n && !(n%d));
            if (mode<4)
                assert(st.pairs==e.pair && st.hit_a==oriented[e.pair-1].a && st.hit_b==oriented[e.pair-1].b);
            else assert(st.pairs==pairs);
            if (!mode) assert(e.offset==st.hit_offset && e.factor==d);
            if (st.saturations) ++saturated_splits;
        } else {
            assert(!st.hit_a && !st.hit_b && st.hit_offset==UINT_MAX);
            if (st.saturations) ++prime_saturations;
        }
        ++decisions;
    }
    square_cases+=e.square_recovery; local_cases+=e.local_only; mixed_term_cases+=e.proper_events;
    ++cases;
}

static void poly_values(CWord n,CWord y,unsigned terms)
{
    Mod m=modulus(n);
    CollisionStats st={0}; Poly p={0};
    poly_init(&p,&m,terms,&st);
    CWord c=m.one,target=multiply(&m,y,m.one);
    /* 'y' here is already a random Montgomery word; use it as such in GMP. */
    for (unsigned j=0;j<=p.degree;++j) {
        pack(p.left,p.degree-j,multiply(&m,c,p.coeff[j]));
        c=multiply(&m,c,target);
    }
    convolution(&p,p.degree+1,p.degree+p.giants,&st);
    mpz_t mod,rr,x,step,one,baby,value,unit,tmp;
    mpz_inits(mod,rr,x,step,one,baby,value,unit,tmp,NULL); set_word(mod,n);
    mpz_set_ui(rr,1); mpz_mul_2exp(rr,rr,128);
    set_word(x,y); assert(mpz_invert(tmp,rr,mod)); mpz_mul(x,x,tmp); mpz_mod(x,x,mod);
    mpz_set_ui(step,1); mpz_mul_2exp(step,step,p.degree); assert(mpz_invert(step,step,mod));
    mpz_set_ui(unit,1); mpz_set_ui(one,1);
    for (unsigned i=0;i<p.giants;++i) {
        mpz_set_ui(baby,1); mpz_set_ui(value,1);
        for (unsigned j=0;j<p.degree;++j) {
            mpz_sub(tmp,x,baby); mpz_mul(value,value,tmp); mpz_mod(value,value,mod);
            mpz_mul_2exp(baby,baby,1); mpz_mod(baby,baby,mod);
        }
        mpz_mul(value,value,unit); mpz_mul(value,value,rr); mpz_mod(value,value,mod);
        assert(unpack_product(&m,p.product,p.degree+i)==get_word(value));
        mpz_mul(unit,unit,one); mpz_mod(unit,unit,mod);
        mpz_mul(one,one,step); mpz_mod(one,one,mod);
        mpz_mul(x,x,step); mpz_mod(x,x,mod);
        ++products_compared;
    }
    mpz_clears(mod,rr,x,step,one,baby,value,unit,tmp,NULL);
    poly_clear(&p);
}

static void check_collective_values(CWord n,unsigned r,unsigned babies)
{
    Mod m=modulus(n);
    CollisionStats st={0};
    Poly p={0};
    poly_space(&p,r,babies,&st);
    mpz_t z,radix,inverse,x,v,t,chirp,step;
    mpz_inits(z,radix,inverse,x,v,t,chirp,step,NULL);
    set_word(z,n); mpz_set_ui(radix,1); mpz_mul_2exp(radix,radix,128);
    assert(mpz_invert(inverse,radix,z));
    mpz_t *roots=malloc(r*sizeof(*roots));
    assert(roots);
    for (unsigned i=0;i<r;++i) {
        CWord root=(((CWord)draw()<<64)|draw())%n;
        p.coeff[i]=difference(&m,0,root);
        mpz_init(roots[i]); set_word(roots[i],root);
        mpz_mul(roots[i],roots[i],inverse); mpz_mod(roots[i],roots[i],z);
    }
    all_values(&p,&m,babies,&st);
    mpz_set_ui(x,1); mpz_set_ui(chirp,1); mpz_set_ui(step,1);
    for (unsigned i=0;i<babies;++i) {
        mpz_mul(v,chirp,radix);
        for (unsigned k=0;k<r;++k) {
            mpz_sub(t,x,roots[k]); mpz_mul(v,v,t); mpz_mod(v,v,z);
        }
        assert(unpack_product(&m,p.product,r+i)==get_word(v));
        mpz_mul_2exp(x,x,1); mpz_mod(x,x,z);
        mpz_mul(chirp,chirp,step); mpz_mod(chirp,chirp,z);
        mpz_mul_2exp(step,step,1); mpz_mod(step,step,z);
        ++collective_values;
    }
    for (unsigned i=0;i<r;++i) mpz_clear(roots[i]);
    mpz_clears(z,radix,inverse,x,v,t,chirp,step,NULL);
    free(roots); poly_clear(&p);
}

int main(void)
{
    for (unsigned n=3;n<260;n+=2) {
        check(n,1,0); check(n,0,8); check(n,1,1); check(n,9,7); check(n,12,33); check(n,43,65);
    }
    for (unsigned i=0;i<96;++i) {
        unsigned bits=66+i%39;
        CWord mask=((CWord)1<<bits)-1;
        CWord n=((((CWord)draw()<<64)|draw())&mask)|((CWord)1<<(bits-1))|1;
        CWord x=(((CWord)draw()<<64)|draw())%n;
        poly_values(n,x,(unsigned[]){1,2,15,63,64,128,130,257,1024,2048,4099,16384}[i%12]);
        check_collective_values(n,(unsigned[]){1,2,3,8,9,16,17,43,128,129,511,513}[i%12],1+i%67);
        check(n,i%3 ? 9 : 43,71+i%7);
    }
    /* Powers of a prime and explicit non-square semiprimes share the same API. */
    check((CWord)2305843009213693951ULL*2147483647,9,2048);
    check(1000003ULL*1000003ULL,17,128);
    assert(local_cases && square_cases && saturated_splits && prime_saturations && mixed_term_cases && wide_targets);
    printf("search_cases=%" PRIu64 " native_decisions=%" PRIu64 " first_local_cases=%" PRIu64
           " first_square_cases=%" PRIu64 " different_local_gcd_cases=%" PRIu64
           " split_after_saturation=%" PRIu64 " miss_after_saturation=%" PRIu64
           " wide_targets_checked=%" PRIu64 " GMP_polynomial_values=%" PRIu64
           " GMP_collective_values=%" PRIu64 "\n",
           cases,decisions,local_cases,square_cases,mixed_term_cases,saturated_splits,prime_saturations,
           wide_targets,products_compared,collective_values);
}
