/* Included after TIFA's private two-limb residue and Montgomery primitives. */
#if PACKED_X_ABI && GMP_NAIL_BITS == 0 && GMP_LIMB_BITS == 64 && defined(__SIZEOF_INT128__) && UINTPTR_MAX == UINT64_MAX
#include <stddef.h>
typedef struct { uint64_t v[2]; } packed_x_word_t;
typedef struct { uint64_t pending; uint32_t has_pending, negative; } packed_x_state_t;
_Static_assert(CHAR_BIT == 8 && sizeof(int)==4 && INT_MAX==INT32_MAX && INT_MIN==INT32_MIN,
               "expected signed 32-bit GMP sizes");
_Static_assert(sizeof(mp_limb_t)==8 && sizeof(void*)==8 && GMP_NUMB_BITS==64, "expected full u64 limbs");
_Static_assert(sizeof(__mpz_struct)==16 && _Alignof(__mpz_struct)==8 && sizeof(mpz_t)==16 &&
               offsetof(__mpz_struct,_mp_alloc)==0 && offsetof(__mpz_struct,_mp_size)==4 &&
               offsetof(__mpz_struct,_mp_d)==8, "unexpected GMP structure layout");
_Static_assert(_Generic(((__mpz_struct*)0)->_mp_size,int:1,default:0) &&
               _Generic(((__mpz_struct*)0)->_mp_alloc,int:1,default:0), "GMP counts must be signed int");
_Static_assert(sizeof(packed_x_word_t)==16 && _Alignof(packed_x_word_t)==8 &&
               offsetof(packed_x_word_t,v)==0 && sizeof(packed_x_state_t)==16 &&
               _Alignof(packed_x_state_t)==8 && offsetof(packed_x_state_t,pending)==0 &&
               offsetof(packed_x_state_t,has_pending)==8 && offsetof(packed_x_state_t,negative)==12,
               "unexpected Rust ABI");
#define USE_PACKED_X 1
#ifndef PACKED_X_ABI_PROBE
extern uint32_t tifa_pack_x_terms(const void *rows,const uint32_t *ids,uint32_t len,
                                  packed_x_word_t *out,uint32_t *wide,packed_x_state_t *state);
static uint32_t packed_x(uint64_t x[2],const mpz_t *rows,const uint32_t *ids,
                         uint32_t len,mpz_srcptr n,const mont2_t *mod,mpz_ptr scratch) {
    packed_x_state_t state={0};
    packed_x_word_t words[64];
    uint32_t wide[128], reductions=0;
    while (len) {
        uint32_t take=len<128 ? len : 128;
        const uint32_t counts=tifa_pack_x_terms(rows,ids,take,words,wide,&state);
        uint32_t pairs=counts&65535U, big=counts>>16;
        for (uint32_t j=0;j<pairs;j++)
            mont2_mul(x,x,words[j].v,mod);
        for (uint32_t j=0;j<big;j++) {
            uint64_t b[2];
            mont2_residue(b,rows[wide[j]],n,mod,scratch);
            mont2_mul(x,x,b,mod);
        }
        reductions+=pairs+big;
        ids+=take;
        len-=take;
    }
    if (state.has_pending) {
        uint64_t b[2]={state.pending,0};
        mont2_mul(x,x,b,mod);
        reductions++;
    }
    if (state.negative && (x[0] || x[1])) {
        const uint64_t borrow=mod->n[0]<x[0];
        x[0]=mod->n[0]-x[0];
        x[1]=mod->n[1]-x[1]-borrow;
    }
    return reductions;
}
#endif
#else
#define USE_PACKED_X 0
#endif
