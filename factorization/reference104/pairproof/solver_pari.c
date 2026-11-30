/* The pinned PARI single-engine build has one process-global computation stack.
 * A race can produce two almost simultaneous results, so serialize stack use. */
#include <pari/pari.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef ENABLE_TLS
#error "This verifier requires the single-engine, non-TLS PARI build"
#endif
static pthread_mutex_t stack_lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_once_t start_once = PTHREAD_ONCE_INIT;

static void startup(void) {
    pari_init(16UL << 20, 500000);
    if (strcmp(PARI_MT_ENGINE, "single") || mt_nbthreads() != 1 || factor_proven || factor_add_primes)
        abort();
}
void solver_pari_start(void) { pthread_once(&start_once, startup); }

int solver_pari_prime(uint64_t hi, uint64_t lo) {
    pthread_mutex_lock(&stack_lock);
    pari_sp mark = avma;
    int ok = isprime(uutoi(hi, lo));
    avma = mark;
    pthread_mutex_unlock(&stack_lock);
    return ok;
}

static int to_hex(GEN x, char *out) {
    if (typ(x) != t_INT || signe(x) <= 0 || lgefint(x) > 4) return 0;
    unsigned long lo = (unsigned long)*int_LSW(x);
    if (lgefint(x) == 4) snprintf(out, 80, "%lx%016lx", (unsigned long)*int_MSW(x), lo);
    else snprintf(out, 80, "%lx", lo);
    return 1;
}

int solver_pari_pair(uint64_t hi, uint64_t lo, char *p, char *q) {
    pthread_mutex_lock(&stack_lock);
    pari_sp mark = avma;
    GEN mat = factorint(uutoi(hi, lo), 0);
    int ok = typ(mat)==t_MAT && lg(mat)==3 && lg(gel(mat,1))==3 && lg(gel(mat,2))==3
             && equali1(gcoeff(mat,1,2)) && equali1(gcoeff(mat,2,2))
             && to_hex(gcoeff(mat,1,1), p) && to_hex(gcoeff(mat,2,1), q);
    avma = mark;
    pthread_mutex_unlock(&stack_lock);
    return ok;
}
