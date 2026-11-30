/* QA instrumentation only. The native release receives the original full inputs. */
#include "router_probe.c"

int level_schedule(mpz_srcptr n, mpz_ptr p, mpz_ptr q, unsigned cap, const unsigned *levels,
                   unsigned count, unsigned *stage) {
    int result;
    const char *action = getenv("PROBE_PRELUDE");
    if (!strcmp(action, "real")) {
        int (*fn)(mpz_srcptr,mpz_ptr,mpz_ptr,unsigned,const unsigned*,unsigned,unsigned*) = entry("ACTUAL_LEVELS","level_schedule");
        result = fn(n,p,q,cap,levels,count,stage);
    } else if (!strcmp(action, "fixture")) { result = fixture(p,q); *stage=1; }
    else { result = atoi(action); *stage=0; }
    FILE *log = fopen(getenv("PROBE_LOG"), "a");
    if (!log) abort();
    gmp_fprintf(log,"LEVELS %Zx %u %u %u %d",n,cap,count,*stage,result);
    for (unsigned i=0;i<count;i++) fprintf(log," %u",levels[i]);
    fputc('\n',log); fclose(log);
    return result;
}
