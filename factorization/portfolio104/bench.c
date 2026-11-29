/* One complete factorization per call, on single, synthetic two-limb inputs. */
#define _GNU_SOURCE
#include "../batch104/experiment.h"
#include <flint/ulong_extras.h>
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#ifdef __APPLE__
#include <mach/mach_time.h>
#endif

void service(Word n, Factors *out, unsigned method);
void service_init(void);
void service_clear(void);
const char *service_name(unsigned method);

#if defined(PORTFOLIO_FORMS)
enum { METHODS = 17 };
#elif defined(PORTFOLIO_ROOTS)
enum { METHODS = 12 };
#elif defined(PORTFOLIO_SUBSUM)
enum { METHODS = 14 };
#elif defined(PORTFOLIO_ISOGENY)
enum { METHODS = 18 };
#else
enum { METHODS = 12 };
#endif
enum { REPEATS = 6, DEFAULT_COUNT = 192, MIN_BITS = 72, MAX_BITS = 104,
       WIDTHS = MAX_BITS - MIN_BITS + 1, OVERHEAD_SAMPLES = 1001 };
typedef struct {
    Word n;
    Factors factors;
    unsigned bits, least_bits, omega;
} Input;
typedef struct { uint64_t wall, cpu; } Stamp;

static void fail(const char *message)
{
    fprintf(stderr, "%s\n", message);
    exit(EXIT_FAILURE);
}

#ifdef __APPLE__
static mach_timebase_info_data_t timebase;
static uint64_t wall_ticks(void) { return mach_absolute_time(); }
static uint64_t wall_ns(uint64_t ticks)
{
    return (uint64_t)((Word)ticks * timebase.numer / timebase.denom);
}
#else
static uint64_t wall_ticks(void)
{
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &t)) fail("wall clock failed");
    return (uint64_t)t.tv_sec * UINT64_C(1000000000) + (uint64_t)t.tv_nsec;
}
static uint64_t wall_ns(uint64_t ticks) { return ticks; }
#endif

static uint64_t cpu_ns(void)
{
    struct timespec t;
    if (clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t)) fail("thread CPU clock failed");
    return (uint64_t)t.tv_sec * UINT64_C(1000000000) + (uint64_t)t.tv_nsec;
}

/* Keep the wall interval closest to the operation; the CPU interval also includes
   both wall reads. Capture both endpoints before conversion or reporting. */
static Stamp begin_call(void)
{
    Stamp t;
    t.cpu = cpu_ns();
    t.wall = wall_ticks();
    return t;
}

static Stamp end_call(Stamp start)
{
    uint64_t end = wall_ticks();
    uint64_t cpu = cpu_ns();
    return (Stamp){wall_ns(end - start.wall), cpu - start.cpu};
}

static int compare_ns(const void *left, const void *right)
{
    uint64_t a = *(const uint64_t *)left, b = *(const uint64_t *)right;
    return (a > b) - (a < b);
}

static void report_clocks(void)
{
    struct timespec res;
    if (clock_getres(CLOCK_THREAD_CPUTIME_ID, &res)) fail("cannot read clock resolution");
    uint64_t cpu_res = (uint64_t)res.tv_sec * UINT64_C(1000000000) + (uint64_t)res.tv_nsec;
#ifdef __APPLE__
    if (mach_timebase_info(&timebase) != KERN_SUCCESS || !timebase.denom)
        fail("mach_timebase_info failed");
    printf("# wall_clock=mach_absolute_time ns_per_tick=%u/%u", timebase.numer, timebase.denom);
#else
    if (clock_getres(CLOCK_MONOTONIC_RAW, &res)) fail("cannot read raw clock resolution");
    printf("# wall_clock=CLOCK_MONOTONIC_RAW wall_resolution_ns=%" PRIu64,
           (uint64_t)res.tv_sec * UINT64_C(1000000000) + (uint64_t)res.tv_nsec);
#endif
    printf(" cpu_clock=CLOCK_THREAD_CPUTIME_ID cpu_reported_resolution_ns=%" PRIu64 "\n", cpu_res);
    uint64_t wall[OVERHEAD_SAMPLES], cpu[OVERHEAD_SAMPLES];
    for (unsigned i = 0; i < OVERHEAD_SAMPLES; ++i) {
        Stamp start = begin_call(), elapsed = end_call(start);
        wall[i] = elapsed.wall;
        cpu[i] = elapsed.cpu;
    }
    qsort(wall, OVERHEAD_SAMPLES, sizeof(*wall), compare_ns);
    qsort(cpu, OVERHEAD_SAMPLES, sizeof(*cpu), compare_ns);
    printf("# empty_bracket_samples=%d wall_min_ns=%" PRIu64 " wall_median_ns=%" PRIu64
           " cpu_min_ns=%" PRIu64 " cpu_median_ns=%" PRIu64 " overhead_subtracted=0\n",
           OVERHEAD_SAMPLES, wall[0], wall[OVERHEAD_SAMPLES / 2], cpu[0], cpu[OVERHEAD_SAMPLES / 2]);
}

static uint64_t next_word(uint64_t *state)
{
    uint64_t z = (*state += UINT64_C(0x9e3779b97f4a7c15));
    z = (z ^ (z >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)) * UINT64_C(0x94d049bb133111eb);
    return z ^ (z >> 31);
}

static unsigned draw_width(uint64_t *state)
{
    uint64_t r, threshold = (UINT64_C(0) - WIDTHS) % WIDTHS;
    do { r = next_word(state); } while (r < threshold);
    return MIN_BITS + (unsigned)(r % WIDTHS);
}

static Word draw_uniform(unsigned bits, uint64_t *state)
{
    uint64_t lo = next_word(state);
    Word r = ((Word)next_word(state) << 64) | lo;
    Word top = (Word)1 << (bits - 1);
    return top | (r & (top - 1));
}

static uint64_t draw_prime(unsigned width, uint64_t *state)
{
    uint64_t p, top = UINT64_C(1) << (width - 1);
    do { p = top | 1 | (next_word(state) & (top - 1)); } while (!n_is_prime(p));
    return p;
}

static Word draw_balanced_product(unsigned bits, unsigned factors, uint64_t *state)
{
    Word n;
    do {
        n = 1;
        for (unsigned j = 0; j < factors; ++j)
            n *= draw_prime(bits / factors + (j < bits % factors), state);
    } while (n < ((Word)1 << (bits - 1)));
    return n;
}

static unsigned bit_count(Word n)
{
    uint64_t hi = (uint64_t)(n >> 64);
    return hi ? 128u - (unsigned)__builtin_clzll(hi) : 64u - (unsigned)__builtin_clzll((uint64_t)n);
}

static void certify(Input *input)
{
    Word n = input->n, remaining = n, least = n;
    Factors *f = &input->factors;
    f->count = 0;
    back_factor(n, f, 0);
    if (!f->count || f->count > PRIME_SLOTS) fail("invalid certified factor count");
    input->omega = 0;
    for (unsigned j = 0; j < f->count; ++j) {
        Word p = f->prime[j];
        unsigned e = f->exp[j];
        if (p < 2 || !e || e > MAX_BITS || !prove_prime(p)) fail("reference factor failed certification");
        for (unsigned k = 0; k < j; ++k)
            if (f->prime[k] == p) fail("duplicate reference entry");
        for (unsigned k = 0; k < e; ++k) {
            if (remaining % p) fail("invalid reference product");
            remaining /= p;
        }
        if (p < least) least = p;
        input->omega += e;
    }
    if (remaining != 1) fail("incomplete reference product");
    input->least_bits = bit_count(least);
}

static int matches(const Factors *got, const Factors *expected)
{
    if (got->count != expected->count) return 0;
    uint32_t seen = 0;
    for (unsigned j = 0; j < got->count; ++j) {
        unsigned i = 0;
        while (i < expected->count && expected->prime[i] != got->prime[j]) ++i;
        if (i == expected->count || (seen & (UINT32_C(1) << i)) || got->exp[j] != expected->exp[i]) return 0;
        seen |= UINT32_C(1) << i;
    }
    return 1;
}

static void benchmark(const Input *input, size_t id, uint64_t seed, const char *panel)
{
    Stamp times[METHODS][REPEATS];
    unsigned base = (unsigned)(id % METHODS);
    for (int rep = -1; rep < REPEATS; ++rep) {
        unsigned first = (base + (rep < 0 ? METHODS - 1 : 2u * (unsigned)rep)) % METHODS;
        for (unsigned slot = 0; slot < METHODS; ++slot) {
            unsigned m = (first + ((id & 1) ? METHODS - slot : slot)) % METHODS;
            Factors result;
            memset(&result, 0xff, sizeof(result));
            result.count = 0;
            if (rep < 0) {
                service(input->n, &result, m);
            } else {
                Stamp start = begin_call();
                service(input->n, &result, m);
                times[m][rep] = end_call(start);
            }
            if (!matches(&result, &input->factors)) {
                fprintf(stderr, "wrong output: seed=%" PRIu64 " panel=%s input=%zu n=%" PRIx64
                        "%016" PRIx64 " method=%u rep=%d\n", seed, panel, id,
                        (uint64_t)(input->n >> 64), (uint64_t)input->n, m, rep);
                exit(EXIT_FAILURE);
            }
        }
    }
    for (unsigned m = 0; m < METHODS; ++m) {
        printf("%" PRIu64 "\t%s\t%zu\t%" PRIx64 "%016" PRIx64 "\t%u\t%u\t%u\t%u\t%s",
               seed, panel, id, (uint64_t)(input->n >> 64), (uint64_t)input->n,
               input->bits, input->least_bits, input->omega, m, service_name(m));
        for (unsigned clock = 0; clock < 2; ++clock) {
            putchar('\t');
            for (unsigned rep = 0; rep < REPEATS; ++rep)
                printf("%s%" PRIu64, rep ? "," : "", clock ? times[m][rep].cpu : times[m][rep].wall);
        }
        putchar('\n');
    }
}

static void run_panel(Input *inputs, size_t count, uint64_t seed, unsigned population)
{
    static const char *const labels[] = {"uniform", "three-prime", "two-prime"};
    static const unsigned factor_counts[] = {0, 3, 2};
    uint64_t state = seed ^ population, digest = UINT64_C(14695981039346656037);
    const char *panel = labels[population];
    unsigned factors = factor_counts[population];
    for (size_t i = 0; i < count; ++i) {
        Input *item = &inputs[i];
        item->bits = draw_width(&state);
        item->n = factors ? draw_balanced_product(item->bits, factors, &state) : draw_uniform(item->bits, &state);
        if (bit_count(item->n) != item->bits) fail("input width mismatch");
        certify(item);
        if (factors && item->omega != factors) fail("balanced product has wrong multiplicity");
        for (unsigned j = 0; j < 16; ++j)
            digest = (digest ^ (uint8_t)(item->n >> (8 * j))) * UINT64_C(1099511628211);
    }
    printf("# panel seed=%" PRIu64 " panel=%s count=%zu fnv1a_le16=%016" PRIx64 "\n",
           seed, panel, count, digest);
    fflush(stdout);
    for (size_t i = 0; i < count; ++i) benchmark(&inputs[i], i, seed, panel);
    fflush(stdout);
}

static uint64_t parse_uint(const char *text)
{
    if (text[0] < '0' || text[0] > '9') fail("expected unsigned integer");
    errno = 0;
    char *end;
    uintmax_t n = strtoumax(text, &end, 10);
    if (errno || *end || n > UINT64_MAX) fail("invalid unsigned integer");
    return (uint64_t)n;
}

int main(int argc, char **argv)
{
#if defined(PORTFOLIO_FORMS)
    uint64_t seeds[32] = {104681, 104693, 104711};
#elif defined(PORTFOLIO_MOMENT)
    uint64_t seeds[32] = {104561, 104579, 104597};
#elif defined(PORTFOLIO_SUBSUM)
    uint64_t seeds[32] = {104341, 104347, 104359};
#elif defined(PORTFOLIO_ISOGENY)
    uint64_t seeds[32] = {104281, 104287, 104311};
#elif defined(PORTFOLIO_CM)
    uint64_t seeds[32] = {104251, 104257, 104273};
#elif defined(PORTFOLIO_SHIFT)
    uint64_t seeds[32] = {104207, 104221, 104239};
#else
    uint64_t seeds[32] = {104173, 104179, 104197};
#endif
#if defined(PORTFOLIO_SUBSUM) || defined(PORTFOLIO_MOMENT) || defined(PORTFOLIO_FORMS)
    const unsigned populations = 3;
    size_t nseeds = 0, count = 32;
#elif defined(PORTFOLIO_CM)
    const unsigned populations = 3;
    size_t nseeds = 0, count = 128;
#else
    const unsigned populations = 2;
    size_t nseeds = 0, count = DEFAULT_COUNT;
#endif
    for (int i = 1; i < argc; i += 2) {
        if (i + 1 == argc) fail("missing option value");
        uint64_t value = parse_uint(argv[i + 1]);
        if (!strcmp(argv[i], "--seed") && nseeds < sizeof(seeds) / sizeof(*seeds)) {
            seeds[nseeds++] = value;
        } else if (!strcmp(argv[i], "--count")) {
            if (!value || value > SIZE_MAX / sizeof(Input)) fail("invalid count");
            count = (size_t)value;
        } else {
            fail("usage: portfolio104 [--count N] [--seed S ...]");
        }
    }
    if (!nseeds) nseeds = 3;
    report_clocks();
    Stamp start = begin_call();
    service_init();
    Stamp init = end_call(start);
    if (flint_get_num_threads() != 1) fail("single-thread FLINT required");
    printf("# cold_service_init_wall_ns=%" PRIu64 " cold_service_init_cpu_ns=%" PRIu64
           " FLINT=%s GMP=%s threads=1\n", init.wall, init.cpu, FLINT_VERSION, gmp_version);
    printf("# method_count=%d\n", METHODS);
    printf("# order: zero-based input_id i, measured repetition r=0..5, slot j=0..%d; "
         "method=(i+2*r+sign*j) mod %d, sign=+1 for even i and -1 for odd i. "
         "One prior warmup per method with 2*r replaced by -1.\n", METHODS - 1, METHODS);
    puts("seed\tpanel\tinput_id\tn_hex\tbits\tleast_factor_bits\tomega\tmethod_id\tmethod\twall_ns\tcpu_ns");
    Input *inputs = calloc(count, sizeof(*inputs));
    if (!inputs) fail("allocation failed");
    for (size_t s = 0; s < nseeds; ++s)
        for (unsigned p = 0; p < populations; ++p)
            run_panel(inputs, count, seeds[s], p);
    free(inputs);
    proof_clear();
    service_clear();
    if (fflush(stdout) || ferror(stdout)) fail("failed to write benchmark output");
    return 0;
}
