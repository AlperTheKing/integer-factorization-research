/* Diagnostic clocks for the one-thread balanced service. */
#ifndef TIFA_PHASE_BUDGET_H
#define TIFA_PHASE_BUDGET_H
#include <stdint.h>
#ifdef __APPLE__
#include <mach/mach_time.h>
static inline uint64_t pb_clock(void) { return mach_absolute_time(); }
#else
#include <time.h>
static inline uint64_t pb_clock(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * UINT64_C(1000000000) + t.tv_nsec;
}
#endif

enum pb_stage {
    PB_SIQS_OTHER, PB_INIT, PB_CLEAR, PB_COLLECT_OTHER, PB_FILL, PB_SCAN,
    PB_VALUES_FILTER, PB_SMOOTH, PB_MATRIX, PB_LINEAR, PB_EXTRACT, PB_COUNT
};
extern uint64_t pb_total[PB_COUNT], pb_last, pb_switches;
extern int pb_active;

static inline int pb_set(int stage) {
    int old = pb_active;
    uint64_t now = pb_clock();
    if (old >= 0) pb_total[old] += now - pb_last;
    pb_active = stage;
    pb_last = now;
    pb_switches++;
    return old;
}
static inline void pb_restore(int *saved) { pb_set(*saved); }
#define PB_SCOPE(stage) int pb_previous __attribute__((cleanup(pb_restore))) = pb_set(stage)
#endif
