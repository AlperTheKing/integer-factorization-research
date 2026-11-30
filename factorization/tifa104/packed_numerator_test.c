/* Appended only to the diagnostic extraction translation unit. */
#if USE_PACKED_X
static void verify_x(mpz_srcptr n, mpz_srcptr got, const mpz_t* rows,
                     const uint32_t *ids,uint32_t len,uint32_t reductions,int log) {
    mpz_t expected;
    mpz_init_set_ui(expected,1);
    uint32_t big=0,negative_small=0;
    for (uint32_t i=0;i<len;i++) {
        mpz_srcptr v=rows[ids[i]];
        big+=mpz_size(v)>1;
        negative_small+=mpz_size(v)<=1 && mpz_sgn(v)<0;
        mpz_mul(expected,expected,v);
        mpz_mod(expected,expected,n);
    }
    if (mpz_cmp(expected,got) || reductions!=big+(len-big+1)/2) abort();
    if (log) gmp_fprintf(stderr,"PNX %Zx %u %u %u %u\n",n,len,big,negative_small,reductions);
    mpz_clear(expected);
}
int test_x(void) {
    mpz_t n,scratch,result,rows[258]; uint32_t ids[258];
    mpz_inits(n,scratch,result,NULL);
    for (uint32_t i=0;i<258;i++){ mpz_init(rows[i]); ids[i]=(i*37)%258; }
    unsigned checks=0;
    for (unsigned bits=2;bits<=128;bits++){
        mpz_set_ui(n,1); mpz_mul_2exp(n,n,bits); mpz_sub_ui(n,n,1);
        mont2_t mod;
        if(!mont2_init(&mod,n)) abort();
        for(unsigned pattern=0;pattern<12;pattern++){
            for(uint32_t i=0;i<258;i++){
                const unsigned tag=(pattern+i)%11;
                if (tag==0 && pattern%3==0) mpz_set_ui(rows[i],0);
                else if(tag<3) mpz_set_ui(rows[i],UINT64_MAX-i%3);
                else if(tag<6) mpz_set_ui(rows[i],1+i*135791357ULL);
                else if(tag<8){ mpz_set_ui(rows[i],1);mpz_mul_2exp(rows[i],rows[i],64+5*tag);mpz_add_ui(rows[i],rows[i],i); }
                else if(tag==8) mpz_set(rows[i],n);
                else { mpz_set_ui(rows[i],1);mpz_mul_2exp(rows[i],rows[i],130+7*tag);mpz_add(rows[i],rows[i],n); }
                if ((i%3==0)^!!(pattern&1)) mpz_neg(rows[i],rows[i]);
            }
            const uint32_t lengths[]={0,1,2,7,127,128,129,255,256,257,258};
            for (uint32_t j=0;j<sizeof(lengths)/sizeof(*lengths);j++){
                uint32_t len=lengths[j];uint64_t x[2]={1,0};
                uint32_t k=packed_x(x,len?rows:NULL,len?ids:NULL,len,n,&mod,scratch);
                mont2_unscale(x,k,&mod);mpz_set_mont2(result,x);
                verify_x(n,result,rows,ids,len,k,0);checks++;
            }
        }
    }
    for (uint32_t i=0;i<258;i++) mpz_clear(rows[i]);
    mpz_clears(n,scratch,result,NULL);
    printf("GMP X products verified %u\n",checks);
    return 0;
}
#else
int test_x(void){return 77;}
#endif
