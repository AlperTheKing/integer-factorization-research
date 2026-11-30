#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef mpz_t* (*main_factor_fn)(const mpz_t,uint32_t*,uint32_t,int,uint32_t,uint32_t);
typedef void (*main_free_fn)(mpz_t*,uint32_t);
extern mpz_t *upstream_siqs(const mpz_t,uint32_t*,uint32_t,int,uint32_t,uint32_t);
extern void upstream_siqs_free(mpz_t*,uint32_t);
extern mpz_t *q9_siqs(const mpz_t,uint32_t*,uint32_t,int,uint32_t,uint32_t);
extern void q9_siqs_free(mpz_t*,uint32_t);
extern bool mainline_q9_width(size_t,bool);
static int q9_enabled=0;
static unsigned main_workers=1;

void mainline_setup(void) {
    const char *q=getenv("SIQS_MAIN_Q9"),*w=getenv("SIQS_MAIN_WORKERS");
    if (q!=NULL) {
        if (!strcmp(q,"1")) q9_enabled=1;
        else if (strcmp(q,"0")) { fputs("SIQS_MAIN_Q9 requires 0 or 1\n",stderr); exit(2); }
    }
    if (w!=NULL) {
        if (!strcmp(w,"2")) main_workers=2;
        else if (strcmp(w,"1")) { fputs("SIQS_MAIN_WORKERS requires 1 or 2\n",stderr); exit(2); }
    }
}
