#ifdef __APPLE__
#define _DARWIN_C_SOURCE 1
#endif
#define _POSIX_C_SOURCE 200809L
#include <dlfcn.h>
#include <errno.h>
#include <gmp.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <time.h>

enum { BASE = 168, LIMIT = 997, MAX_BITS = 8192 };
typedef void *(*create_fn)(unsigned);
typedef void (*free_fn)(void *);
typedef int (*extract_fn)(void *, mpz_srcptr, uint32_t *, mpz_ptr, unsigned);
typedef int (*visit_fn)(void *, mpz_srcptr, unsigned long);
typedef int (*full_fn)(void *, mpz_srcptr, visit_fn, void *);
typedef int (*prime_fn)(mpz_srcptr);

struct extra { mpz_t p; unsigned long e; };
struct result {
    uint32_t e[BASE];
    struct extra *extra;
    size_t len, cap;
    int allow_small;
};
static mpz_t ps[BASE];
static int index_of[LIMIT+1];

static uint64_t now(clockid_t clock) {
#ifdef __APPLE__
    if (clock==CLOCK_MONOTONIC) return clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
#endif
    struct timespec ts;
    if (clock_gettime(clock, &ts)) abort();
    return (uint64_t)ts.tv_sec * 1000000000 + ts.tv_nsec;
}
static uint64_t rss_bytes(void) {
    struct rusage usage;
    if (getrusage(RUSAGE_SELF,&usage)) abort();
#ifdef __APPLE__
    return (uint64_t)usage.ru_maxrss;
#else
    return 1024*(uint64_t)usage.ru_maxrss;
#endif
}
static void *load(const char *path) {
    void *library = dlopen(path, RTLD_LOCAL | RTLD_NOW);
    if (!library) { fprintf(stderr, "%s\n", dlerror()); exit(2); }
    return library;
}
static void *symbol(void *lib, const char *name) {
    void *fn = dlsym(lib, name);
    if (!fn) { fprintf(stderr, "%s\n", dlerror()); exit(2); }
    return fn;
}
static void init_primes(void) {
    unsigned n = 0;
    for (unsigned p=2; p<=LIMIT; p++) {
        unsigned j = 2;
        while (j*j <= p && p%j) j++;
        if (j*j <= p) continue;
        mpz_init_set_ui(ps[n], p);
        index_of[p] = ++n;
    }
    if (n != BASE) abort();
}
static int record(void *state, mpz_srcptr p, unsigned long e) {
    struct result *out = state;
    if (!e || e > MAX_BITS || mpz_cmp_ui(p,2)<0) return 0;
    if (mpz_cmp_ui(p,LIMIT)<=0) {
        unsigned k = index_of[mpz_get_ui(p)];
        if (!out->allow_small || !k || out->e[k-1]) return 0;
        out->e[k-1] = (uint32_t)e;
        return 1;
    }
    for (size_t i=0; i<out->len; i++)
        if (mpz_cmp(out->extra[i].p,p)==0) return 0;
    if (out->len == out->cap) {
        size_t cap = out->cap ? 2*out->cap : 4;
        void *mem = realloc(out->extra, cap * sizeof(*out->extra));
        if (!mem) return 0;
        out->extra = mem;
        for (size_t i=out->cap; i<cap; i++) mpz_init(out->extra[i].p);
        out->cap = cap;
    }
    mpz_set(out->extra[out->len].p,p);
    out->extra[out->len++].e = e;
    return 1;
}
static int accepted(int v) { return v==1 || v==2; }

int main(int argc, char **argv) {
    if (argc!=7) { fprintf(stderr,"driver KERNEL REF A4 k|r|f METHOD WORKERS\n"); return 2; }
    char mode=argv[4][0]; unsigned method=(unsigned)strtoul(argv[5],NULL,10);
    unsigned workers=(unsigned)strtoul(argv[6],NULL,10);
    if ((mode!='k' && mode!='r' && mode!='f') || workers<1 || workers>2) return 2;
    uint64_t entry_rss=rss_bytes(), setup=now(CLOCK_MONOTONIC);
    void *refs=load(argv[2]), *lib=mode=='k' ? load(argv[1]) : refs;
    prime_fn decide=(prime_fn)symbol(load(argv[3]),"a4pair_mpz");
    create_fn mk=(create_fn)symbol(lib,mode=='k'?"sa_new":"sa_ref_new");
    free_fn drop=(free_fn)symbol(lib,mode=='k'?"sa_free":"sa_ref_free");
    extract_fn extract=(extract_fn)symbol(lib,mode=='k'?"sa_extract":"sa_ref_extract");
    full_fn full=(full_fn)symbol(refs,"sa_ref_full");
    void *general=((create_fn)symbol(refs,"sa_ref_new"))(5);
    void *ctx=mode=='f' ? general : mk(method);
    if (!general || !ctx) return 2;
    init_primes();
    mpz_t n,r,product,power;
    mpz_inits(n,r,product,power,NULL);
    struct result out={0};
    fprintf(stdout,"setup\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\n",
            now(CLOCK_MONOTONIC)-setup,entry_rss,rss_bytes());
    char *line=NULL; size_t bytes=0;
    while (getline(&line,&bytes,stdin)>0) {
        line[strcspn(line,"\r\n")]='\0';
        uint64_t start=now(CLOCK_MONOTONIC), cpu=now(CLOCK_PROCESS_CPUTIME_ID);
        if (mpz_set_str(n,line,16) || mpz_sgn(n)<=0 || mpz_sizeinbase(n,2)>MAX_BITS) return 3;
        memset(out.e,0,sizeof(out.e)); out.len=0; out.allow_small=(mode=='f');
        unsigned calls=0, rejects=0, residual_ok=0;
        uint64_t extra_time=0, primality=0;
        uint64_t t=now(CLOCK_MONOTONIC);
        if (mode=='f') {
            if (!full(general,n,record,&out)) return 4;
        } else {
            if (!extract(ctx,n,out.e,r,workers) || mpz_sgn(r)<=0 || mpz_cmp(r,n)>0) return 4;
        }
        uint64_t factor=now(CLOCK_MONOTONIC)-t;
        if (mode!='f' && mpz_cmp_ui(r,1)>0) {
            if (mpz_cmp_ui(r,LIMIT)<=0) return 4;
            t=now(CLOCK_MONOTONIC);
            int v=decide(r); calls++;
            primality=now(CLOCK_MONOTONIC)-t;
            if (accepted(v)) {
                if (!record(&out,r,1)) return 4;
                residual_ok=1;
            } else if (v==0) {
                rejects++;
                t=now(CLOCK_MONOTONIC);
                if (!full(general,r,record,&out) || !out.len) return 4;
                extra_time=now(CLOCK_MONOTONIC)-t;
            } else return 4;
        }
        t=now(CLOCK_MONOTONIC);
        for (unsigned i=0;i<BASE;i++) if (out.e[i]) {
            if (out.e[i]>MAX_BITS || !accepted(decide(ps[i]))) return 4;
            calls++;
        }
        for (size_t i=residual_ok;i<out.len;i++) {
            if (!accepted(decide(out.extra[i].p))) return 4;
            calls++;
        }
        primality+=now(CLOCK_MONOTONIC)-t;
        mpz_set_ui(product,1);
        for (unsigned i=0;i<BASE;i++) if (out.e[i]) {
            mpz_ui_pow_ui(power,mpz_get_ui(ps[i]),out.e[i]);
            mpz_mul(product,product,power);
        }
        for (size_t i=0;i<out.len;i++) {
            mpz_pow_ui(power,out.extra[i].p,out.extra[i].e);
            mpz_mul(product,product,power);
        }
        if (mpz_cmp(product,n)) return 4;
        uint64_t elapsed_cpu=now(CLOCK_PROCESS_CPUTIME_ID)-cpu;
        uint64_t elapsed=now(CLOCK_MONOTONIC)-start;
        printf("%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%u\t%u\t",
               elapsed,elapsed_cpu,factor,primality,extra_time,calls,rejects);
        for (unsigned i=0;i<BASE;i++) if (out.e[i]) printf("%lx^%u,",mpz_get_ui(ps[i]),out.e[i]);
        for (size_t i=0;i<out.len;i++) gmp_printf("%Zx^%lu,",out.extra[i].p,out.extra[i].e);
        putchar('\n');
    }
    printf("rss\t%" PRIu64 "\n",rss_bytes());
    free(line);
    if (ctx!=general) drop(ctx);
    ((free_fn)symbol(refs,"sa_ref_free"))(general);
    for (size_t i=0;i<out.cap;i++) mpz_clear(out.extra[i].p);
    free(out.extra);
    for (unsigned i=0;i<BASE;i++) mpz_clear(ps[i]);
    mpz_clears(n,r,product,power,NULL);
    return 0;
}
