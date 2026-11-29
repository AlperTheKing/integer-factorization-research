/* Separate correctness executable. Never linked into timing binaries. */
#include "native_check.h"
#include "kmpqs.h"
#include <inttypes.h>
#include <stdlib.h>
#include <string.h>

unsigned lp_policy = 1, lp_observed;
static uint64_t polys, positions, odd_hits, dyadic_hits, saturations, synthetic_saturations;
static unsigned seed_label, width;

static void fail(unsigned kernel, unsigned mode, unsigned pos, unsigned got, unsigned expected)
{
    fprintf(stderr, "seed=%u bits=%u kernel=%u mode=%u position=%u got=%u want=%u\n",
            seed_label, width, kernel, mode, pos, got, expected);
    abort();
}

static uint8_t clamp(unsigned score)
{
    return score > UINT8_MAX ? UINT8_MAX : (uint8_t)score;
}

void ad_audit(unsigned kernel, mpz_srcptr kn, const uint16_t *fb, const uint8_t *weights,
              unsigned count, int64_t a, int64_t b, unsigned disp, unsigned len,
              const uint8_t *stock, const uint8_t *floor, AdicPlan *live)
{
    ++polys;
    positions += len;
    /* Q(i) = ((A(i-disp)+B)^2-kN)/A, evaluated exactly, irrespective
       of the native signed-word representation and Hensel root formulas. */
    mpz_t q, diff;
    mpz_init_set_si(q, b);
    mpz_init_set_si(diff, a);
    mpz_submul_ui(q, diff, disp);
    mpz_mul(q, q, q);
    mpz_sub(q, q, kn);
    if (a <= 0 || !mpz_divisible_ui_p(q, (unsigned long)a)) abort();
    mpz_divexact_ui(q, q, (unsigned long)a);
    mpz_mul_si(diff, diff, 1 - 2L*disp);
    mpz_t twice_b;
    mpz_init_set_si(twice_b, b);
    mpz_mul_2exp(twice_b, twice_b, 1);
    mpz_add(diff, diff, twice_b);
    mpz_clear(twice_b);
    uint16_t *odd = calloc(len,sizeof(*odd)), *dyadic = calloc(len,sizeof(*dyadic));
    uint8_t *work = malloc(len);
    if (!odd || !dyadic || !work) abort();
    for (unsigned i = 0; i < len; ++i) {
        unsigned native_tail = mpz_divisible_ui_p(q,32) ? weights[0] : 0;
        if ((uint8_t)(floor[i] + native_tail) != stock[i])
            fail(kernel, 0, i, floor[i] + native_tail, stock[i]);
        for (unsigned m = 64; m <= 1024 && mpz_divisible_ui_p(q,m); m *= 2)
            dyadic[i] += weights[0];
        for (unsigned j = 1; j < count && fb[2*j] <= 31; ++j) {
            unsigned p = fb[2*j];
            for (unsigned m = p*p; m <= 4096 && mpz_divisible_ui_p(q,m); m *= p)
                odd[i] += weights[j];
        }
        odd_hits += odd[i] != 0;
        dyadic_hits += dyadic[i] != 0;
        mpz_add(q, q, diff);
        mpz_add_ui(diff, diff, 2 * (unsigned long)a);
    }
    for (unsigned mode = 1; mode <= 6; ++mode) {
        AdicPlan clean;
        AdicPlan *plan = mode == 4 ? live : &clean;
        if (plan != live) ad_prepare(plan,kn,fb,weights,count,mode);
        const uint8_t *base = mode >= 3 ? floor : stock;
        /* Alternate a native byte baseline with boundary-stress bytes. */
        for (unsigned stress = 0; stress <= 1; ++stress) {
            memcpy(work,base,len);
            if (stress) for (unsigned i = 0; i < len; ++i)
                work[i] = (uint8_t)(253 + (i % 3));
            ad_apply(plan,a,b,disp,work,len,mode);
            for (unsigned i = 0; i < len; ++i) {
                unsigned initial = stress ? 253 + (i % 3) : base[i];
                unsigned exact = initial + (mode <= 4 ? odd[i] : 0) + (mode >= 3 ? dyadic[i] : 0);
                if (mode == 4 && exact > 255) {
                    if (stress) ++synthetic_saturations;
                    else ++saturations;
                }
                if (work[i] != clamp(exact)) fail(kernel,mode,i,work[i],clamp(exact));
            }
        }
    }
    free(odd); free(dyadic); free(work);
    mpz_clear(q); mpz_clear(diff);
}

void *ad_kmpqs1_ctx_new(void);
void *ad_kmpqs3_ctx_new(void);
void ad_kmpqs1_ctx_free(void *);
void ad_kmpqs3_ctx_free(void *);
int ad_kmpqs1_run(void *,mpz_t,size_t,mpz_t **);
int ad_kmpqs3_run(void *,mpz_t,size_t,mpz_t **);

int main(void)
{
    _Static_assert(sizeof(long) == 8, "native audit requires 64-bit long");
    mpz_t n;
    mpz_init(n);
    void *small = ad_kmpqs1_ctx_new(), *large = ad_kmpqs3_ctx_new();
    if (!small || !large) abort();
    char line[192], hex[28];
    unsigned id, read_rows = 0;
    unsigned long p, q;
    if (!fgets(line,sizeof(line),stdin)) return 1;
    puts("seed\tid\tbits\tkernel\tpolynomials\tpositions\todd_nonzero\tdyadic_nonzero\tsaturated\tstress_saturated");
    while (fgets(line,sizeof(line),stdin)) {
        if (sscanf(line,"%u %u %u %27s %lx %lx",&seed_label,&id,&width,hex,&p,&q) != 6 ||
            mpz_set_str(n,hex,16) || mpz_sizeinbase(n,2) != width || width < 72 || width > 104) abort();
        ad_mode = 4;
        ad_tighten = id % 2 ? 0 : 2;
        polys = positions = odd_hits = dyadic_hits = saturations = synthetic_saturations = 0;
        mpz_t *parts = NULL;
        int kernel = width <= KMPQS1_MAX_BITS ? 1 : 3;
        int count = kernel == 1 ? ad_kmpqs1_run(small,n,104,&parts) : ad_kmpqs3_run(large,n,104,&parts);
        if (count != 2 || !parts ||
            !((mpz_cmp_ui(parts[0],p)==0 && mpz_cmp_ui(parts[1],q)==0) ||
              (mpz_cmp_ui(parts[0],q)==0 && mpz_cmp_ui(parts[1],p)==0))) abort();
        printf("%u\t%u\t%u\t%d\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\n",
               seed_label,id,width,kernel,polys,positions,odd_hits,dyadic_hits,saturations,synthetic_saturations);
        ++read_rows;
    }
    ad_kmpqs1_ctx_free(small); ad_kmpqs3_ctx_free(large); mpz_clear(n);
    return ferror(stdin) || !read_rows;
}
