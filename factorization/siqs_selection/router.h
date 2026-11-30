// The driver calls setup once per process. Each recursive call observes only
// its actual operand and this frozen configuration, including the pure arms.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
extern int32_t router_parse(const unsigned char*,size_t);
extern bool router_select(size_t,int32_t);
static int32_t threshold_value=513;
void router_setup(void) {
    const char* t=getenv("SIQS_LEAF_THRESHOLD");
    if (t==NULL) return;
    threshold_value=router_parse((const unsigned char*)t,strlen(t));
    if (threshold_value==514) {
        fputs("SIQS_LEAF_THRESHOLD must be an integer from -513 through 513\n",stderr);
        exit(2);
    }
}
#ifdef ROUTER_CHECK
extern _Thread_local unsigned long router_request;
static void router_record(mpz_srcptr n, char kind) {
    gmp_fprintf(stderr,"ROUTER\t%lu\t%zu\t%c\t%Zx\n",router_request,mpz_sizeinbase(n,2),kind,n);
}
#else
#define router_record(n,kind) ((void)0)
#endif
