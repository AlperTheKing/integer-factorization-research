#ifndef ASAL_WINDOW_NATIVE_API_H
#define ASAL_WINDOW_NATIVE_API_H
#include <stdint.h>
typedef struct {
    uint64_t attempts, polys, positions, full_positions, survivors;
} WindowStats;
extern _Thread_local unsigned win_mode, win_divisor;
extern _Thread_local WindowStats win_stats;
extern _Thread_local uint64_t win_checked_bytes, win_checked_relations;
extern _Thread_local uint64_t win_checked_complements;
#endif
