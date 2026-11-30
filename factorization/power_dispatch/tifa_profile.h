/* Single-thread diagnostic on an isolated copy of the two stock translation units. */
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

enum profile_stage {
    PF_DISPATCH, PF_TDIV, PF_PRIME, PF_POWER, PF_WORD, PF_SQUFOF, PF_PLAN, PF_PREPASS, PF_MONT_PM1, PF_MONT_ECM,
    PF_GMP_PM1, PF_GMP_PP1, PF_GMP_ECM, PF_SIQS, STAGE_COUNT
};
extern uint64_t profile_time[STAGE_COUNT], profile_calls[STAGE_COUNT], profile_last;
extern int profile_active;

static inline void profile_switch(int next)
{
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) abort();
    uint64_t now = (uint64_t)t.tv_sec*UINT64_C(1000000000) + (uint64_t)t.tv_nsec;
    if (profile_active >= 0) profile_time[profile_active] += now - profile_last;
    profile_last = now;
    profile_active = next;
}

static inline int profile_enter(int next)
{
    int prev = profile_active;
    profile_switch(next);
    ++profile_calls[next];
    return prev;
}

static inline void profile_leave(int *prev) { profile_switch(*prev); }
#define PF_SCOPE(stage) int pf_old __attribute__((cleanup(profile_leave))) = profile_enter(PF_##stage)
#define PF_EXPR(stage, expr) __extension__ ({ PF_SCOPE(stage); __auto_type pf_result = (expr); pf_result; })
