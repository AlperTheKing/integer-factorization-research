#include "native_api.h"
_Thread_local unsigned win_mode, win_divisor=1;
_Thread_local WindowStats win_stats;
_Thread_local uint64_t win_checked_bytes, win_checked_relations;
_Thread_local uint64_t win_checked_complements;
