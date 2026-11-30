/* Diagnostic DSO forwards every decision to the pinned A4 and records it. */
#include <dlfcn.h>
#include <stdio.h>
#include <gmp.h>
#include <pthread.h>
#include <stdlib.h>

typedef int (*decide_fn)(mpz_srcptr);
static decide_fn original;
static unsigned long fault;
static pthread_once_t once=PTHREAD_ONCE_INIT;

static void init(void)
{
    void *handle=dlopen(getenv("SA_REAL_A4"),RTLD_LOCAL|RTLD_NOW);
    if (!handle || !(original=(decide_fn)dlsym(handle,"a4pair_mpz"))) abort();
    const char *text=getenv("SA_FAULT_AT");
    if (text) fault=strtoul(text,NULL,10);
}

int a4pair_mpz(mpz_srcptr n)
{
    pthread_once(&once,init);
    int routed=fault && mpz_cmp_ui(n,fault)==0;
    int answer;
    if (routed) {
        mpz_t composite; mpz_init_set_ui(composite,9);
        answer=original(composite); mpz_clear(composite);
    } else answer=original(n);
    flockfile(stderr);
    gmp_fprintf(stderr,"A4_CALL %c %Zx %d %d\n",pthread_main_np() ? 'C' : 'H',n,answer,routed);
    funlockfile(stderr);
    return answer;
}
