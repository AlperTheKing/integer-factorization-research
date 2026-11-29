#ifndef ASAL_FORMS104_STRONG_H
#define ASAL_FORMS104_STRONG_H
#include "stage.h"
#include "wordform.h"

/* g must be canonical. Accumulate counts in the caller's initialized stats. */
WfForm fs_word_odd_lcm(WfForm g, unsigned bound, FsStats *stats);

/* B=128 or 512, stage2=0 or 65536. Uses the selected word-form engine. */
FsWord fs_strong(FsWord n, unsigned k, unsigned generator,
                 unsigned bound, unsigned stage2, FsStats *stats);

#endif
