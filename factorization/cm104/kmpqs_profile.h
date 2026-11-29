/* Diagnostic builds only. Durations stay in raw ticks until output. */
#ifndef CM104_KMPQS_PROFILE_H
#define CM104_KMPQS_PROFILE_H
#include <stdint.h>
#ifdef __APPLE__
#include <mach/mach_time.h>
static inline uint64_t qp_clock(void) { return mach_absolute_time(); }
#else
#include <time.h>
static inline uint64_t qp_clock(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &t)) __builtin_trap();
    return (uint64_t)t.tv_sec * UINT64_C(1000000000) + (uint64_t)t.tv_nsec;
}
#endif

enum { QP_SETUP, QP_FB, QP_SI, QP_POLY, QP_SIEVE, QP_SCAN, QP_REL, QP_MATRIX,
       QP_FINAL, QP_ECHELON, QP_PHASES };
struct qp_stats {
    uint64_t ticks[QP_PHASES];
    unsigned variant, attempts, polynomials, survivors, final_calls;
    unsigned fb, length, full, partial, combined;
};
extern struct qp_stats qp;
#define QP_TIME(phase, expr) do { uint64_t qp_start = qp_clock(); \
    expr; qp.ticks[phase] += qp_clock() - qp_start; } while (0)
#endif
