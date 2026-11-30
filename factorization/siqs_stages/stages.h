/* Isolated single-thread SIQS diagnostic. No per-prime or per-candidate clocks. */
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef __APPLE__
#include <mach/mach_time.h>
static inline uint64_t qclock(void) { return mach_absolute_time(); }
#else
#include <time.h>
static inline uint64_t qclock(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t)) abort();
    return (uint64_t)t.tv_sec * UINT64_C(1000000000) + (uint64_t)t.tv_nsec;
}
#endif
enum qphase { Q_CALL,Q_INIT,Q_CLEAR,Q_COLLECT,Q_FILL,Q_SCAN,Q_VALUES,Q_SMOOTH,Q_MATRIX,Q_LINEAR,Q_EXTRACT,Q_COUNT };
enum qtag { Q_SOLVE,Q_SERIAL,Q_THREADED,Q_PRECHECK,Q_LP,Q_DENSE,Q_SPARSE,Q_BERN,Q_RECURSE,Q_RETRY,Q_TAGCOUNT };
extern uint64_t qt[Q_COUNT],qn[Q_COUNT],qtags[Q_TAGCOUNT],qlast;
extern int qactive;
extern unsigned qoperands;
extern char qhex[32][64];

static inline int qset(int next)
{
    uint64_t now = qclock();
    int old = qactive;
    if (old >= 0) qt[old] += now-qlast;
    qlast = now;
    qactive = next;
    return old;
}
static inline int qenter(int next) { if (next>=0) ++qn[next]; return qset(next); }
static inline void qback(int *old) { qset(*old); }
#define QSCOPE(stage) int before_stage __attribute__((cleanup(qback))) = qenter(stage)
