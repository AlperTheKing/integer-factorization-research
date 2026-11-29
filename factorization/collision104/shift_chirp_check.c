/* Build with shift.c compiled using -DSHIFT_CHIRP. The private inclusion
   exposes each polynomial value to an independent ordinary-ring GMP oracle. */
#include "shift_chirp.c"
#include <assert.h>
#include <stdio.h>

static void as_mpz(mpz_t x,CWord v)
{
    uint64_t words[]={(uint64_t)v,(uint64_t)(v>>64)};
    mpz_import(x,2,-1,8,0,0,words);
}

static CWord as_word(const mpz_t x)
{
    size_t count;
    uint64_t words[2]={0};
    assert(mpz_sgn(x)>=0 && mpz_sizeinbase(x,2)<=128);
    mpz_export(words,&count,-1,8,0,0,x);
    return (CWord)words[1]<<64|words[0];
}

static unsigned decisions,wide,restored,exact_squares,values,unit_denoms,nonunit_denoms;

static void matched(CWord n,unsigned bound,unsigned h,int grid)
{
    ShiftStats a,b;
    CWord f=shift_split(n,bound,h,8+grid,&a),g=shift_split(n,bound,h,12+grid,&b);
    assert(!!f==!!g && a.stage==b.stage && a.comparisons==b.comparisons);
    assert(!g || (g>1 && g<n && n%g==0));
    restored+=b.recovered; exact_squares+=b.square_hit;
    ++decisions; wide+=n>>64 ? 1 : 0;
}

static void check_values(CWord n,unsigned x,unsigned h,int grid)
{
    mpz_t z,zi,mod,y,stride,r,baby,t,expected,v,prod,step;
    mpz_inits(z,zi,mod,y,stride,r,baby,t,expected,v,prod,step,NULL);
    as_mpz(mod,n); mpz_set_ui(z,x);
    assert(mpz_invert(zi,z,mod));
    mpz_set_ui(r,1); mpz_mul_2exp(r,r,128);
    mpz_mul(t,z,r); mpz_mod(t,t,mod); CWord zm=as_word(t);
    mpz_mul(t,zi,r); mpz_mod(t,t,mod); CWord zim=as_word(t);
    unsigned jmax=grid ? h : 15*(h/4);
    if (grid) {
        mpz_mul_ui(t,mod,4); mpz_sub_ui(t,t,1); mpz_sqrt(t,t);
        mpz_sub(stride,mod,t);
    } else mpz_set_ui(stride,2*jmax);
    Mod m=modulus(n); Poly p={0}; CollisionStats st={0};
    unsigned d=2*h+2*grid,base=grid ? 2*h : h/4;
    poly_space(&p,d,h,&st);
    assert(st.scratch_bytes+2*(base+1)*sizeof(CWord)==shift_chirp_bytes(h,grid));
    baby_poly(&p,&m,zm,zim,h,grid,&st);
    mpz_powm(v,z,stride,mod);
    evaluate(&p,&m,unit_pow(&m,zm,as_word(stride)),unit_pow(&m,zim,as_word(stride)),h,&st);
    mpz_powm_ui(step,z,grid ? 1 : 30,mod); mpz_set_ui(y,1); mpz_set_ui(prod,1);
    for (unsigned i=0;i<base;++i) {
        mpz_mul(y,y,step); mpz_mod(y,y,mod); mpz_sub_ui(t,y,1);
        mpz_mul(prod,prod,t); mpz_mod(prod,prod,mod);
    }
    mpz_gcd(t,prod,mod);
    if (mpz_cmp_ui(t,1)==0) ++unit_denoms; else ++nonunit_denoms;
    unsigned rows[]={1,2,h/2,h};
    for (unsigned k=0;k<4;++k) {
        unsigned row=rows[k],i=row-1;
        mpz_powm_ui(y,v,row,mod);
        mpz_powm_ui(expected,v,(unsigned long)i*(i-1)/2,mod);
        mpz_powm_ui(baby,zi,jmax,mod);
        for (int j=-(int)jmax;j<=(int)jmax;++j) {
            if (grid || (j%2 && j%3 && j%5)) {
                mpz_sub(t,y,baby); mpz_mul(expected,expected,t); mpz_mod(expected,expected,mod);
                if (j==0) { mpz_mul(expected,expected,t); mpz_mod(expected,expected,mod); }
            }
            mpz_mul(baby,baby,z); mpz_mod(baby,baby,mod);
        }
        mpz_mul(expected,expected,r); mpz_mod(expected,expected,mod);
        assert(as_word(expected)==unpack_product(&m,p.product,d+i));
        ++values;
    }
    poly_clear(&p); mpz_clears(z,zi,mod,y,stride,r,baby,t,expected,v,prod,step,NULL);
}

int main(void)
{
    const unsigned bs[]={2,3,7,19,64,257,1024};
    for (unsigned n=3;n<2800;n+=2) for (int g=0;g<2;++g)
        matched(n,bs[(n/8+g)%7],4u<<((n/2+g)%4),g);
    matched(15893,2,4,1); /* 23 and 691 localize only through opposite signs. */
    for (int g=0;g<2;++g) matched(15893,2,256,g);
    const CWord wide_n=(CWord)UINT64_C(0xc612060c95d55)*UINT64_C(0xd99b6ef5c77e9);
    for (int g=0;g<2;++g) {
        for (unsigned h=4;h<=256;h*=2) matched(wide_n,64,h,g);
        matched(wide_n,1024,2048,g);
        for (unsigned h=4;h<=256;h*=2) {
            check_values(121,2,h,g);
            check_values(15893,2,h,g);
            check_values(wide_n,2,h,g);
        }
        check_values(wide_n,2,2048,g); check_values(wide_n,2,8192,g);
    }
    assert(restored && exact_squares && unit_denoms && nonunit_denoms);
    printf("FLINT_matched_decisions=%u wide=%u localized=%u square_recoveries=%u "
           "GMP_polynomial_rows=%u unit_denominator_cases=%u nonunit_denominator_cases=%u "
           "wheel_H2048_heap_bytes=%zu grid_H2048_heap_bytes=%zu\n",
           decisions,wide,restored,exact_squares,values,unit_denoms,nonunit_denoms,
           shift_chirp_bytes(2048,0),shift_chirp_bytes(2048,1));
}
